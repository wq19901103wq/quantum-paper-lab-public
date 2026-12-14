import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
try:
    import numpy as np
    import sivak_scaling as sim
except ModuleNotFoundError as error:
    if error.name != 'numpy':
        raise
    raise unittest.SkipTest('Install NumPy') from error


class TestScaling(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = sim.read(sim.DATA, 'fig5b')
        cls.c = sim.read(sim.DATA, 'fig5c')

    def test_circuit_counts(self):
        a = sim.read(sim.DATA, 'circuits')
        self.assertEqual(len(a), 42)
        self.assertEqual(int(a.shots[a.P == 30].sum()), 14336)
        self.assertTrue(np.all((a.distance == a.d) & (a.delta == 0)))
        self.assertEqual(max(a.controls), 38670)
        self.assertEqual(sum(a.detection_flips + a.logical_flips), 0)

    def test_locality_both_bases(self):
        a = sim.read(sim.DATA, 'locality')
        for basis in 'XZ':
            rows = a[a.basis == basis]
            np.testing.assert_array_equal(rows.d, list(sim.DISTANCES))
            for sizes in (rows.max_gates, rows.group_max):
                np.testing.assert_array_equal(sizes, [19, 25, 25, 25, 25, 25, 25])
            np.testing.assert_array_equal(rows.detectors, 10 * rows.groups)
            self.assertLess(rows.max_probability_error.max(), 1e-10)

    def test_backward_support_matches_forward_noise(self):
        try:
            from sivak_stim import SOURCE, dependencies
        except ModuleNotFoundError as error:
            if error.name != 'stim':
                raise
            self.skipTest('Install Stim')
        if not SOURCE.is_dir():
            self.skipTest('Prepare the three upstream modules first')
        circuit, noise, _ = dependencies()
        row = sim.locality(3, 'X', circuit.surface_code_XZZX(3, 10, 'X'), noise)
        self.assertEqual(row['links'], 116)
        self.assertAlmostEqual(row['mean_gates'], 14.05)
        self.assertLess(row['max_probability_error'], 1e-10)

    def test_log_intersection_and_turnaround(self):
        # Seven power laws cross off-grid at .002. The return branch
        # deliberately gives inconsistent y and must not affect the fit.
        triples = [(d, t*10, x, .01*(x/.002)**(d/2) if t < 2 else .2)
                   for d in sim.DISTANCES for t, x in enumerate([.003, .001, .0019])]
        b = np.rec.fromrecords(triples, names='d,epoch,physical,ler')
        result = sim.crossing(b)
        self.assertAlmostEqual(result['from_figure'], .002, places=12)
        np.testing.assert_allclose(list(result['adjacent'].values()), .002)

    def test_marker_order_and_threshold(self):
        for d in sim.DISTANCES:
            t = self.b.epoch[self.b.d == d]
            self.assertEqual(list(t), [i for i in range(0,501,10) if (d,i) != (5,390)])
        r = sim.crossing(self.b)
        self.assertAlmostEqual(r['from_figure'], .001794667, places=9)
        self.assertTrue(r['within_5pct'])

    def test_figure_and_caption_keep_different_results(self):
        pooled = [r for r in sim.slopes(self.c) if r['d'] == 'all']
        self.assertEqual([r['n'] for r in pooled], [147, 298, 327])
        self.assertEqual([r['within_10pct'] for r in pooled], [True, False, True])
        self.assertEqual(sum((self.c.visible == 1) & (self.c.x > 1)), 65)
        speed = [r for r in sim.speed(self.b, pooled[-1]['red']) if r['d'] == 'all']
        self.assertEqual([r['n'] for r in speed], [272, 216])
        np.testing.assert_allclose([r['slope'] for r in speed], [.80530, .75776], atol=1e-5)

    def test_both_axes_same_epochs(self):
        rows = list(sim.compare_axes(self.b, self.c))
        self.assertEqual(len(rows), 315)
        self.assertFalse(any(r['d'] == 5 and 380 <= r['epoch'] <= 400 for r in rows))
        self.assertLess(max(r['epoch'] for r in rows), 500)
        errors = sim.axis_errors(rows)
        for axis in 'xy':
            self.assertGreater(errors['caption_'+axis]['mae'], .2)
            self.assertLess(errors['reciprocal_'+axis]['maximum'], .00008)
