from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
try:
    import numpy as np
    import sivak_static_analysis as analysis
except ModuleNotFoundError as error:
    if error.name != 'numpy':
        raise
    raise unittest.SkipTest('Install NumPy') from error


class TestStaticAnalysis(unittest.TestCase):
    def test_unit_inversion_and_intersection(self):
        row = np.rec.fromrecords([(100, 1000, .009, .014)],
                                 names='failures,shots,lo,hi')[0]
        a = analysis.cycle_range(row, (1-.8**.1)/2)
        self.assertAlmostEqual(a['exact'], 10.)
        self.assertLess(a['wide_low'], a['low'])
        self.assertGreater(a['wide_high'], a['high'])
        b = analysis.cycle_range(row, .04)
        self.assertFalse(analysis.common_range([a,b])['wide_overlap'])
        scan = np.rec.fromrecords([(x, 50, x*x, .9*x*x, 1.1*x*x) for x in (.4, .3, .1)],
                                  names='physical,failures,ler,lo,hi')
        result = analysis.scale_range(scan, .1, .04)
        self.assertAlmostEqual(result['exact'], 2.)
        self.assertAlmostEqual(result['wide_high'], 2*np.sqrt(1.2/.9))
        with self.assertRaises(ValueError):
            analysis.scale_range(scan, .1, .16)
        scan.failures[-1] = 24
        with self.assertRaises(ValueError):
            analysis.scale_range(scan, .1, .04)

    def test_envelope_keeps_interior_extrema_and_requires_full_support(self):
        a = np.rec.fromrecords([(3., .02, .01, .03), (2., .08, .07, .09), (1., .02, .01, .03)],
                               names='physical,ler,lo,hi')
        self.assertAlmostEqual(analysis.envelope(a, 1.5, 2.5, False)[1], .08)
        self.assertAlmostEqual(analysis.envelope(a, 1.5, 2.5, True)[1], .09)
        self.assertEqual(analysis.envelope(a, .9, 2.5, True), (None, None))

    def test_boundary_does_not_establish_a_threshold(self):
        curves = {d: np.rec.fromrecords([(x, .01*(x/.004)**(d/2)) for x in (.003, .001)],
                                        names='physical,ler') for d in analysis.DISTANCES}
        r = analysis.intersection(curves)
        self.assertTrue(r['boundary'])
        self.assertAlmostEqual(r['min_dispersion_at'], .003)
        self.assertIsNone(r['estimate'])
        self.assertIsNone(r['relative'])
        self.assertEqual(r['adjacent_pairs_crossing'], 0)

    def test_interpolate_only_first_well_sampled_branch(self):
        for epoch, f, x in [(20, 24, .001), (30, 25, .001), (20, 25, .0028)]:
            a = np.rec.fromrecords([(0, 25, .003, .03), (10, 25, .002, .02),
                                    (epoch, f, x, .01)], names='epoch,failures,physical,ler')
            branch = analysis.first_branch(a)
            self.assertEqual(len(branch), 2)
            self.assertEqual(analysis.at_target(branch), (None, None))
        a.physical[2] = .001
        self.assertAlmostEqual(analysis.at_target(analysis.first_branch(a))[0], .0179)

    def test_two_velocities_and_count_cut(self):
        # d=3, q = .6, .7, .8, .9, so 100 dq/dt = 1.
        a = np.rec.fromrecords([(10*t, 25, 1.e-4/q**2)
                                for t, q in enumerate([.6, .7, .8, .9])],
                               names='epoch,failures,ler')
        floor = np.rec.fromrecords([(3, 25, 1.e-4)], names='d,failures,ler')[0]
        get = analysis.velocities
        np.testing.assert_allclose(get(a, floor, False), [(10, .3, 1), (20, .2, 1)])
        np.testing.assert_allclose(get(a, floor, True)[0], (10, 1/.7-1, 5*(1/.6-1/.8)))
        a.failures[0] = 24
        self.assertEqual(len(get(a, floor, True)), 1)
        a.failures[2], a.ler[2] = 0, 0
        self.assertEqual(get(a, floor, False), [])
        a.failures[2], a.ler[2] = 25, 1.e-4/.8**2
        floor.failures, floor.ler = 0, 0
        self.assertEqual(get(a, floor, True), [])

    @unittest.skipUnless((analysis.RUN/'metrics.json').exists(), 'Archive still being collected')
    def test_archived_budget_and_reused_controls(self):
        runs, floors, jobs = analysis.load(analysis.RUN)
        self.assertEqual((len(runs), len(floors)), (21, 7))
        self.assertEqual(sum(r['train_cycles'] for r in jobs), 21*500*40*4096*10)
        scan = analysis.read(analysis.RUN, 'scan')
        self.assertEqual(len(scan), 77)
        for d in analysis.DISTANCES:
            group = scan[scan.d == d]
            self.assertTrue(np.all(np.diff(group.physical) < 0))
            row = group[group.reused_start == 1]
            self.assertEqual(row.alpha.item(), 1.)
            for key in ('seed', 'physical', 'failures', 'shots'):
                self.assertEqual(row[key].item(), runs[30, d][0][key])
        for a in [*runs.values(), *floors.values()]:
            f = a.failures/a.shots
            np.testing.assert_allclose((1-(1-2*a.ler)**10)/2, f, atol=1e-14)


class TestStaticTraining(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            import sivak_static as sim
        except ModuleNotFoundError as error:
            if error.name not in ('stim', 'pymatching', 'scipy'):
                raise
            raise unittest.SkipTest('Install the training dependencies') from error
        cls.sim = sim

    def test_per_cycle_and_zero_count_bound(self):
        for rate in (1e-9, 1e-4, .01):
            f = (1-(1-2*rate)**10)/2
            self.assertAlmostEqual(self.sim.per_cycle(f), rate, places=14)
        lo, hi = self.sim.interval(0, 2**22)
        self.assertEqual(lo, 0)
        self.assertAlmostEqual(hi, 9.15875e-8, places=13)
        with self.assertRaises(ValueError):
            self.sim.interval(49, 100)

    def test_sparse_control_blocks_match_full_matrix(self):
        rng = np.random.default_rng(2)
        small = self.sim.Policy(gates=9, controls=3, groups=4)
        full = self.sim.Policy(gates=27, groups=4)
        mask = rng.random((4, 9)) < .4
        z = rng.normal(size=(32, 27))
        r = -rng.uniform(0, .2, size=(len(z), 4))
        for _ in range(2):
            small.update(z, r, self.sim.csr_matrix(mask), 1e-6)
            full.update(z, r, np.repeat(mask, 3, axis=1), 1e-6)
            np.testing.assert_allclose(small.params, full.params, atol=1e-14)

    def test_sampling_and_shared_floor(self):
        from sivak_stim import SOURCE
        if not SOURCE.is_dir():
            self.skipTest('Prepare the three upstream modules first')
        a, b = self.sim.Memory(3, 1), self.sim.Memory(3, 30)
        np.testing.assert_array_equal(a.model.irreducible_error, b.model.irreducible_error)
        np.testing.assert_array_equal(sorted(a.counts), [9]*4+[11]*4)
        self.assertEqual(a.mask.nnz, 116)
        self.assertFalse(a.observe(np.zeros(a.n), 4).any())
        rates = np.linspace(.001, .02, a.n)
        raw = a.noisy(rates).compile_detector_sampler(seed=7).sample(self.sim.SHOTS)
        expected = [-raw[:, a.group == g].mean() for g in range(8)]
        np.testing.assert_allclose(a.observe(rates, 7), expected)
