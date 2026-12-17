import unittest
from decimal import Decimal, localcontext
from pathlib import Path

import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import smith_lengths as sl


class SmithLengthsTests(unittest.TestCase):
    def test_probability_mapping_and_ratio_directions(self):
        with localcontext() as ctx:
            ctx.prec = 70
            p = Decimal("0.2")
            for direction in sl.RATIOS:
                qx, qz = sl.probabilities(p, direction)
                self.assertLess(abs(qx + qz - qx * qz - p), Decimal("1e-65"))
                expected = Decimal(9) if direction == "qx_over_qz_9" else Decimal(1) / 9
                self.assertLess(abs(qx / qz - expected), Decimal("1e-65"))

    def test_m1_is_hashing_and_root_bracket_has_opposite_signs(self):
        with localcontext() as ctx:
            ctx.prec = 80
            for direction in sl.RATIOS:
                for p in (Decimal("0.1"), Decimal("0.25")):
                    self.assertLess(
                        abs(
                            sl.repetition_rate(1, p, direction)
                            - sl.hashing_rate(p, direction)
                        ),
                        Decimal("1e-70"),
                    )
                root = sl.root_for(1, direction)
                self.assertGreater(root["f_lo"], 0)
                self.assertLess(root["f_hi"], 0)

    def test_high_length_entropy_defect_remains_positive(self):
        with localcontext() as ctx:
            ctx.prec = 110
            rate = sl.repetition_rate(128, Decimal("0.29"), "qx_over_qz_9")
            # At high noise the long-code conditional entropy can be too small
            # for binary64 to preserve 1-H; Decimal must retain a signed value.
            self.assertNotEqual(rate, Decimal(0))

    def test_archived_rank_and_all_sign_checks(self):
        import json

        result = json.loads(
            (
                Path(sl.__file__).resolve().parents[1]
                / "results/smith-lengths-20261218/metrics.json"
            ).read_text()
        )
        for direction, item in result["interpretations"].items():
            self.assertEqual(len(item["all_roots"]), 128)
            self.assertTrue(item["bracket_sign_self_test"])
            self.assertTrue(
                all(
                    x["signs_valid"]
                    for x in item["independent_150_digit_checks"].values()
                )
            )
            self.assertEqual(item["best"]["m"], 33 if direction == sl.RATIOS[0] else 1)
            with localcontext() as ctx:
                ctx.prec = 150
                for row in item["all_roots"]:
                    m = row["m"]
                    self.assertGreater(
                        sl.repetition_rate(m, Decimal(row["bracket_lo"]), direction), 0
                    )
                    self.assertLess(
                        sl.repetition_rate(m, Decimal(row["bracket_hi"]), direction), 0
                    )

    def test_small_codes_by_explicit_complement_pairs(self):
        with localcontext() as ctx:
            ctx.prec = 80
            for direction in sl.RATIOS:
                p = Decimal("0.24")
                qx, qz = sl.probabilities(p, direction)
                for m in range(1, 7):
                    self.assertEqual(
                        sl.repetition_rate(m, Decimal(0), direction), Decimal(1) / m
                    )
                    cond = Decimal(0)
                    for x in range(1 << (m - 1)):
                        w = x.bit_count()
                        a = qx**w * (1 - qx) ** (m - w)
                        b = qx ** (m - w) * (1 - qx) ** w
                        cond += (a + b) * sl.h2(a / (a + b))
                    check = (1 - cond - sl.h2((1 - (1 - 2 * qz) ** m) / 2)) / m
                    self.assertLess(
                        abs(check - sl.repetition_rate(m, p, direction)),
                        Decimal("1e-70"),
                    )


if __name__ == "__main__":
    unittest.main()
