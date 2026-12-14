import csv
import importlib.util
import itertools
import math
import json
import subprocess
import sys
import tempfile
from pathlib import Path
import unittest


SCRIPT = Path(__file__).resolve().parents[1]/'scripts'/'cat_capacity.py'
spec = importlib.util.spec_from_file_location('cat_capacity', SCRIPT)
cat = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cat)


def brute_flags(n, f):
    """Enumerate every physical Pauli independently of the weight formula."""
    probs = (f, (1-f)/3, (1-f)/3, (1-f)/3)
    paulis = ((0, 0), (1, 0), (0, 1), (1, 1))
    flags = {}
    for errors in itertools.product(range(4), repeat=n):
        x = [paulis[e][0] for e in errors]
        z = [paulis[e][1] for e in errors]
        s = tuple(a ^ x[0] for a in x[1:])
        p = math.prod(probs[e] for e in errors)
        flags.setdefault(s, [0.0]*4)[2*x[0]+sum(z)%2] += p
    return flags


class CatCapacityTest(unittest.TestCase):
    def test_against_independent_pauli_enumeration(self):
        for n in range(1, 6):
            for f in (0.25, 0.76, 0.81, 0.93, 1.0):
                grouped = cat.cat_flags(n, f)
                for s, p in brute_flags(n, f).items():
                    expected = grouped[sum(s)][1]
                    for a, b in zip(p, expected):
                        self.assertAlmostEqual(a, b, places=13)

    def test_normalization(self):
        for flags in (cat.cat_flags(13, 0.81), list(cat.two_flags(5, 5, 0.81))):
            self.assertAlmostEqual(sum(m*sum(p) for m, p in flags), 1, places=12)
            self.assertTrue(all(x >= -1e-16 for _, p in flags for x in p))

    def test_hashing_and_boundary(self):
        for f in (0.25, 0.75, 0.81, 0.9, 1):
            self.assertAlmostEqual(cat.single_rate(1, f), cat.hashing(f), places=13)
        for n in (1, 3, 5, 13):
            self.assertAlmostEqual(cat.single_rate(n, 1), 1/n)
            self.assertAlmostEqual(cat.single_rate(n, 0.25), -1/n)
        self.assertAlmostEqual(cat.two_rate(3, 3, 1), 1/9)
        self.assertAlmostEqual(cat.two_rate(3, 3, 0.25), -1/9)

    def test_two_level_against_ordered_flag_calculation(self):
        # No multiset aggregation: independent composition including the disputed order in note 36.
        for n, m, f in ((2, 2, .81), (3, 3, .81), (3, 5, .81112), (3, 5, .8097479050213)):
            inner = list(brute_flags(n, f).values())
            flags = []
            for channels in itertools.product(inner, repeat=m):
                outer = {}
                for errors in itertools.product(range(4), repeat=m):
                    # Hadamard swaps the logical x and z of each inner block.
                    xs = [e % 2 for e in errors]
                    zs = [e // 2 for e in errors]
                    s = tuple(x ^ xs[0] for x in xs[1:])
                    p = math.prod(c[e] for c, e in zip(channels, errors))
                    outer.setdefault(s, [0.0]*4)[2*xs[0]+sum(zs)%2] += p
                flags.extend((1, p) for p in outer.values())
            rate = math.fsum(v * (1+math.log2(v/sum(p))) for _, p in flags
                             for v in p if v > 0) / (n*m)
            self.assertAlmostEqual(rate, cat.two_rate(n, m, f), places=12)
            if f == .81112:
                self.assertGreater(rate, 0)
            if f < .81:
                self.assertAlmostEqual(rate, 0, places=12)

    def test_one_level_reductions(self):
        self.assertAlmostEqual(cat.two_rate(1, 5, 0.81), cat.single_rate(5, 0.81))
        self.assertAlmostEqual(cat.two_rate(5, 1, 0.81), cat.single_rate(5, 0.81))

    def test_root_and_input(self):
        root = cat.threshold(cat.hashing)
        self.assertLess(abs(cat.hashing(root)), 1e-12)
        self.assertGreater(cat.single_rate(5, root), 0)
        for n, f in ((0, .8), (3, 1.1), (3, -.1)):
            with self.assertRaises(ValueError):
                cat.cat_flags(n, f)

    def test_cli_output(self):
        with tempfile.TemporaryDirectory(prefix='cat-capacity-test-') as directory:
            output = Path(directory)/'new'/'nested'
            subprocess.run([sys.executable, '-B', str(SCRIPT), '--output', str(output)],
                           check=True, capture_output=True, text=True)
            result = json.loads((output/'metrics.json').read_text())
            self.assertEqual(len(result['comparisons']), 226)
            self.assertFalse(result['paper_reproduced'])
            self.assertEqual(result['best_tested_candidate'], 'cat_5x5')
            refs = [r for r in result['comparisons'] if r['paper'] is not None]
            self.assertEqual(sum(r['source'] == 'Table I' for r in refs), 15)
            self.assertEqual(result['thresholds_passed'], 18)
            self.assertEqual([r['method'] for r in refs if not r['passed']], ['cat_3x5'])
            groups = result['figures']
            self.assertEqual(groups['thresholds']['passed'], 43)
            self.assertEqual([groups[f'cat_{p}']['passed'] for p in range(1, 8)],
                             [79, 206, 100, 215, 98, 217, 99])
            self.assertEqual(len((output/'comparison.csv').read_text().splitlines()), 227)
            self.assertEqual(len((output/'figures.csv').read_text().splitlines()), 1303)
            self.assertTrue((output/'capacity.png').is_file())
            self.assertTrue((output/'sampling.png').is_file())
            stats = list(result['sampling_diagnostic'].values())
            self.assertEqual(sum(s.get('positive_anchors', 0) for s in stats), 202)
            self.assertEqual(sum(s.get('positive_anchors_within_2', 0) for s in stats), 202)
            self.assertEqual(sum(s['curve_only_outside'] for s in stats), 199)
            self.assertEqual(sum(s['polyline_only_outside'] for s in stats), 89)
            with (output/'sampling.csv').open() as stream:
                points = list(csv.DictReader(stream))
            self.assertEqual(len(points), 1259)
            for band, total, curve, line in [(0, 209, 196, 0), (1, 147, 37, 100),
                                              (2, 68, 1, 19), (3, 835, 11, 16)]:
                group = [r for r in points if int(r['band']) == band]
                self.assertEqual(len(group), total)
                self.assertEqual(sum(float(r['curve_distance_ps']) > 2 for r in group), curve)
                self.assertEqual(sum(float(r['polyline_distance_ps']) > 2 for r in group), line)

    def test_grid_and_segments(self):
        for p in range(1, 8):
            grid = cat.sample_grid(p)
            self.assertLess(cat.single_rate(p, grid[0][0]), 0)
            self.assertGreater(grid[1][1], 0)
            self.assertEqual(grid[-1][0], .815)
            for (f, rate), (g, next_rate) in itertools.pairwise(grid):
                self.assertAlmostEqual(g-f, .0001)
                self.assertGreater(next_rate, rate)
        path = [(0, 10), (0, 0), (4, 0)]
        self.assertAlmostEqual(cat.polyline_distance(2, 7, path), 2)
        self.assertAlmostEqual(cat.polyline_distance(7, 4, path), 5)

    def test_archive_and_projection(self):
        with self.assertRaises(ValueError):
            cat.read(cat.BASE/'reference.csv', cat.ARCHIVE)
        f = .812
        x = 572+(f-.8095)*1461/.0055
        y = 601-(1+math.log10(cat.single_rate(5, f)))*1744/5
        _, _, distance = cat.curve_distance(5, x, y, .8096439)
        self.assertLess(distance, .0001)


if __name__ == '__main__':
    unittest.main()
