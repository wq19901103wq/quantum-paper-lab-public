import unittest
from fractions import Fraction
from scripts import w_certificate as wc


class CertificateTests(unittest.TestCase):
    def test_analytic_inequalities(self):
        wc.check_constants()

    def test_generated_homogeneous_degrees(self):
        p, h = wc.homogeneous()
        self.assertTrue(p)
        self.assertTrue(h)
        self.assertEqual(max(sum(e) for e in p), 6)
        self.assertEqual(max(sum(e) for e in h), 12)
        self.assertTrue(all(isinstance(c, Fraction) for c in p.values()))
        self.assertTrue(all(isinstance(c, Fraction) for c in h.values()))

    def test_box_cover_complete(self):
        p, h = wc.homogeneous()
        for label, poly, n in (("P", p, 6), ("H", h, 12)):
            stats, bad = wc.certify(poly, label, n)
            self.assertFalse(bad)
            self.assertEqual(len(stats), 4)
            self.assertTrue(all(x["complete"] for x in stats))
            self.assertEqual(
                [x["bernstein_leaves"] for x in stats],
                [11, 11, 11, 17] if n == 6 else [45, 13, 13, 18],
            )
            for x in stats:
                self.assertEqual(
                    x["boxes"], 2 * (x["bernstein_leaves"] + x["analytic_leaves"]) - 1
                )
            self.assertLessEqual(max(x["max_depth"] for x in stats), 15)

    def test_localization_region(self):
        self.assertTrue(wc.analytic("P", 0, (Fraction(0),) * 3, (Fraction(1, 10),) * 3))
        self.assertFalse(wc.analytic("H", 0, (Fraction(0),) * 3, (Fraction(1),) * 3))


if __name__ == "__main__":
    unittest.main()
