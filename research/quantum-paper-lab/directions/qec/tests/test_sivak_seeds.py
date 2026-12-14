from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
try:
    import numpy as np
    import sivak_precision as previous
    import sivak_seeds as experiment
    import sivak_seeds_analysis as analysis
except ModuleNotFoundError as error:
    if error.name not in ('numpy', 'scipy', 'pymatching', 'stim'):
        raise
    raise unittest.SkipTest('Install the Stim training dependencies') from error


class TestIndependentSeeds(unittest.TestCase):
    def test_disjoint_streams_equal_policy_budgets(self):
        jobs = list(experiment.plan())
        streams = {job[3] for job, path in jobs}
        self.assertEqual(len(streams), len(jobs))
        self.assertEqual(len(jobs), 112)
        self.assertTrue(streams.isdisjoint(j[3] for j in previous.plan()))
        keys = {experiment.base_seed(r, d) for d in (13, 15) for r in range(1, 5)}
        self.assertEqual(len(keys), 8)
        for key in keys:
            self.assertFalse(any(key <= seed < key+31_040 for seed in streams))
        for d, budget in [(13, 385875968), (15, 1342177280)]:
            selected = [(j,p) for j,p in jobs if j[0] == d]
            self.assertEqual(sum(j[-1] for j,p in selected), budget)
            for t in range(210, 341, 10):
                cells = [(j,p) for j,p in selected if j[2] == t]
                self.assertEqual({(p.parents[2].name, j[1]) for j,p in cells},
                                 {('A',3), ('A',4), ('B',3), ('B',4)})
                self.assertEqual(len({j[-1] for j,p in cells}), 1)
                for (_, r, _, seed, _), path in cells:
                    offset = {'A': 40000, 'B': 50000}[path.parents[2].name]
                    self.assertEqual(seed, experiment.base_seed(r, d)+offset+t)
                    self.assertEqual(path.parts[-3:], (f'r{r}', f'P30_d{d}', f'rates_{t}.npy'))

    def test_reference_scatter_separate_from_caption(self):
        paper, scatter = analysis.paper_data()
        q = np.stack([paper]*9)
        mask = np.ones((1, 1, 12), bool)
        eq = analysis.estimates(q, mask, 'caption', scatter)
        fig = analysis.estimates(q, mask, 'reciprocal', scatter)
        np.testing.assert_allclose(eq['reference'], [.849201,.802193], atol=1e-6)
        np.testing.assert_allclose(fig['reference'], [1.043984,1.002341], atol=1e-6)
        np.testing.assert_allclose(fig['all'], fig['fig5b_reciprocal'])
        self.assertFalse(np.array_equal(fig['reference'], fig['all']))
        mask[..., 3] = False
        x, y = scatter[:, 0, mask[0,0]], scatter[:, 1, mask[0,0]]
        expected = (x*y).sum(-1)/(x*x).sum(-1)
        np.testing.assert_allclose(analysis.estimates(q, mask, 'reciprocal', scatter)['reference'],
                                   expected)

    def test_pair_omega_before_resampling_and_divide_after_averaging(self):
        slopes = np.array([[1,1], [1,2], [3,3], [5,4], [7,5],
                           [3,6], [5,7], [7,8], [9,9]])
        with patch.object(analysis, 'fit', return_value=np.column_stack([slopes, np.zeros(9)])):
            a = analysis.estimates(None, None, 'caption', None)
        np.testing.assert_array_equal(a['r1'], [2,4])
        np.testing.assert_array_equal(a['r4'], [8,7])
        np.testing.assert_array_equal(a['old'], [3,4.5])
        np.testing.assert_array_equal(a['new'], [7,6.5])
        self.assertAlmostEqual(analysis.change(a['all']), .1)

    def test_independent_draws_and_deletions_across_distances(self):
        # Even perfectly aligned example rows must not induce cross-distance pairing.
        pairs = np.array([[1.,1.],[2.,2.],[3.,3.],[4.,4.]])
        bands, deleted = analysis.seed_checks(pairs, 'caption')
        row, = [r for r in bands if r['source'] == 'all' and r['metric'] == 'change']
        self.assertEqual(row['draws'], 65536)
        self.assertLess(row['low'], 0)
        self.assertGreater(row['high'], 0)
        all_rows = [r for r in deleted if r['source'] == 'all']
        self.assertEqual(len(all_rows), 8)
        for r in all_rows:
            self.assertEqual(r['d15' if r['omitted_d'] == 13 else 'd13'], 2.5)
            self.assertAlmostEqual(r[f"d{r['omitted_d']}"], (10-r['omitted_r'])/3)

    def test_filter_applies_to_all_traces_and_neighbours(self):
        k = np.full((8,2,14), 200)
        k[-1,1,4] = 24
        obs = k, np.full((2,14),100000), np.full(2,60), np.full(2,100000)
        paper = np.full((2,14), .81)
        paper[0,10] = .75
        q, ok, mask = analysis.aligned(obs, paper)
        self.assertEqual(np.flatnonzero(~mask[0,0]).tolist(), [2,3,4,9])
        obs[2][0] = 24
        self.assertFalse(analysis.aligned(obs, paper)[-1].any())

    def test_one_ideal_draw_per_distance_for_all_runs_and_epochs(self):
        k = np.full((8,2,14), 2000)
        obs = k, np.full((2,14),1000000), np.full(2,600), np.full(2,1000000)
        paper, scatter = analysis.paper_data()
        with patch.object(analysis, 'aligned', wraps=analysis.aligned) as aligned:
            _, stats = analysis.decoder_checks(obs, paper, scatter, draws=251)
        self.assertEqual(stats['retained'], 251)
        for call, count in zip(aligned.call_args_list, (250, 1), strict=True):
            hits, _, floor, _ = call.args[0]
            self.assertEqual(hits.shape, (count,8,2,14))
            self.assertEqual(floor.shape, (count,2))
