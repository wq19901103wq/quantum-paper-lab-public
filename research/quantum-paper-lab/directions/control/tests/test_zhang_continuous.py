import csv
from decimal import Decimal, localcontext
from fractions import Fraction
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import zhang_continuous as z


class ContinuousTests(unittest.TestCase):
    def test_exact_interval_arithmetic(self):
        a, b = z.I("-2", "3"), z.I("4", "5")
        self.assertEqual((a * b).values(), [-10.0, 15.0])
        self.assertEqual(a.square().values(), [0.0, 9.0])
        self.assertEqual((b / z.I(2)).values(), [2.0, 2.5])
        with self.assertRaises(ValueError):
            b / a
        for f in (Fraction(2), Fraction(1, 7), Fraction(10001, 100)):
            q = z.I(f).sqrt()
            self.assertLessEqual(q.a * q.a, f)
            self.assertGreaterEqual(q.b * q.b, f)

    def test_transcendental_independent_precision(self):
        for x in (-6.0, -4.65366166, 13.74736169, 14.0):
            q = z.db(x)
            with localcontext() as ctx:
                ctx.prec = 100
                v = (Decimal.from_float(x) / 10 * Decimal(10).ln()).exp()
                self.assertLessEqual(q.a, Fraction(v))
                self.assertGreaterEqual(q.b, Fraction(v))

    def test_independent_spectrum_corners(self):
        rows = z.inputs()
        self.assertEqual(len(rows), 6)
        lo, hi = max(r["e"].a for r in rows), min(r["e"].b for r in rows)
        # Independent 80-digit physical formulas: recover L from G, then
        # derive b^2 separately from each measured branch. Corner checks
        # supplement the inclusion proof; they do not establish exclusion.
        with localcontext() as ctx:
            ctx.prec = 80

            def d(f):
                return Decimal(f.numerator) / Decimal(f.denominator)

            c = Decimal(".988") * Decimal(".990") ** 2 * Decimal(".943")
            for r in rows:
                outer = z.b_bounds(r, z.I(lo, hi), r["x"])
                for ef in (lo, hi):
                    for xf in (r["x"].a, r["x"].b):
                        e, x, p = d(ef), d(xf), Decimal.from_float(r["power_mw"]) / 1000
                        loss = 2 * (e * p).sqrt() / x - Decimal(".1")
                        eta = c * Decimal(".1") / (Decimal(".1") + loss)
                        bands = []
                        for key, sign in (("u", 1), ("v", -1)):
                            q = r[key]
                            bands.append(
                                (
                                    4 * eta * x / d(q.b) - (1 + sign * x) ** 2,
                                    4 * eta * x / d(q.a) - (1 + sign * x) ** 2,
                                )
                            )
                        lower = max(Decimal(0), *(v[0] for v in bands))
                        upper = min(v[1] for v in bands)
                        self.assertLessEqual(d(outer[0]), lower)
                        self.assertGreaterEqual(d(outer[1]), upper)

    def test_certificate_and_budget(self):
        rows = z.inputs()
        result = z.solve(rows)
        self.assertEqual(result["status"], "empty")
        self.assertEqual(result["visited"], 1)
        self.assertGreater(result["minimum_exclusion_gap_b2"], 0.00056)
        self.assertEqual(z.solve(rows, 0)["status"], "unresolved")
        # Artificial identical points admit the same central E,x,b^2;
        # budget exhaustion must not be mislabeled empty.
        x, e, b = z.I(".5"), z.I(".02"), z.I(".1")
        k = (4 * e * 20 * z.I(".001")).sqrt()
        amp = 4 * z.C * z.T * x.square() / k
        r = dict(
            power_mw=20, x=x, e=e, u=amp / ((1 + x).square() + b), v=amp / ((1 - x).square() + b)
        )
        self.assertEqual(z.solve([r], 5)["status"], "unresolved")

    def test_cli_determinism_and_lf(self):
        script = Path(z.__file__)
        with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as tmp:
            output = Path(tmp) / "metrics.json"
            cmd = [sys.executable, "-B", str(script), "--output", str(output)]
            subprocess.run(cmd, check=True, capture_output=True)
            first = output.read_bytes()
            subprocess.run(cmd, check=True, capture_output=True)
            self.assertEqual(first, output.read_bytes())
            m = json.loads(first)
            self.assertFalse(m["paper_reproduced"])
            table = output.with_name("comparison.csv")
            self.assertNotIn(b"\r", table.read_bytes())
            with table.open() as handle:
                self.assertEqual(len(list(csv.DictReader(handle))), 6)
            self.assertNotIn(str(Path.home()).encode(), first)


if __name__ == "__main__":
    unittest.main()
