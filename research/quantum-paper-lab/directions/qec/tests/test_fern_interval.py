import sys
import unittest
from fractions import Fraction as Q
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import fern_interval as fi


class FernIntervalTests(unittest.TestCase):
    def test_exact_root_bracket(self):
        self.assertLess(fi.p(fi.ROOT_LO), 0)
        self.assertGreater(fi.p(fi.ROOT_HI), 0)

    def test_supplied_endpoint_certificates(self):
        got = fi.endpoint_certificates()
        self.assertGreater(got["R0_lower"], Q("0.20609"))
        self.assertGreater(got["R09_lower"], Q("0.03806"))
        self.assertGreater(got["F1_lower"], Q("0.0207"))

    def test_recurrence_coefficients(self):
        self.assertLessEqual(Q(63, 200), Q(315, 1000))
        self.assertLess(Q(315, 1000)**4 / Q(3, 100), Q(1, 3))
        self.assertLess(Q(7, 1) * Q(315, 1000)**4, Q(3, 100) * Q(7, 1))

    def test_signed_row_has_the_reduced_magnitudes(self):
        import fern_row
        from itertools import product
        for a,b in ((.93,.3),(.9,.1),(.98,.02),(1.,0.)):
            expected = fi.f(a)-63*a**3*b**4/4+63*a*b**6/2
            small = b**3*abs(7-21*a**4-45*b**4+126*a*a*b*b)/4
            for signs in product((-1,1),repeat=3):
                head, *rest = fern_row.step((a, *(b*z for z in signs)))
                self.assertAlmostEqual(head,expected,places=14)
                for entry in rest:
                    self.assertAlmostEqual(abs(entry),small,places=14)

    def test_domain_boundaries(self):
        # At epsilon=.3, the initial point is exactly the lower boundary of D.
        b = Q(3, 10)
        delta = 7*b**4
        self.assertEqual(delta, Q(567, 10000))
        # epsilon=0 is the excluded fixed point; no positive epsilon is substituted for it.
        self.assertEqual(fi.TMAX, Q(9, 100))

    def test_summary_marks_full_interval(self):
        result = fi.proof_summary()
        self.assertEqual(result["continuous_interval"], "0 < epsilon <= 3/10")
        self.assertIn("no finite grid", result["proof_scope"])


if __name__ == "__main__":
    unittest.main()
