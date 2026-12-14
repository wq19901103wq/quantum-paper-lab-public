"""Tests run with the Python standard library."""
import csv
import subprocess
import tempfile
import json
import sys
import unittest
from decimal import Decimal, localcontext
from fractions import Fraction as Q
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import dense_bounds as d


class BoundsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.metrics, cls.rows = d.evaluate()

    def test_log_enclosures(self):
        with localcontext() as ctx:
            ctx.prec = 90
            for x in (Q(1, 1000), Q(1, 2), Q(1), Q(2), Q(10), Q(1234567, 13)):
                lo, hi = d.log_bounds(x)
                ref = (Decimal(x.numerator)/Decimal(x.denominator)).ln()
                self.assertLessEqual(Decimal(lo.numerator)/Decimal(lo.denominator), ref)
                self.assertGreaterEqual(Decimal(hi.numerator)/Decimal(hi.denominator), ref)
                self.assertLess(hi-lo, Q(1, 10**55))
        with self.assertRaises(ValueError):
            d.log_bounds(0)

    def test_root_and_six_printed_values(self):
        lo, hi = map(Q, self.metrics["thermal_root"]["exact"])
        self.assertLess(d.gap(lo)[1], 0)
        self.assertGreater(d.gap(hi)[0], 0)
        self.assertEqual(hi-lo, Q(2, 2**d.STEPS))
        self.assertLess(hi, Q("1.8835"))
        self.assertEqual([r["passed"] for r in self.rows],
                         [False, True, True, True, True, True])
        for x in (lo, hi):
            self.assertLess(max(abs(v) for v in d.gap(x)), Q(3, 10**28))

    def test_entire_rounding_interval(self):
        box = self.metrics["simultaneous_rounding"]
        self.assertEqual((box["active_lower"], box["active_upper"]), ("n", "r"))
        lo = Q(box["feasible_n_lower_endpoint"]["exact"][0])
        hi0, hi1 = map(Q, box["feasible_n_upper_endpoint"]["exact"])
        self.assertEqual(lo, Q("1.8835"))
        for key, p, h in d.TARGETS["thermal"]:
            p, h = Q(p), Q(h)
            self.assertGreaterEqual(d.coordinate(lo, key)[0], p-h)
            self.assertLessEqual(d.coordinate(hi0, key)[1], p+h)
        self.assertGreater(d.coordinate(hi1, "r")[0], Q(".78095"))
        a, b = map(Q, box["capacity_residual_infimum"]["exact"])
        self.assertLess(Q(".00000449032430714"), a)
        self.assertLess(b, Q(".00000449032430716"))
        self.assertFalse(box["true_root_intersects"])

    def test_cli_outputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / 'one/metrics.json'
            subprocess.run([sys.executable, '-B', d.__file__, '--output', str(output)], check=True)
            self.assertEqual(json.loads(output.read_text())["rounding_rows"], self.rows)
            table = output.with_name('comparison.csv')
            with table.open() as fp:
                records = list(csv.DictReader(fp))
            self.assertEqual(len(records), 6)
            self.assertEqual(Q(records[3]['tolerance']), Q(1, 10**9))
            for path in (output, table):
                self.assertNotIn(b'\r', path.read_bytes())

    def test_analytic_identity_and_squeezed_box(self):
        for n in (Q(1, 10), Q(1), Q(2), Q(100)):
            q = n*n+n+1
            p = -n**4-2*n**3+2*n*n+3*n+1
            self.assertEqual((-2*n*n-2*n+1)/q**2+1/(n*(n+1)),
                             p/(n*(n+1)*q**2))
        boxes = self.metrics["squeezed_rounding_constraints_in_n"]
        low = Q(boxes["r"]["lower_endpoint"]["exact"][1])
        high = Q(boxes["r"]["upper_endpoint"]["exact"][0])
        self.assertLess(low, 1)
        self.assertGreater(high, 1)
        for key, p, h in d.TARGETS["squeezed"]:
            p, h = Q(p), Q(h)
            self.assertGreaterEqual(d.coordinate(low, key)[0], p-h)
            self.assertLessEqual(d.coordinate(high, key)[1], p+h)


if __name__ == "__main__":
    unittest.main()
