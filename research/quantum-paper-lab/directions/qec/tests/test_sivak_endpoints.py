from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
try:
    import numpy as np
    import sivak_endpoints as experiment
    import sivak_endpoints_analysis as analysis
    from sivak_matched_analysis import matched_panels
    from sivak_size import RESULT, SIZE
except ModuleNotFoundError as error:
    if error.name not in ('numpy', 'scipy', 'pymatching', 'stim'):
        raise
    raise unittest.SkipTest('Install the Stim training dependencies') from error


class TestEndpoints(unittest.TestCase):
    def test_cli_directs_measurements_to_separate_cache(self):
        job, src = next(experiment.plan())
        with tempfile.TemporaryDirectory() as folder, \
                patch.object(experiment, 'plan', return_value=[(job, src)]), \
                patch.object(experiment, 'ProcessPoolExecutor', ThreadPoolExecutor), \
                patch.object(experiment, 'measure') as measure:
            experiment.main(['--workers', '1', '--output', folder])
            cache = Path(folder)/'blocks'
            self.assertTrue(cache.is_dir())
            measure.assert_called_once_with(job, cache, src)

    def test_budget_streams_and_policy_sources(self):
        expected = []
        for d, shots in [(13, 2**22), (15, 2**24)]:
            base = 700_000_000+100_000*d
            ideal = RESULT/'r1'/f'P30_d{d}'/'rates_-1.npy'
            expected.extend(((d, 0, -1, base+j, shots), ideal) for j in range(16))
            for group, offset, root in [('A', 0, RESULT), ('B', 4, SIZE)]:
                for r in range(1, 5):
                    src = (root if r < 3 else experiment.SEEDS/group)/f'r{r}'/f'P30_d{d}'
                    for t in (210, 220, 330, 340):
                        seed = base+10_000*(offset+r)+t
                        expected.append(((d, offset+r, t, seed, shots//4), src/f'rates_{t}.npy'))
        jobs = list(experiment.plan())
        self.assertCountEqual(jobs, expected)
        self.assertEqual(len({job[3] for job, _ in jobs}), 96)
        self.assertEqual(sum(job[-1] for job, _ in jobs), 503_316_480)

    def test_shared_ideal_and_individual_policy_counts(self):
        def cached(job, folder, path):
            d, i, t, _, shots = job
            return SimpleNamespace(failures=d+i+t, shots=shots)

        before = (np.full((8, 3, 14), 50), np.full((3, 14), 5000),
                  np.full(3, 100), np.full(3, 10000))
        obs = tuple(a.copy() for a in before)
        jobs = list(experiment.plan())
        with patch.object(analysis, 'cached', cached):
            panels = analysis.endpoint_panels(obs, jobs[::-1], Path('blocks'))
            wrong_path = jobs[:-1]+[(jobs[-1][0], jobs[-2][1])]
            for bad in (jobs[1:], jobs[:-1], jobs+[jobs[0]], jobs[:-1]+[jobs[-2]], wrong_path):
                with self.assertRaises(ValueError):
                    analysis.endpoint_panels(obs, bad, Path('blocks'))
        k, n, floor, total = (a.copy() for a in before)
        for j, d, shots in [(1, 13, 2**22), (2, 15, 2**24)]:
            floor[j] += 16*(d-1)
            total[j] += 16*shots
            for l in (0, 1, 12, 13):
                k[:, j, l] += d+np.arange(1, 9)+210+10*l
                n[j, l] += shots//4
        for key, expected in [('original', before), ('ideal_only', (*before[:2], floor, total)),
                              ('policy_only', (k, n, *before[2:])), ('pooled', (k, n, floor, total))]:
            for actual, target in zip(panels[key], expected, strict=True):
                np.testing.assert_array_equal(actual, target)

    def test_premeasurement_variance_shares(self):
        rows = list(analysis.leverage(matched_panels()['pooled']))
        for d, expected in [(13, .677874), (15, .728725)]:
            shares = {r['epoch']: r['share'] for r in rows if r['d'] == d}
            self.assertCountEqual(shares, range(210, 341, 10))
            self.assertAlmostEqual(sum(shares.values()), 1.)
            self.assertAlmostEqual(sum(shares[t] for t in (210, 220, 330, 340)), expected, places=5)
