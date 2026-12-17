import csv
import itertools
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

QEC = Path(__file__).resolve().parents[1]
SCRIPTS = QEC / 'scripts'
sys.path.insert(0, str(SCRIPTS))
import fern_adaptive as fa
import fern_third as ft


def independent_joint(probabilities):
    """Independent 4^5 enumeration, deliberately without convolution code."""
    joint = [0.0] * 64
    for errors in itertools.product(range(4), repeat=5):
        state = 0
        for pos, error in enumerate(errors):
            dx, dz = fa.increments('five')[pos]
            if error == 1:
                state ^= dx
            elif error == 2:
                state ^= dx ^ dz
            elif error == 3:
                state ^= dz
        joint[state] += math.prod(p[e] for p, e in zip(probabilities, errors, strict=True))
    return joint


class FernThirdTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = 0.062985
        cls.one = ft.level_one_posteriors(cls.p)
        cls.two = ft.level_two_posteriors(cls.p)
        # One shared solve for all lower-level root and output tests.
        cls.lower = ft.lower_comparisons()

    def test_level_one_two_roots_and_residuals(self):
        self.assertEqual([row['level'] for row in self.lower], [1, 2])
        for row in self.lower:
            self.assertTrue(row['passed'])
            self.assertLessEqual(abs(row['delta']), 5e-9)
            self.assertLess(abs(row['residual']), 2e-13)
            p = row['calculated'] / 100.0
            self.assertAlmostEqual(fa.entropy('five', 'III', row['level'], p),
                                   1.0, delta=2e-13)
            self.assertEqual(row['role'], 'validation')

    def test_level_two_20_classes_weights_and_entropy(self):
        self.assertEqual(len(self.one), 2)
        self.assertEqual(len(self.two), 20)
        self.assertAlmostEqual(math.fsum(w for w, _ in self.one), 1.0, places=13)
        self.assertAlmostEqual(math.fsum(w for w, _ in self.two), 1.0, places=13)
        for weight, row in self.two:
            self.assertGreater(weight, 0.0)
            self.assertAlmostEqual(math.fsum(row), 1.0, places=13)
        # Merging equal shifted posteriors must preserve the complete old
        # ordered-branch level-two entropy, not an averaged-channel shortcut.
        self.assertAlmostEqual(ft.posterior_entropy(self.two),
                               fa.entropy('five', 'III', 2, self.p), places=13)

    def test_exact_posterior_identities(self):
        # Unnormalized rows have degree <=25 in the identity weight w.
        # A normalized equality cross-multiplies to degree <=50. Checking the
        # same shifts at 51 distinct integer weights proves the identities.
        records, count = ft.level_two_layout()
        for w in range(4,55):
            tables = ft.level_one_layout(w)
            self.assertEqual(tables[:2],ft.level_one_layout()[:2])
            one = tables[2]
            reps = {}
            for item, group in itertools.groupby(records,lambda r:r[0]):
                rows = ft.syndrome_rows(ft.convolve([one[k] for k in item]))
                for _, syndrome, index, shift in group:
                    row = rows[syndrome]
                    a = tuple(row[j^shift] for j in range(4))
                    b = reps.setdefault(index,a)
                    self.assertTrue(all(x*sum(b)==y*sum(a) for x,y in zip(a,b)))
            self.assertEqual(len(reps),count)

    def test_xor_shift_merging_does_not_permute_paulis(self):
        row = (8, 2, 1, 4)  # I,X,Y,Z
        key, shift = ft.canonical_integer(row)
        shifted = tuple(3 * row[j ^ 3] for j in range(4))
        shifted_key, _ = ft.canonical_integer(shifted)
        self.assertEqual(key, shifted_key)
        arbitrary_xyz_swap = (row[0], row[2], row[1], row[3])
        self.assertNotEqual(key, ft.canonical_integer(arbitrary_xyz_swap)[0])
        self.assertIn(shift, range(4))

    def test_asymmetric_pauli_order_against_independent_enumeration(self):
        probabilities = [(0.65, 0.02, 0.12, 0.21),
                         (0.87, 0.08, 0.04, 0.01),
                         (0.79, 0.11, 0.02, 0.08),
                         (0.90, 0.08, 0.01, 0.01),
                         (0.51, 0.14, 0.14, 0.21)]
        expected = independent_joint(probabilities)
        actual = ft.convolve(probabilities)
        self.assertAlmostEqual(math.fsum(actual), 1.0, places=13)
        for a, b in zip(actual, expected, strict=True):
            self.assertAlmostEqual(a, b, places=13)
        self.assertAlmostEqual(fa.row_entropy(actual), fa.row_entropy(expected), places=13)
        for k, row in enumerate(ft.syndrome_rows(actual)):
            for j, state in enumerate((0,1,3,2)):
                self.assertAlmostEqual(row[j],expected[4*k+state],places=13)

    def test_dihedral_orbits_weights_and_small_exact_sum(self):
        for n in (1, 2, 3):
            orbits = ft.dihedral_orbits(n)
            self.assertEqual(len(orbits), ft.orbit_count(n))
            self.assertEqual(sum(size for _, size in orbits), n ** 5)
        self.assertEqual(ft.orbit_count(20), 324008)
        classes = ((0.2, (0.70, 0.10, 0.05, 0.15)),
                   (0.3, (0.40, 0.25, 0.20, 0.15)),
                   (0.5, (0.55, 0.05, 0.30, 0.10)))
        direct_terms = []
        for item in itertools.product(range(3), repeat=5):
            branch = math.prod(classes[k][0] for k in item)
            direct_terms.append(branch * fa.outer_orbit_entropy('five', classes, item))
        self.assertAlmostEqual(ft.level_three_reference(classes),
                               math.fsum(direct_terms), places=13)

    def test_csv_and_json_output_without_repeating_large_enumeration(self):
        with tempfile.TemporaryDirectory(prefix='fern-third-test-') as directory:
            output = Path(directory) / 'nested' / 'metrics.json'
            ft.write_results(output, {'comparisons': self.lower})
            loaded = json.loads(output.read_text())
            self.assertEqual(len(loaded['comparisons']), 2)
            with (output.parent / 'comparison.csv').open() as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(len(rows), 2)
            for row in rows:
                delta = float(row['calculated']) - float(row['paper'])
                self.assertAlmostEqual(float(row['delta']), delta, places=12)
                self.assertTrue(row['delta'].startswith(('+', '-')))
                self.assertEqual(row['passed'], str(abs(delta) <= 5e-9))

    def test_cpp_block_kernel_if_compiler_is_available(self):
        probabilities = [(0.65, 0.02, 0.12, 0.21),
                         (0.87, 0.08, 0.04, 0.01),
                         (0.79, 0.11, 0.02, 0.08),
                         (0.90, 0.08, 0.01, 0.01),
                         (0.51, 0.14, 0.14, 0.21)]
        with tempfile.TemporaryDirectory(prefix='fern-third-cpp-test-') as directory:
            executable = ft.compile_kernel(directory)
            edge = ft.rounding_edge(executable)
            self.assertTrue(edge['above_one'])
            self.assertGreater(edge['entropy_lower_numerator'],edge['scale'])
            self.assertGreater(edge['residual_lower_bits'],1e-10)
            raw = ' '.join(str(v) for row in probabilities for v in row) + '\n'
            completed = subprocess.run([str(executable), '--block'], input=raw,
                                       text=True, capture_output=True, check=True, timeout=30)
            actual = [float(v) for v in completed.stdout.split()]
            expected = independent_joint(probabilities)
            self.assertEqual(len(actual), 64)
            for a, b in zip(actual, expected, strict=True):
                self.assertAlmostEqual(a, b, places=13)

    def test_unrounded_target_and_separate_display_diagnostic(self):
        result = json.loads((QEC/'results/fern-third-20261217/metrics.json').read_text())
        row = result['comparisons'][-1]
        self.assertEqual(row['level'],3)
        self.assertLess(abs(row['residual']),2e-13)
        self.assertLess(row['delta'],-ft.TOLERANCE)
        self.assertFalse(row['passed'])
        self.assertFalse(result['target_reproduced'])
        check = ft.display_checks(row)
        self.assertEqual(check,result['display_checks'])
        self.assertEqual(check['count'],11)
        self.assertEqual(check['matched']['direct'],9)
        self.assertEqual(check['matched']['nine_half_up'],10)
        self.assertEqual(check['matched']['upper_11'],10)

    def test_cli_contract_and_missing_compiler_is_explicit(self):
        help_run = subprocess.run([sys.executable, '-B', str(SCRIPTS / 'fern_third.py'),
                                   '--help'], capture_output=True, text=True, check=False)
        self.assertEqual(help_run.returncode, 0)
        self.assertIn('--output', help_run.stdout)
        with tempfile.TemporaryDirectory(prefix='fern-third-cli-test-') as directory:
            output = Path(directory) / 'metrics.json'
            environment = dict(os.environ, CXX=str(Path(directory) / 'no-such-compiler'))
            failed = subprocess.run([sys.executable, '-B', str(SCRIPTS / 'fern_third.py'),
                                     '--output', str(output)], env=environment,
                                    capture_output=True, text=True, check=False, timeout=60)
            self.assertNotEqual(failed.returncode, 0)
            self.assertIn('compiler not found', failed.stderr)
            self.assertIn('level 3 was not computed', failed.stderr)
            self.assertFalse(output.exists())


if __name__ == '__main__':
    unittest.main()
