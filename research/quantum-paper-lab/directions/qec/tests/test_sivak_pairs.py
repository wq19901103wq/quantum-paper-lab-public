import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location('pairs', ROOT/'scripts/sivak_pairs.py')
p = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(p)


class PairsTests(unittest.TestCase):
    def test_math(self):
        self.assertAlmostEqual(p.slope([(1, 2), (2, 4), (3, -1)]), 7/14)
        self.assertAlmostEqual(p.ratio([(1, 2), (9, 9)]), 10)
        self.assertAlmostEqual(p.quantile([0, 10], .25), 2.5)

    def test_enumerations(self):
        r = p.inference([(1, 2)]*4)
        self.assertEqual(len(r['sign_flip_sum_differences']), 16)
        self.assertEqual(len(r['bootstrap_changes_pct']), 256)
        self.assertEqual(r['two_sided_p'], 2/16)
        self.assertEqual(r['percentile95_pct'], [100, 100])

    def test_archive(self):
        rows, details = p.calculate(p.load(ROOT/p.INPUT))
        self.assertEqual(len(rows), 72)
        self.assertEqual(len(details), 72)
        r = rows[0]
        for key, value in [('local_d13', .850596), ('local_d15', .828145),
                           ('paper_d13', .849201), ('paper_d15', .802193)]:
            self.assertAlmostEqual(r[key], value, places=5)
        for d in details:
            self.assertEqual(len(d['pairs']), 4)
            self.assertEqual(len(d['fits']), 9)

    def test_invalid(self):
        with self.assertRaises(ValueError):
            p.inference([(1, 2)])
        with self.assertRaises(ValueError):
            p.ratio([(0, 1)])


if __name__ == '__main__':
    unittest.main()
