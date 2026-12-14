"""Independent small physical enumeration and regression of axis conventions."""
import csv
import itertools
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1]/'scripts'
sys.path.insert(0, str(SCRIPTS))
import cat_axes as axes
import cat_capacity as old


def physical_rate(n, m, f, permutation):
    # Direct 4**(n*m) physical enumeration; no syndrome weight classes,
    # multiset compression or parity-contrast formula.
    labels = ((0, 0), (0, 1), (1, 0), (1, 1))  # I,Z,X,Y
    permutations = [permutation]*m if isinstance(permutation, str) else permutation
    mappings = []
    for permutation in permutations:
        mapping = [0]*4
        for a, b in zip('XYZ', permutation):
            mapping[axes.PAULI[a]] = axes.PAULI[b]
        mappings.append(mapping)
    buckets = {}
    q = (1-f)/3
    for errors in itertools.product(range(4), repeat=n*m):
        syndrome, xs, zs = [], [], []
        for block in range(m):
            bits = [labels[e] for e in errors[block*n:(block+1)*n]]
            syndrome.extend(x ^ bits[0][0] for x, _ in bits[1:])
            logical = 2*bits[0][0] + sum(z for _, z in bits)%2
            x, z = labels[mappings[block][logical]]
            xs.append(x)
            zs.append(z)
        syndrome.extend(x ^ xs[0] for x in xs[1:])
        p = math.prod(f if e == 0 else q for e in errors)
        buckets.setdefault(tuple(syndrome), [0.0]*4)[2*xs[0]+sum(zs)%2] += p
    # Independently evaluate sum p*(1+log2(p/p_s)).
    return math.fsum(p*(1+math.log2(p/sum(values)))
                     for values in buckets.values() for p in values if p > 0)/(n*m)


class CatAxesTest(unittest.TestCase):
    def test_all_permutations_against_physical_errors(self):
        for a in axes.AXES:
            for n, m in ((2, 2), (2, 3)):
                for f in (.25, .81112, .93, 1.0):
                    with self.subTest(axes=a, n=n, m=m, f=f):
                        self.assertAlmostEqual(axes.rate(n, m, f, a),
                                               physical_rate(n, m, f, a), places=13)

    def test_hadamard_and_no_exchange_reductions(self):
        for n, m in axes.CANDIDATES:
            for f in (.80952, .81112, .9):
                self.assertAlmostEqual(axes.rate(n, m, f, 'ZYX'), old.two_rate(n, m, f), places=14)
                self.assertAlmostEqual(axes.rate(n, m, f, 'XYZ'), old.single_rate(n*m, f), places=13)

    def test_normalization_and_edges(self):
        for a in axes.AXES:
            flags = list(axes.flags(5, 5, .81112, a))
            self.assertAlmostEqual(math.fsum(m*sum(p) for m, p in flags), 1, places=13)
            self.assertTrue(all(v >= -1e-16 for _, p in flags for v in p))
            self.assertAlmostEqual(axes.rate(3, 5, 1, a), 1/15)
            self.assertAlmostEqual(axes.rate(3, 5, .25, a), -1/15)
        self.assertEqual(axes.permute((1, 2, 3, 4), 'XYZ'), (1, 2, 3, 4))
        self.assertEqual(axes.permute((1, 2, 3, 4), 'ZYX'), (1, 3, 2, 4))
        for a in ('XXZ', '', 'xyz'):
            with self.assertRaises(ValueError):
                axes.rate(3, 5, .81, a)

    def test_blockwise_classes_against_physical_enumeration(self):
        for pattern in itertools.product(axes.AXES, repeat=2):
            k = sum(a[2] == 'Z' for a in pattern)
            self.assertAlmostEqual(axes.mixed_rate(2, 2, .81112, k),
                                   physical_rate(2, 2, .81112, pattern), places=13)
        for pattern in itertools.product(('XYZ', 'ZYX'), repeat=3):
            k = pattern.count('XYZ')
            self.assertAlmostEqual(axes.mixed_rate(2, 3, .93, k),
                                   physical_rate(2, 3, .93, pattern), places=13)
        for n, m in axes.CANDIDATES:
            for k, a in ((0, 'ZYX'), (m, 'XYZ')):
                self.assertAlmostEqual(axes.mixed_rate(n, m, .81112, k),
                                       axes.rate(n, m, .81112, a), places=14)
            for k in range(m+1):
                self.assertAlmostEqual(sum(mult*sum(p) for mult, p in
                                           axes.mixed_flags(n, m, .81, k)), 1, places=12)

    def test_cli_and_all_reference_rows(self):
        with tempfile.TemporaryDirectory(prefix='cat-axes-test-') as directory:
            output = Path(directory)/'nested'/'metrics.json'
            subprocess.run([sys.executable, '-B', str(SCRIPTS/'cat_axes.py'), '--output', str(output)],
                           check=True, capture_output=True, text=True)
            result = json.loads(output.read_text())
            self.assertEqual(len(result['comparisons']), 95)
            self.assertEqual(len(result['uniform_axes_pass_counts']), 6)
            self.assertEqual(result['feasible_uniform_axes'], [])
            self.assertFalse(result['paper_reproduced'])
            self.assertEqual(result['block_dependent_axes']['cat_3x5']['matching_fixed_z_block_counts'], [])
            single = [r for r in result['comparisons'] if r['axes'] == 'single']
            self.assertEqual(len(single), 15)
            self.assertTrue(all(r['passed'] for r in single))
            for r in result['comparisons']:
                if r['metric'] == 'rate_at_paper_threshold':
                    self.assertIsNone(r['paper'])
                    self.assertIsNone(r['delta'])
            with output.with_name('comparison.csv').open() as stream:
                self.assertEqual(len(list(csv.DictReader(stream))), 95)


if __name__ == '__main__':
    unittest.main()
