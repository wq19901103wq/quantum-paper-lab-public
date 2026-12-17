import csv
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import fern_special_v1 as v1


class SpecialCodeTest(unittest.TestCase):
    def test_phase_checks_determine_same_cosets(self):
        # Local reference phases, then references of references. These linear
        # checks recover the flat phase checks on every basis vector.
        for offset in range(25):
            z = [int(i == offset) for i in range(25)]
            local = [z[i] ^ z[i // 5 * 5] for i in range(25)]
            cross = [z[5 * j] ^ z[0] for j in range(5)]
            flat = [z[i] ^ z[0] for i in range(25)]
            self.assertEqual([local[i] ^ cross[i // 5] for i in range(25)], flat)
            self.assertEqual([flat[i] ^ flat[i // 5 * 5] for i in range(25)], local)
            self.assertEqual(flat[::5], cross)

    def test_syndrome_sum(self):
        p = 0.1122
        channel = v1.fern_independent
        self.assertAlmostEqual(
            channel.finite_entropy(5, 5, p),
            channel.logical_conditional_entropy(5, 5, p),
            places=12,
        )

    def test_printed_columns_and_limits(self):
        data = json.loads(
            (ROOT / "results/fern-special-v1-20261217/metrics.json").read_text()
        )
        rows = data["comparisons"]
        self.assertEqual([(x["inner"], x["outer"]) for x in rows], list(v1.SIZES) * 2)
        self.assertEqual([x["passed"] for x in rows], [False, False] + [True] * 6)
        self.assertEqual(data["passed"], 6)
        self.assertAlmostEqual(
            rows[3]["delta_pp"] - rows[3]["extra_digit_delta_pp"], 0.0001
        )
        self.assertAlmostEqual(rows[7]["local_pct"], 11.25155076919, places=10)
        for x in rows:
            self.assertEqual(x["passed"], abs(x["delta_pp"]) <= x["tolerance_pp"])
            self.assertLess(abs(x["residual_bits"]), 1e-11)
        with (ROOT / "results/fern-depolarizing-20261217/comparison.csv").open() as f:
            ref = {
                (int(x["inner"]), int(x["outer"])): float(x["calculated_p_percent"])
                for x in csv.DictReader(f)
            }
        for x in rows[:4]:
            self.assertAlmostEqual(
                x["local_pct"], ref[x["inner"], x["outer"]], places=11
            )
