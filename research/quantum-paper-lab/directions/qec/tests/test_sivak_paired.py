from itertools import product
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
try:
    import numpy as np
    import stim
    from scipy.stats import beta
    import sivak_channel as channel
    import sivak_cross_panel as cross
    import sivak_endpoint as endpoint
    import sivak_ideal as ideal
    import sivak_instances as instances
    import sivak_paired as paired
    import sivak_readout as readout
    import sivak_shared as shared
    from sivak_stim import SOURCE
except ModuleNotFoundError as error:
    if error.name not in ('numpy', 'scipy', 'pymatching', 'stim'):
        raise
    raise unittest.SkipTest('Install the Stim training dependencies') from error


class TestPaired(unittest.TestCase):
    def test_prior_only_extends_parallel_gates(self):
        old = stim.Circuit("""
            REPEAT 3 {
                M(0.005) 0
                Y 1
                DEPOLARIZE1(0.002) 2
                TICK
                R 1
                CZ 0 2
                TICK
                H 2
                TICK
                M 0
                TICK
            }
        """)
        new, count = paired.extend_prior(old, .001)
        self.assertEqual(count, 9)
        self.assertEqual(new, stim.Circuit("""
            REPEAT 3 {
                M(0.005) 0
                Y 1
                DEPOLARIZE1(0.002) 2 1
                TICK
                R 1
                CZ 0 2
                DEPOLARIZE1(0.002) 0 2
                TICK
                H 2
                TICK
                M 0
                TICK
            }
        """))
        with self.assertRaises(ValueError):
            paired.extend_prior(stim.Circuit('R 0'), .001)

    def test_xor_and_physical_equivalence(self):
        c = stim.Circuit("""
            X_ERROR[a](0.2) 0
            X_ERROR[b](0.1) 0
            M 0
            DETECTOR rec[-1]
        """)
        plain = c.without_tags()
        records = paired.records(plain)
        items, error = paired.verify(plain, c, records)
        self.assertEqual(len(items), 2)
        self.assertAlmostEqual(next(iter(paired.combined(items).values())), .26)
        self.assertLess(error, 1e-12)
        with self.assertRaises(ValueError):
            paired.verify(plain, c + stim.Circuit('X 0'), records)

    @unittest.skipUnless(SOURCE.is_dir(), 'Prepare upstream circuit and noise modules')
    def test_replay_same_circuit(self):
        rows, _ = paired.limits(3)
        self.assertEqual(len(rows), 6)
        for row in rows:
            self.assertGreater(row['n'], row['old_n'])
            self.assertLess(row['max_error'], 1e-12)
        env, extra, _, _ = paired.setup(3)
        for ref in paired.previous(3):
            rates = paired.replay_rates(env, extra, ref)
            template = env.noisy(rates)
            for mode in paired.MODES:
                labeled = paired.tagged(env, mode).noisy(rates)
                self.assertEqual(labeled.without_tags(), template)
                self.assertEqual(len(set(op.tag for op in labeled.flattened() if op.tag)),
                                 dict(arity=2, gate=3, channel=env.n)[mode])

    def test_saved_endpoints(self):
        out = paired.DATA.parent/'rl-qec-paired-20261213'
        prior, table, ranges = [paired.read(out, name) for name in ('prior', 'joint', 'ranges')]
        self.assertEqual(len(prior), 10)
        np.testing.assert_array_equal(prior.old-prior.fixed+prior.lost, prior.failures)
        np.testing.assert_array_equal(prior.added, (paired.CYCLES-1)*prior.d**2)
        for d in paired.DISTANCES:
            np.testing.assert_array_equal(prior.old[prior.d == d], paired.previous(d).failures)
        keys = [(d, 0) for d in paired.DISTANCES] + [(d, -1) for d in (3, 5, 7)]
        for mode in paired.MODES:
            t, r = table[table.mode == mode], ranges[ranges.mode == mode]
            self.assertCountEqual(zip(t.d, t.epoch), keys)
            self.assertTrue(np.all(t.x_floor <= t.x500 + 1e-13))
            self.assertTrue(np.all(t.a == t.a[0]))
            np.testing.assert_allclose(t.b, 2*t.a)
            np.testing.assert_allclose(t.extra_factor, (max(r.low)+min(r.high))/2)
            self.assertEqual(np.all(abs(t.relative_x0[t.epoch == 0]) <= .05),
                             max(r.low) <= min(r.high))
            np.testing.assert_allclose(t.ler, paired.per_cycle(t.failures/t.shots))
            np.testing.assert_allclose(t.relative_L, t.ler/t.paper_L-1)


class TestEndpointDiagnostics(unittest.TestCase):
    out = paired.DATA.parent/'rl-qec-paired-20261213'

    def test_conditional_bound(self):
        from math import comb
        from scipy.stats import binom
        # Check the inverted tail against explicitly enumerated 2x2 tables.
        n, m, alpha = 50, 12, .01
        for k in (0, 1):
            theta, f, ratio = endpoint.limits(k, m, n, alpha)
            weights = [comb(n, j)*comb(n, k+m-j)*theta**j for j in range(k+m+1)]
            self.assertAlmostEqual(sum(weights[:k+1])/sum(weights), alpha)
            self.assertAlmostEqual(binom.cdf(m, n, f), alpha)
            self.assertGreater(ratio, 0)
            self.assertLess(ratio, 1)
            ideal = theta*f/(1-f+theta*f)
            self.assertLessEqual(readout.transform(ideal, 'parity', True) /
                                 readout.transform(f, 'parity', True), ratio)
        for k, m in [(0, 0), (4, 4), (0, 30)]:
            self.assertIsNone(endpoint.limits(k, m, n, alpha)[2])

    def test_suppression_bounds(self):
        saved = paired.read(self.out, 'endpoint')
        rows = endpoint.compare()
        np.testing.assert_array_equal(saved.d, range(3, 16, 2))
        for key in saved.dtype.names:
            np.testing.assert_allclose(saved[key], [r[key] for r in rows], rtol=1e-9)
        self.assertTrue(np.all(saved.local_q_upper > 0))
        np.testing.assert_allclose(saved.gap_lower_pp,
                                   100*(saved.paper_q_low-saved.local_q_upper))

    def test_rate_conventions(self):
        f = np.array([0., 1e-10, .001, .26, .45, .499])
        rates = []
        for method in ('linear', 'any', 'parity'):
            ler = readout.transform(f, method, inverse=True)
            np.testing.assert_allclose(readout.transform(ler, method), f, rtol=1e-12)
            rates.append(ler)
        self.assertTrue(np.all(np.diff(rates, axis=0) >= 0))
        _, _, valid, match = readout.bounds(np.array([1., 1.5, 1e6])/5e9, 'linear', 5e8)
        np.testing.assert_array_equal(valid, [True, True, False])
        np.testing.assert_array_equal(match[:2], [True, False])

    def test_reused_counts(self):
        saved = paired.read(self.out, 'readout')
        rows = readout.endpoints(paired.read(self.out, 'joint'))
        self.assertEqual(len(rows), len(saved))
        for key in ('failures', 'shots', 'ler', 'both'):
            np.testing.assert_allclose(saved[key], [r[key] for r in rows])
        for method, starts in [('parity', 2), ('any', 7), ('linear', 7)]:
            t = saved[(saved.mode == 'arity') & (saved.method == method)]
            self.assertEqual(sum(t.both[t.epoch == 0]), starts)
            self.assertEqual(sum(t.both[t.epoch == -1]), 1)
        counts = paired.read(self.out, 'counts')
        for method, missed in [('parity', 5), ('any', 0), ('linear', 0)]:
            t = counts[(counts.N == readout.N) & (counts.method == method)]
            self.assertEqual(sum(t.total[t.group == 'ideal']), 7)
            self.assertEqual(sum(t.resolved[t.group != 'ideal']), 55)
            self.assertEqual(sum(t.incompatible), missed)

    def test_cross_panel_coordinates_and_three_points(self):
        b, c = (paired.read(paired.DATA, name) for name in ('fig5b', 'paired'))
        rows = list(cross.resolved(b, c))
        self.assertEqual([r['points'] for r in rows], [51]*7)
        self.assertEqual([r['narrow'] for r in rows[1:]], [51]*3+[26]*3)
        self.assertEqual([r['compatible'] for r in rows[1:]], [40, 51, 51]*2)
        table = paired.read(self.out, 'cross_panel')
        for key in ('max_x_pt', 'max_y_pt'):
            np.testing.assert_allclose(table[key], [r[key] for r in rows], atol=1e-9)
        triplets = list(cross.three_points(b, c))
        for method in cross.METHODS:
            t = [r for r in triplets if r['method'] == method]
            self.assertEqual([r['Y_pt'] for r in t], [32.2818, 36.8037, 41.8132])
            self.assertEqual([(r['previous'], r['following'], r['floor']) for r in t],
                             [(879, 920, 519), (11727, 9406, 2834), (7287, 4351, 519)])
            error = cross.fit_axis(np.array([r['speed'] for r in t]), np.array([r['Y_pt'] for r in t]))
            self.assertAlmostEqual(t[0]['lower_bound_pt'], error, places=9)
            self.assertGreater(error, .0002)

    def test_shared_cross_panel_counts(self):
        b, c = (paired.read(paired.DATA, name) for name in ('fig5b', 'paired'))
        table, solutions = cross.extended(b, c)
        saved = paired.read(self.out, 'cross_extended')
        self.assertEqual(len(table), 12)
        self.assertEqual([r['status'] for r in table], list(saved.status))
        self.assertEqual([(r['N'], r['method'], r['tolerance_pt']) for r in table
                          if r['status'] == 'feasible'], [(10**9, 'any', .0002), (10**9, 'linear', .0002)])
        pts = c[(c.d >= 13) & (c.epoch >= 150) & (c.epoch <= 490)]
        for examples in (solutions, paired.read(self.out, 'cross_examples')):
            self.assertEqual(len(examples), 140)
            for method in ('any', 'linear'):
                rows = [r for r in examples if r['method'] == method]
                self.assertEqual([(r['d'], r['epoch']) for r in rows], list(zip(pts.d, pts.epoch)))
                seen = {}
                counts = []
                for r in rows:
                    k = [r[key] for key in ('previous', 'current', 'following', 'floor')]
                    for epoch, value in zip((r['epoch']-10, r['epoch'], r['epoch']+10, -1), k):
                        self.assertEqual(seen.setdefault((r['d'], epoch), value), value)
                    counts.append(k)
                ler = readout.transform(np.array(counts)/10**9, method, inverse=True)
                np.testing.assert_allclose(ler, cross.windows(b, pts), rtol=6e-5, atol=0)
                for pred, observed in zip(cross.axes(pts.d, ler).T, cross.coordinates(pts).T):
                    self.assertLessEqual(cross.fit_axis(pred, observed), .0002+1e-9)

    def test_ideal_upper_limits(self):
        t = paired.read(self.out, 'shared')
        self.assertEqual(len(t), len(paired.MODES)*2*3)
        for row in t:
            upper = readout.transform(row.f_upper, row.method, inverse=True)
            self.assertAlmostEqual(row.L_upper, upper)
            self.assertEqual(row.excluded, upper < .8*row.paper_L)
            self.assertEqual(row.excluded, row.mode != 'channel')
        d = paired.read(self.out, 'shared_direct')
        self.assertEqual(len(d), 6)
        self.assertTrue(np.all((d.lo <= d.conditional_hi) & (d.hi >= d.conditional_lo)))
        np.testing.assert_allclose(d.direct, paired.per_cycle(d.failures/d.shots))

    @unittest.skipUnless(SOURCE.is_dir(), 'Prepare upstream circuit and noise modules')
    def test_channel_rates_with_stim(self):
        env, extra, _, _ = paired.setup(3)
        x, err = channel.axis(env, extra)
        self.assertLess(err, 1e-12)
        for mode in paired.MODES:
            coeff, err = shared.coefficients(env, mode)
            self.assertLess(err, 1e-12)
            if mode == 'channel':
                self.assertAlmostEqual(x[2, 4, 0],
                                       shared.mean_x(coeff, channel.A[2], channel.B[4]))

    def test_continuous_lower_limit(self):
        v = paired.read(self.out, 'channel_vertices')
        boxes = paired.read(self.out, 'channel_boxes')
        result = json.loads((self.out/'channel.json').read_text())
        bounds = beta.ppf(.01/len(v), v.failures, v.shots-v.failures+1)
        np.testing.assert_allclose(v.lower, bounds, rtol=1e-12)
        grid = dict(zip(zip(v.a, v.b, v.m), bounds))
        self.assertEqual(len(grid), result['vertices'])
        self.assertEqual(len(boxes), result['boxes'])
        self.assertEqual(sum(v.shots), result['shots'])
        for b in boxes:
            corners = product((b.a, b.a_hi), (b.b, b.b_hi), (b.m, b.m_hi))
            worst = min(grid[c] for c in corners)
            self.assertAlmostEqual(b.f_lower, worst)
            self.assertAlmostEqual(b.lower, worst-b.allowance-1e-12)
        self.assertAlmostEqual(min(boxes.lower), result['f_lower'])
        self.assertAlmostEqual(result['f_limit'], 12*result['paper_L'])
        self.assertGreater(min(boxes.lower), result['f_limit'])

    def test_paired_instances(self):
        original = paired.read(self.out, 'ranges')
        seeds = set()
        draws = None
        for name in ('instances', 'probe'):
            axes, spans, samples = (paired.read(self.out, name+'_'+part)
                                    for part in ('axes', 'ranges', 'start'))
            self.assertLess(np.nanmax(axes.stim_error), 1e-12)
            self.assertTrue((axes.x_ideal <= axes.x500+1e-13).all())
            for source in np.unique(axes.source):
                group = axes[axes.source == source]
                t = group[np.lexsort((group.d, group.run))].reshape(-1, 7)
                s = spans[spans.source == source]
                np.testing.assert_array_equal(s.run, np.arange(instances.RUNS+1))
                np.testing.assert_array_equal(t.d, np.tile(list(paired.DISTANCES), (len(s), 1)))
                if draws is None:
                    draws = t.control, t.model
                np.testing.assert_array_equal(t.control, draws[0])
                np.testing.assert_array_equal(t.model, draws[1])
                np.testing.assert_allclose(s.low, t.low.max(axis=1))
                np.testing.assert_allclose(s.high, t.high.min(axis=1))
                np.testing.assert_array_equal(s.ok, s.low <= s.high)
                if source == 'saved':
                    for field in ('low', 'high'):
                        np.testing.assert_allclose(t[field][0], original[field][original.mode == 'channel'],
                                                   rtol=0, atol=3e-10)
                z = samples[samples.source == source]
                common, edge = z[z.choice == 'common'], z[z.choice == 'edge']
                np.testing.assert_array_equal(common.run, s.run[(s.run > 0) & (s.ok == 1)])
                np.testing.assert_allclose(common.m, (s.low+s.high)[common.run]/2)
                np.testing.assert_array_equal(edge.run, s.run[1:])
                np.testing.assert_allclose(edge.m, t.low[1:, 2])
                np.testing.assert_allclose(edge.x, .95*edge.paper_x)
            seeds.update(samples.seed)
            self.assertTrue((samples.failures >= 25).all())
            np.testing.assert_allclose(samples.f_lower,
                beta.ppf(.01/len(samples), samples.failures, samples.shots-samples.failures+1))
            self.assertTrue((samples.f_lower > 12*samples.paper_L).all())
            for method in instances.METHODS:
                np.testing.assert_allclose(samples[method], readout.transform(
                    samples.failures/samples.shots, method, inverse=True))
                self.assertTrue((samples[method] > 1.2*samples.paper_L).all())
        self.assertEqual(len(seeds), 620+381)

    @unittest.skipUnless(SOURCE.is_dir(), 'Prepare upstream circuit and noise modules')
    def test_distance_seven_signatures(self):
        env, _, _, _ = paired.setup(7)
        circuit = env.noisy(ideal.pattern(env, 2))
        groups = ideal.signatures(circuit)
        self.assertEqual([len(g) for g in groups], [3399, 1680])
        counts, err = ideal.multiplicities(groups, circuit.detector_error_model(flatten_loops=True),
                                           .001, .002)
        self.assertEqual(sum(counts.values()), 8135)
        self.assertLess(err, 1e-12)

    def test_ideal_limits_and_direct_probe(self):
        t, bounds, cells, direct, probe = (paired.read(self.out, 'ideal_'+s) for s in
            ('strata', 'bounds', 'candidates', 'direct', 'probe'))
        self.assertCountEqual(zip(t.k, t.l), [(k, n-k) for n in range(19) for k in range(n+1)])
        self.assertEqual(sum(t.shots[t.exact == 0]), 21102592)
        np.testing.assert_allclose(t.p, t.failures/t.shots)
        self.assertTrue(np.all((direct.lo <= direct.direct_hi) & (direct.hi >= direct.direct_lo)))
        for b in bounds:
            z = cells[cells.strict == 1] if b.factor == 1 else cells
            self.assertEqual(len(z), b.remaining)
            self.assertTrue((z.f3_upper >= b.f3_min).all())
            self.assertTrue((z.f7_lower <= b.f7_max).all())
            self.assertAlmostEqual(min(z.i/(z.j+1)), b.ratio_min)
            self.assertGreater(b.ratio_min, 1.)
        edges = np.linspace(0, .01, ideal.CELLS+1)
        _, lower = ideal.lower_limits([3399, 1680], t, edges, cells.i, cells.j)
        np.testing.assert_allclose(lower, cells.f7_lower)
        self.assertTrue(np.any((cells.i == int(probe.a[0]/edges[1])) &
                               (cells.j == int(probe.b[0]/edges[1])) & (cells.strict == 1)))
        self.assertEqual(len(probe), 10)
        np.testing.assert_allclose(probe.parity, paired.per_cycle(probe.failures/probe.shots))
        self.assertTrue((probe.x_ideal <= probe.x500).all())
        self.assertLess(max(abs(probe.rel_x0)), .05)
        r = paired.read(self.out, 'probe_ranges')[0]
        np.testing.assert_allclose(probe.m, (r.low+r.high)/2)
        for method, hits in zip(instances.METHODS, [3, 2, 2]):
            ok = abs(probe['rel_'+method]) <= .2
            self.assertEqual(sum(ok[probe.epoch == -1]), hits)
            self.assertEqual(sum(ok[probe.epoch == 0]), 0)

    def test_independent_ideal_repeats(self):
        first, batches, results = (paired.read(self.out, 'ideal_'+s)
                                   for s in ('probe', 'repeats', 'confirm'))
        first = first[first.epoch == -1]
        for key in ('d', 'a', 'b', 'paper_L'):
            np.testing.assert_array_equal(results[key], first[key])
        for r in results:
            parts = batches[batches.d == r.d]
            count = 8 if r.d == 5 else 64
            np.testing.assert_array_equal(parts.seed, 71000000+100*r.d+np.arange(count))
            self.assertEqual(sum(parts.shots), r.shots)
            self.assertEqual(r.shots, count*2**20)
            self.assertEqual(sum(parts.failures), r.failures)
            k, n = r.failures, r.shots
            lo, hi = beta.ppf(.05/6, k, n-k+1), beta.isf(.05/6, k+1, n-k)
            np.testing.assert_allclose([r.lo, r.parity, r.hi], paired.per_cycle(np.array([lo, k/n, hi])))
        self.assertGreater(results.lo[-1], 1.2*results.paper_L[-1])
