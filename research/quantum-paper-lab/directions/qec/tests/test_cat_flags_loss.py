"""Independent physical Pauli sum and flag-loss regression checks."""
import itertools
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import cat_flags_loss as loss
from cat_axes import rate as axes_rate
from cat_capacity import conditional_information


def physical_rate(n, m, f, groups):
    """Enumerate physical errors, retaining only prescribed record labels."""
    label = {w: i for i, g in enumerate(groups) for w in g}
    joint = {}
    probabilities = (f, (1-f)/3, (1-f)/3, (1-f)/3)
    for errors in itertools.product(range(4), repeat=n*m):
        mass = math.prod(probabilities[e] for e in errors)
        record, xs, zs = [], [], []
        for b in range(m):
            block = errors[n*b:n*(b+1)]
            x0 = block[0] >> 1
            w = sum((e >> 1) ^ x0 for e in block[1:])
            record.append(label[w])
            # Fixed inner coordinates, followed by standard Hadamard.
            xs.append(sum(e & 1 for e in block) % 2)
            zs.append(x0)
        outer = tuple(x ^ xs[0] for x in xs[1:])
        key = tuple(record), outer
        logical = 2*xs[0]+sum(zs) % 2
        joint.setdefault(key, [0.0]*4)[logical] += mass
    return conditional_information((1, p) for p in joint.values())/(n*m)


class FlagLossTests(unittest.TestCase):
    def test_partitions(self):
        for n, count in ((1, 1), (2, 2), (3, 5), (5, 52)):
            parts = list(loss.partitions(n))
            self.assertEqual(len(parts), count)
            self.assertEqual(len(set(parts)), count)
            for p in parts:
                loss.validate(n, p)
        for p in ((), ((0,), (0, 1)), ((0,),), ((), (0, 1))):
            with self.assertRaises(ValueError):
                loss.grouped_channels(2, .81, p)

    def test_independent_physical_enumeration(self):
        for n, m in ((2, 2), (3, 2)):
            for groups in loss.partitions(n):
                for f in (.25, .81112, .93, 1.0):
                    self.assertAlmostEqual(loss.rate(n, m, f, groups),
                                           physical_rate(n, m, f, groups), places=12)

    def test_mass_and_full_record(self):
        for n, m in loss.CODES:
            full = tuple((i,) for i in range(n))
            for f in (.25, .75, .81112, .93, 1):
                self.assertAlmostEqual(loss.rate(n, m, f, full),
                                       axes_rate(n, m, f, 'ZYX'), places=13)
                for groups in loss.partitions(n):
                    entries = list(loss.flags(n, m, f, groups))
                    self.assertAlmostEqual(math.fsum(k*sum(p) for k, p in entries),
                                           1.0, places=12)
                    self.assertGreaterEqual(min(v for _, p in entries for v in p),
                                            -1e-15)

    def test_all_results_and_information_order(self):
        result = loss.calculate()
        self.assertEqual(len(result['comparisons']), 109)
        for summary in result['summaries'].values():
            self.assertTrue(summary['entropy_non_decrease'])
            self.assertGreaterEqual(summary['minimum_entropy_increase'], -2e-12)
        expected = (0.809747905021, 0.809522035635, 0.809438577129)
        for (name, summary), root in zip(result['summaries'].items(), expected):
            self.assertAlmostEqual(summary['complete_record_threshold'], root, places=11)
            self.assertGreater(summary['forgotten_threshold'], root)
            self.assertEqual(summary['matching_partitions'],
                             [] if name == 'cat_3x5' else ['0|1|2|3|4'])
        for row in result['comparisons']:
            self.assertGreaterEqual(row['threshold_increase'], -2e-12)
            self.assertAlmostEqual(row['delta'], row['calculated']-row['paper'])
            self.assertEqual(row['passed'], abs(row['delta']) <= 5e-6)


if __name__ == '__main__':
    unittest.main()
