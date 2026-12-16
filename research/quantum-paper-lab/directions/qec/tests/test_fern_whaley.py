import csv
import itertools
import json
import math
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


QEC = Path(__file__).resolve().parents[1]
SCRIPTS = QEC / 'scripts'
sys.path.insert(0, str(SCRIPTS))
import fern_whaley as fw

import cat_capacity as cat


def brute_flags(n, column, p):
    """Enumerate all 4^n physical Pauli errors without using the weight formula."""
    probs = fw.channel_probs(column, p)
    paulis = ((0, 0), (1, 0), (1, 1), (0, 1))  # I, X, Y, Z as (x, z)
    flags = {}
    for errors in itertools.product(range(4), repeat=n):
        xs = [paulis[e][0] for e in errors]
        zs = [paulis[e][1] for e in errors]
        syndrome = tuple(xs[i] ^ xs[0] for i in range(1, n))
        mass = math.prod(probs[e] for e in errors)
        flags.setdefault(syndrome, [0.0] * 4)[2 * xs[0] + sum(zs) % 2] += mass
    return flags


class FernWhaleyTest(unittest.TestCase):
    def test_flags_match_independent_pauli_enumeration(self):
        for n in range(1, 6):
            for column in range(3):
                for p in (0.01, 0.063, 0.112, 0.24):
                    grouped = fw.flags(n, column, p)
                    enumerated = brute_flags(n, column, p)
                    self.assertEqual(len(enumerated), 2 ** (n - 1))
                    for syndrome, masses in enumerated.items():
                        expected = grouped[sum(syndrome)][1]
                        for a, b in zip(masses, expected):
                            self.assertAlmostEqual(a, b, places=14)

    def test_normalization_and_bounds(self):
        for n in range(1, 10):
            for column in range(3):
                for p in (0.0, 0.063, 0.112, 0.25):
                    grouped = fw.flags(n, column, p)
                    self.assertEqual(sum(m for m, _ in grouped), 2 ** (n - 1))
                    total = math.fsum(m * math.fsum(masses)
                                      for m, masses in grouped)
                    self.assertAlmostEqual(total, 1.0, places=13)
                    self.assertTrue(all(v >= -1e-15 for _, masses in grouped
                                        for v in masses))

    def test_main_metric_and_rate_equivalence(self):
        for n in (1, 2, 5, 9):
            for column in range(3):
                for p in (0.0, 0.063, 0.112, 0.25):
                    grouped = fw.flags(n, column, p)
                    direct = math.fsum(
                        m * s * cat.entropy([v / s for v in masses])
                        for m, masses in grouped
                        if (s := math.fsum(masses)) > 0.0
                    )
                    self.assertAlmostEqual(fw.average_conditional_entropy(n, column, p),
                                           direct, places=13)
                    self.assertAlmostEqual(fw.average_conditional_entropy(n, column, p),
                                           1.0 - cat.conditional_information(grouped),
                                           places=13)
                    self.assertAlmostEqual(
                        cat.conditional_information(grouped) / n,
                        (1.0 - direct) / n, places=13)

    def test_reuse_of_cat_capacity_depolarizing(self):
        for n in range(1, 10):
            for p in (0.01, 0.063, 0.112):
                f = 1.0 - 3.0 * p
                ours = fw.flags(n, 0, p)
                old = cat.cat_flags(n, f)
                self.assertEqual(len(ours), len(old))
                for (m1, p1), (m2, p2) in zip(ours, old):
                    self.assertEqual(m1, m2)
                    for a, b in zip(p1, p2):
                        self.assertAlmostEqual(a, b, places=14)
                self.assertAlmostEqual(
                    fw.average_conditional_entropy(n, 0, p),
                    1.0 - cat.single_rate(n, f) * n, places=13)
            old_f = cat.threshold(lambda f, n=n: cat.single_rate(n, f))
            old_p = (1.0 - old_f) / 3.0 * 100.0
            self.assertAlmostEqual(fw.finite_threshold(n, 0), old_p, places=10)

    def test_finite_roots_and_brackets(self):
        for n in range(1, 10):
            for column in range(3):
                p = fw.finite_threshold(n, column) / 100.0
                self.assertAlmostEqual(
                    fw.average_conditional_entropy(n, column, p), 1.0, places=12)
                self.assertGreater(
                    fw.average_conditional_entropy(n, column, p * 0.99), 0.0)
                self.assertLess(
                    fw.average_conditional_entropy(n, column, p * 0.99), 1.0)
                self.assertGreater(
                    fw.average_conditional_entropy(n, column, p * 1.01), 1.0)
        for n in (0, -1, 1.5):
            with self.assertRaises(ValueError):
                fw.flags(n, 0, 0.1)
        for column, p in ((0, 0.4), (2, 0.6), (0, -0.1), (1, 1.1)):
            with self.assertRaises(ValueError):
                fw.flags(1, column, p)

    def test_prop3_roots(self):
        for column in range(3):
            p = fw.prop3_threshold(column) / 100.0
            self.assertGreater(p, 0.0)
            self.assertLess(p, 0.5)
            self.assertLess(abs(fw.prop3_residual(p, column)), 1e-12)
            self.assertEqual(fw.prop3_residual(0.0, column), 0.0)
            self.assertLess(fw.prop3_residual(p * 0.99, column) *
                            fw.prop3_residual(p * 1.01, column), 0.0)
        # The quadratic column also has a high-noise equality root near 89.3%.
        self.assertLess(fw.prop3_residual(0.89, 1) *
                        fw.prop3_residual(0.90, 1), 0.0)
        self.assertGreater(fw.prop3_threshold(1), 10.0)
        self.assertLess(fw.prop3_threshold(1), 11.0)

    def test_independent_column_closed_form(self):
        # Section II gives this root separately from Proposition 3.
        p = 0.5 - math.sqrt(2 * math.sqrt(5) - 2) / 4
        self.assertAlmostEqual(fw.prop3_threshold(1), p * 100, places=12)

    def test_cli_table_and_comparison(self):
        with tempfile.TemporaryDirectory(prefix='fern-whaley-test-') as directory:
            output = Path(directory) / 'new' / 'nested' / 'metrics.json'
            subprocess.run(
                [sys.executable, '-B', str(SCRIPTS / 'fern_whaley.py'),
                 '--output', str(output)],
                check=True, capture_output=True, text=True,
            )
            result = json.loads(output.read_text())
            self.assertEqual(result['cells_total'], 30)
            self.assertEqual(len(result['comparisons']), 30)
            self.assertEqual(result['tolerance_percentage_points'], 5e-9)
            self.assertEqual(result['training_steps'], 0)
            self.assertEqual(result['cells_passed'], 27)
            self.assertFalse(result['paper_reproduced'])
            failed = [r for r in result['comparisons'] if not r['passed']]
            self.assertEqual(len(failed), 3)
            self.assertEqual(
                [(r['n'], r['column']) for r in failed],
                [(1, 'pX=pY=pZ=p'),
                 ('inf', 'pX=pZ=p-p^2,pY=p^2'),
                 ('inf', 'pX=pZ=p,pY=0')],
            )
            self.assertTrue(all(abs(r['delta']) <= 5e-9
                                for r in result['comparisons'] if r['passed']))
            self.assertTrue(all(abs(r['delta']) > 5e-9
                                for r in failed))
            best = {r['column']: r['n']
                    for r in result['best_finite_by_column']}
            self.assertEqual(best, {
                'pX=pY=pZ=p': 5,
                'pX=pZ=p-p^2,pY=p^2': 7,
                'pX=pZ=p,pY=0': 1,
            })
            csv_path = output.parent / 'comparison.csv'
            self.assertTrue(csv_path.is_file())
            with csv_path.open() as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(len(rows), 30)
            self.assertEqual(list(rows[0]), ['n', 'column', 'source', 'paper',
                                             'calculated', 'delta', 'tolerance',
                                             'passed'])
            for row in rows:
                delta = float(row['calculated']) - float(row['paper'])
                self.assertAlmostEqual(delta, float(row['delta']), places=12)
                self.assertEqual(row['passed'], str(abs(delta) <= 5e-9))


if __name__ == '__main__':
    unittest.main()
