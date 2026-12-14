from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
try:
    import numpy as np
    import sivak_reference as experiment
    import sivak_reference_analysis as analysis
    import sivak_seeds as seeds
    import sivak_seeds_analysis as training
    from sivak_threshold import EXTRA
except ModuleNotFoundError as error:
    if error.name not in ('numpy', 'scipy', 'pymatching', 'stim'):
        raise
    raise unittest.SkipTest('Install the Stim training dependencies') from error


class TestSharedReference(unittest.TestCase):
    def test_only_new_ideal_streams_at_fixed_budget(self):
        jobs = list(experiment.plan())
        expected = {(d, 0, -1, 500_000_000+100_000*d+j, shots)
                    for d, shots in [(13, 2**22), (15, 2**24)] for j in range(12)}
        self.assertCountEqual(jobs, expected)
        streams = {job[3] for job in jobs}
        old = {72_000_000+100*d+j for d in (13, 15) for j in range(EXTRA[d])}
        old.update(job[3] for job in analysis.previous_plan() if job[0] in (13, 15))
        old.update(job[3] for job, _ in seeds.plan())
        old.update(seeds.base_seed(r, d)+offset+t for r in (1, 2) for d in (13, 15)
                   for offset in (40000, 50000) for t in seeds.EXTENDED)
        self.assertEqual(len(old), 326)
        self.assertTrue(streams.isdisjoint(old))

    def test_pool_failures_and_shots_only_within_distance(self):
        def cached(job, folder):
            return SimpleNamespace(digest=str(job[0]), failures=job[0], shots=job[-1])

        obs = object(), object(), np.array([277, 201]), 12*np.array([2**22, 2**24])
        with patch.object(analysis, 'cached', cached):
            data = analysis.panels(obs, Path('blocks'))
        self.assertIs(data['original'], obs)
        for panel in data.values():
            self.assertIs(panel[0], obs[0])
            self.assertIs(panel[1], obs[1])
        np.testing.assert_array_equal(data['repeat'][2], [156, 180])
        np.testing.assert_array_equal(data['repeat'][3], [50331648, 201326592])
        np.testing.assert_array_equal(data['pooled'][2], [433, 381])
        np.testing.assert_array_equal(data['pooled'][3], [100663296, 402653184])

    def test_component_draws_hold_other_counts_fixed(self):
        k = np.broadcast_to(np.arange(2400, 1000, -100), (8, 2, 14))
        obs = k, np.full((2, 14), 10**6), np.array([600, 650]), np.full(2, 10**6)
        paper, scatter = analysis.paper_data()
        draws = {}
        with patch.object(training, 'aligned', wraps=training.aligned) as aligned:
            for noise in ('decoder', 'ideal', 'policy'):
                rows, stats = training.decoder_checks(obs, paper, scatter, draws=8, noise=noise)
                self.assertEqual(stats['retained'], 8)
                self.assertEqual({row['noise'] for row in rows}, {noise})
                draws[noise] = aligned.call_args.args[0]
        hits, _, ideal, _ = draws['decoder']
        self.assertTrue((hits != k).any() and (ideal != obs[2]).any())
        np.testing.assert_array_equal(draws['ideal'][0], np.broadcast_to(k, hits.shape))
        np.testing.assert_array_equal(draws['ideal'][2], ideal)
        np.testing.assert_array_equal(draws['policy'][0], hits)
        np.testing.assert_array_equal(np.broadcast_to(draws['policy'][2], ideal.shape),
                                      np.broadcast_to(obs[2], ideal.shape))

    def test_four_common_centres_suppress_fit_and_intervals(self):
        obs = (np.full((8, 2, 14), 2000), np.full((2, 14), 10**6),
               np.full(2, 600), np.full(2, 10**6))
        paper, scatter = analysis.paper_data()
        paper[0, 5:-1] = .75
        q, _, mask = analysis.aligned(obs, paper)
        self.assertEqual(mask.sum(), 4)
        self.assertFalse(list(analysis.fit_rows('pooled', q, mask, scatter, 'selected')))
        rows, stats = training.decoder_checks(obs, paper, scatter, draws=8)
        self.assertEqual(stats['retained'], 0)
        self.assertFalse(rows)

    def test_plotted_points_and_no_cross_distance_seed_ratios(self):
        paper, scatter = analysis.paper_data()
        q = np.stack([paper]*9)
        mask = np.ones((1, 1, 12), bool)
        ok = np.ones((9, 2, 12), bool)
        points = list(training.centre_rows(q, ok, mask, scatter))
        self.assertEqual(len(points), 216)
        np.testing.assert_array_equal([(r['rx'], r['ry']) for r in points if r['run'] == 'paper'],
                                      scatter.transpose(0, 2, 1).reshape(-1, 2))
        rows = list(analysis.fit_rows('pooled', q, mask, scatter, 'selected'))
        for row in rows:
            individual = row['source'] in (*training.RUNS, 'r1', 'r2', 'r3', 'r4')
            self.assertEqual(row['change'] is None, individual)
            self.assertEqual(row['delta_change'] is None, individual)
        self.assertTrue(any(r['source'] == 'all' for r in rows))
