"""Checks for the fixed-budget BB-code table and release audit."""

from pathlib import Path
import copy
import math
import statistics
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import graphqec_bb72 as bb


class BB(unittest.TestCase):
    def test_moments(self):
        data = [0, 0, 0, 0, 1, 3, 9, 12, 0, 2]
        for r in (6, 12):
            p, se = bb.moments(len(data), sum(data), sum(k * k for k in data), r)
            q = statistics.mean(data) / 12
            self.assertAlmostEqual((1 - (1 - 2 * p) ** r) / 2, q, places=14)

            def transform(x):
                return (1 - (1 - 2 * x) ** (1 / r)) / 2

            slope = (transform(q + 1e-6) - transform(q - 1e-6)) / 2e-6
            self.assertAlmostEqual(
                se, statistics.stdev(data) * slope / (12 * len(data) ** 0.5), places=10
            )
        self.assertEqual(bb.moments(2, 0, 0, 12), (0, 0))
        with self.assertRaises(ValueError):
            bb.moments(10, 2, 0, 6)

    def test_failed_shot_multiplicity(self):
        # Same number of wrong bits, distributed over different shots.
        single = bb.comparison(72, "GraphQEC", [79988, 12] + [0] * 11)
        burst = bb.comparison(72, "GraphQEC", [79999] + [0] * 11 + [1])
        self.assertEqual(single["local"], burst["local"])
        self.assertEqual(single["local_bits_per_failed_shot"], 1)
        self.assertEqual(burst["local_bits_per_failed_shot"], 12)
        self.assertGreater(burst["local_se"], single["local_se"])
        zero = bb.comparison(72, "GraphQEC", [80000] + [0] * 12)
        self.assertIsNone(zero["local_bits_per_failed_shot"])

    def test_histogram_and_bounds(self):
        for h in [[1000], [1000, -1, 1] + [0] * 10, [1000.0] + [0] * 12, [0] * 13]:
            with self.assertRaises(ValueError):
                bb.check_hist(h, 1000)
        for code, method in bb.REF:
            _, blocks, bits = bb.REF[code, method]
            a, b = divmod(bits, blocks)
            h = [80000 - blocks] + [0] * 12
            h[a], h[a + 1] = blocks - b, b
            row = bb.comparison(code, method, h)
            self.assertEqual(row["verdict"], "within")
            self.assertEqual(row["difference"], 0)
            self.assertEqual(row["block_rate_delta"], 0)
            self.assertAlmostEqual(
                row["author_csv_se"], row["local_independent_bit_se"], places=14
            )
            self.assertLessEqual(abs(row["vs_print"]), 5e-6)
            self.assertEqual(row["local_se"], row["author_se_min"])
            self.assertLess(row["narrow_3se"], row["wide_3se"])
            self.assertEqual(
                bb.comparison(code, method, [80000] + [0] * 12)["verdict"], "outside"
            )

    def test_versions(self):
        cur = bb.read(bb.HERE / "current.json")
        old = bb.read(bb.HERE / "release.json")
        audit = bb.audit(cur, old)
        self.assertEqual(audit["first_release_bp_shots"], 10000)
        self.assertEqual(audit["first_release_bp_wrong_bits"], 4748)
        self.assertEqual(audit["first_release_bp_failed"], 777)
        bad = copy.deepcopy(old)
        bad["circuits"]["72ZX"]["dem"] = "mismatch"
        with self.assertRaises(ValueError):
            bb.audit(cur, bad)
        old["stopping"][5] = [1250] + [0] * 12
        with self.assertRaises(ValueError):
            bb.audit(cur, old)

    def test_incomplete_or_repeated(self):
        for n in (72, 144):
            cache = bb.read(bb.HERE / f"bb{n}.json")
            dem = cache["streams"]["0"]["dem_sha256"]
            for field, value in [
                ("index", 0),
                ("histogram", [999] + [0] * 12),
                ("predictions_sha256", ""),
            ]:
                bad = copy.deepcopy(cache)
                bad["blocks"][1][field] = value
                with self.assertRaises(ValueError):
                    bb.histogram(bad, n, dem)
            bad = copy.deepcopy(cache)
            bad["streams"]["0"]["seed"] += 1
            with self.assertRaises(ValueError):
                bb.histogram(bad, n, dem)
            cache["blocks"].pop()
            with self.assertRaises(ValueError):
                bb.histogram(cache, n, dem)

    def test_full(self):
        cache = {n: bb.read(bb.HERE / f"bb{n}.json") for n in (72, 144)}
        result, rows = bb.calculate(cache)
        self.assertEqual(len(rows), 3)
        self.assertFalse(result["paper_reproduced"])
        self.assertEqual(rows[1]["verdict"], "outside")
        for row in rows:
            self.assertEqual(row["shots"], 80000)
            self.assertTrue(
                math.isclose(row["difference"], row["local"] - row["author"])
            )
            h = result["histograms"][f"{row['code']}-{row['method']}"]
            self.assertEqual(sum(h[1:]), row["local_failed"])
            self.assertEqual(sum(i * x for i, x in enumerate(h)), row["local_bits"])
            self.assertGreater(row["local_se"], row["local_independent_bit_se"])


if __name__ == "__main__":
    unittest.main()
