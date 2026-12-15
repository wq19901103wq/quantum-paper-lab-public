"""Independent state-graph checks; only standard library."""
import json
import math
import subprocess
import sys
import tempfile
import unittest
from collections import deque
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"scripts"))
import ppo_loading as loading
import ppo_exact


def bfs(n):
    h = n//2
    target = sum(1 << i for i in range(3*n//10, 7*n//10))
    distance = [-1]*(1 << n)
    queue = deque()
    for s in range(1 << n):
        if s & target == target:
            distance[s] = 0
            queue.append(s)
    while queue:
        state = queue.popleft()
        for source in range(n):
            dest = source+1 if source < h else source-1
            if state >> source & 1 or not state >> dest & 1:
                continue
            prev = state ^ (1 << source) ^ (1 << dest)
            if distance[prev] < 0:
                distance[prev] = distance[state]+1
                queue.append(prev)
    return distance


class LoadingTests(unittest.TestCase):
    def test_exhaustive(self):
        for n in (10, 20):
            distances = bfs(n)
            for fixed in (False, True):
                sums = [0., 0., 0.]
                for state, cost in enumerate(distances):
                    count = state.bit_count()
                    if cost < 0 or fixed and count != 3*n//5:
                        continue
                    w = (1/math.comb(n, count) if fixed else
                         .6**count*.4**(n-count))
                    sums[0] += w
                    sums[1] += w*cost
                    sums[2] += w*cost*cost
                expected = loading.finish(*sums)
                actual = loading.statistics(n, fixed)
                for key in loading.KEYS:
                    with self.subTest(n=n, fixed=fixed, metric=key):
                        self.assertAlmostEqual(expected[key], actual[key], delta=1e-8)

    def test_iid_existing(self):
        for n in (50, 60, 70, 80, 90, 100, 200, 300):
            actual, expected = loading.statistics(n, False), ppo_exact.exact_stats(n)
            for key in loading.KEYS:
                self.assertAlmostEqual(actual[key], expected[key], delta=1e-8)

    def test_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"metrics.json"
            command = [sys.executable, "-B", str(ROOT/"scripts/ppo_loading.py"),
                       "--output", str(path)]
            subprocess.run(command, check=True, capture_output=True)
            first = path.read_bytes(), path.with_name("comparison.csv").read_bytes()
            subprocess.run(command, check=True, capture_output=True)
            self.assertEqual(first, (path.read_bytes(), path.with_name("comparison.csv").read_bytes()))
            self.assertNotIn(b"\r", first[1])
            data = json.loads(first[0])
            self.assertEqual(len(data["sizes"]), 8)
            self.assertFalse(data["paper_reproduced"])
            for row in data["sizes"]:
                self.assertAlmostEqual(row["delta_fixed_iid_all_mean"],
                                       row["fixed_all_mean"]-row["iid_all_mean"])
                self.assertAlmostEqual(row["fixed_all_mean"],
                                       row["fixed_reachable_rate"]*row["fixed_succ_mean"])


if __name__ == "__main__":
    unittest.main()
