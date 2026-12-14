"""Independent checks of the exact combinatorial model in scripts/ppo_exact.py.

Follows the import pattern of test_paper_1d.py (inserting the sibling scripts
directory into sys.path) and uses only stdlib.  The exhaustive BFS cross-checks
run over all 2^N occupancy states, so N is kept small (10 and 20).
"""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import ppo_exact  # noqa: E402


def bfs_expected(n, p=ppo_exact.LOADING_PROBABILITY):
    """Moments of the shortest move count from exhaustive reverse BFS.

    Unreachable states contribute 0 moves.  Population (ddof=0) std.
    """
    dist = ppo_exact.brute_bfs(n)
    reach = e1 = e2 = 0.0
    for s in range(1 << n):
        if s in dist:
            c = bin(s).count("1")
            prob = (p ** c) * ((1 - p) ** (n - c))
            dd = dist[s]
            reach += prob
            e1 += prob * dd
            e2 += prob * dd * dd
    succ_mean = e1 / reach if reach else 0.0
    succ_var = e2 / reach - succ_mean * succ_mean
    all_var = e2 - e1 * e1
    return dict(reach=reach, all_mean=e1, all_std=all_var ** 0.5,
                succ_mean=succ_mean, succ_std=max(succ_var, 0.0) ** 0.5)


class ExactModelTests(unittest.TestCase):
    def test_n10_matches_exhaustive_bfs(self):
        est = ppo_exact.exact_stats(10)
        bfs = bfs_expected(10)
        self.assertAlmostEqual(est['reachable_rate'], bfs['reach'], places=8)
        self.assertAlmostEqual(est['succ_mean'], bfs['succ_mean'], places=8)
        self.assertAlmostEqual(est['succ_std'], bfs['succ_std'], places=8)
        self.assertAlmostEqual(est['all_mean'], bfs['all_mean'], places=8)
        self.assertAlmostEqual(est['all_std'], bfs['all_std'], places=8)

    def test_n20_matches_exhaustive_bfs(self):
        est = ppo_exact.exact_stats(20)
        bfs = bfs_expected(20)
        self.assertAlmostEqual(est['reachable_rate'], bfs['reach'], places=8)
        self.assertAlmostEqual(est['succ_mean'], bfs['succ_mean'], places=8)
        self.assertAlmostEqual(est['succ_std'], bfs['succ_std'], places=8)
        self.assertAlmostEqual(est['all_mean'], bfs['all_mean'], places=8)
        self.assertAlmostEqual(est['all_std'], bfs['all_std'], places=8)

    def test_failure_as_zero_convention_identity(self):
        # all_mean == succ_mean * reachable rate when failures count as 0.
        for sites in (50, 60, 100, 300):
            est = ppo_exact.exact_stats(sites)
            self.assertAlmostEqual(est['all_mean'],
                                   est['succ_mean'] * est['reachable_rate'],
                                   places=9)

    def test_series_covers_all_table3_sizes(self):
        rows = ppo_exact.build_series()
        self.assertEqual([r['sites'] for r in rows],
                         [s for s, *_ in ppo_exact.PAPER_TABLE_3])
        self.assertEqual(len(rows), 8)
        for r in rows:
            self.assertGreaterEqual(r['exact_reachable_rate'], 0.0)
            self.assertLessEqual(r['exact_reachable_rate'], 1.0)
            self.assertGreaterEqual(r['exact_succ_mean'], 0.0)
            self.assertGreaterEqual(r['exact_succ_std'], 0.0)
            self.assertGreaterEqual(r['exact_all_mean'], 0.0)
            self.assertGreaterEqual(r['exact_all_std'], 0.0)
            # Successful moves cannot be cheaper than the all-episodes mean.
            self.assertGreaterEqual(r['exact_succ_mean'], r['exact_all_mean'])

    def test_plan_all_small_inputs(self):
        expected = ppo_exact.brute_bfs(10)
        for i in range(1024):
            self.assertEqual(ppo_exact.plan_cost(f"{i:010b}"[::-1]), expected.get(i))

    def test_cli_writes_metrics_and_comparison_csv(self):
        script = Path(__file__).resolve().parents[1] / 'scripts' / 'ppo_exact.py'
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'sub' / 'metrics.json'
            proc = subprocess.run(
                [sys.executable, str(script), '--verify', '--output', str(out)],
                capture_output=True, text=True, timeout=600, check=False)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            csv_path = out.with_name('comparison.csv')
            self.assertTrue(out.is_file())
            self.assertTrue(csv_path.is_file())
            payload = json.loads(out.read_text(encoding='utf-8'))
            self.assertEqual(payload['experiment']['status'], 'passed')
            self.assertEqual(len(payload['sizes']), 8)
            # CSV header and row count.
            lines = csv_path.read_text(encoding='utf-8').strip().splitlines()
            self.assertEqual(lines[0].split(','),
                             ['sites', 'paper_ppo_mean', 'paper_ppo_std',
                              'paper_astar_mean', 'paper_astar_std',
                              'local_success_fraction', 'local_all_mean',
                              'local_all_std', 'local_succ_mean',
                              'local_succ_std', 'exact_reachable_rate',
                              'exact_succ_mean', 'exact_succ_std',
                              'exact_all_mean', 'exact_all_std',
                              'delta_ppo', 'delta_astar', 'delta_local'])
            self.assertEqual(len(lines), 9)
            # Exact values round-trip through the CSV.
            first_csv = lines[1].split(',')
            first_metrics = payload['sizes'][0]
            self.assertEqual(int(first_csv[0]), first_metrics['sites'])


if __name__ == '__main__':
    unittest.main()
