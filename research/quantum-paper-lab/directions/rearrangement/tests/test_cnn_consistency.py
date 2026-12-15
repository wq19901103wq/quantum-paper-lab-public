import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import cnn_consistency as cc


class CNNConsistencyTests(unittest.TestCase):
    def test_rounding_count_ranges(self):
        self.assertEqual(cc.count_range(40000, 8785), (35138, 35141))
        self.assertEqual(cc.count_range(800, 0), (0, 0))
        # 49.995% half-up 到 50.00%，50.005% 到 50.01%，上界不包含在 50.00
        self.assertEqual(cc.count_range(20000, 5000), (9999, 10000))

    def test_rounding_sum_ranges(self):
        self.assertEqual(cc.sum_range(40000, 49, 9963), (7155, 7350))
        self.assertEqual(cc.sum_range(40000, 100, 9963), (14601, 15000))
        self.assertEqual(cc.sum_range(800, 49, 5762), (16612, 16614))

    def test_threshold_equivalence(self):
        self.assertEqual(cc.thresholds(49), (0, 0, 0))
        self.assertEqual(cc.thresholds(81), (1, 0, 0))
        self.assertEqual(cc.thresholds(169), (3, 1, 0))
        self.assertEqual(cc.thresholds(100), (2, 1, 0))
        self.assertEqual(cc.thresholds(441), (8, 4, 0))
        self.assertEqual(cc.tier_names((0, 0, 0)), "98=99=100")
        self.assertEqual(cc.tier_names((1, 0, 0)), "99=100")
        self.assertEqual(cc.tier_names((3, 1, 0)), "distinct")
        self.assertEqual(cc.tier_names((0, 0, 0)), "98=99=100")
        self.assertEqual(cc.tier_names((0, 2, 0)), "distinct")

    def assert_witness_valid(self, row):
        self.assertTrue(row["feasible"])
        self.assertIsNone(row["reason"])
        dist = {int(k): v for k, v in row["witness_error_count_freq"].items()}
        self.assertTrue(all(v > 0 for v in dist.values()))
        self.assertLessEqual(len(dist), 3)
        self.assertEqual(sum(dist.values()), row["test_samples"])
        total = sum(k * v for k, v in dist.items())
        self.assertGreaterEqual(total, row["observed_error_sum"][0])
        self.assertLessEqual(total, row["observed_error_sum"][1])
        self.assertGreaterEqual(total, row["allowed_error_sum"][0])
        self.assertLessEqual(total, row["allowed_error_sum"][1])
        self.assertTrue(all(0 <= k <= row["atoms"] for k in dist))
        if row["prediction"] == "bijection":
            self.assertNotIn(1, dist)

    def test_paper_10_grid_denominator_effect(self):
        rows = cc.analyze("paper", 10, 7, 40000, 9963, 8785, False)
        by = {(r["denominator"], r["prediction"]): r for r in rows}
        self.assertTrue(by[("m2", "unconstrained")]["feasible"])
        self.assertFalse(by[("m2", "bijection")]["feasible"])
        self.assertEqual(
            by[("m2", "bijection")]["reason"], "observed_error_sum_below_allowed_min"
        )
        self.assertTrue(by[("n2", "bijection")]["feasible"])
        self.assert_witness_valid(by[("m2", "unconstrained")])
        self.assert_witness_valid(by[("n2", "bijection")])
        self.assertAlmostEqual(
            by[("m2", "bijection")]["accuracy_interval_pct"][1], 99.5042, places=4
        )

    def test_local_n2_impossible(self):
        rows = cc.analyze("local", 13, 9, 600, 1436, 0, True)
        for r in rows:
            if r["denominator"] == "n2":
                self.assertFalse(r["feasible"])
                self.assertEqual(r["reason"], "observed_error_sum_above_allowed_max")
            else:
                self.assertTrue(r["feasible"])
                self.assert_witness_valid(r)

    def test_all_payload_rows(self):
        payload = cc.build_payload()
        self.assertEqual(len(payload["rows"]), 24)
        self.assertEqual(len(payload["threshold_tiers"]), 6)
        feasible = [r for r in payload["rows"] if r["feasible"]]
        self.assertEqual(len(feasible), 19)
        for r in payload["rows"]:
            if r["feasible"]:
                self.assert_witness_valid(r)
            else:
                self.assertIsNone(r["witness_error_count_freq"])
                self.assertTrue(r["reason"])
        local21 = [
            r
            for r in payload["rows"]
            if r["source"] == "local" and r["grid"] == 21 and r["denominator"] == "m2"
        ]
        for r in local21:
            self.assertGreaterEqual(
                min(int(k) for k in r["witness_error_count_freq"]), 4
            )

    def test_all_four_metrics(self):
        items = cc.build_payload()["joint_table1"]
        self.assertEqual(len(items), 15)
        for r in items:
            n, N, D = r["grid"], r["N"], r["denominator"]
            sample = r["witness"]
            expected = r["mode"] in ("grid", "all_cells") or (
                n == 21 and r["mode"] in ("atoms", "grid_bijection")
            )
            self.assertEqual(bool(sample), expected)
            if not sample:
                continue
            hist = {int(k): count for k, count in sample.items()}
            self.assertEqual(sum(hist.values()), N)
            if "bijection" in r["mode"]:
                self.assertNotIn(1, hist)
            _, _, m, _, acc, perfect, _ = next(
                x for x in cc.ROWS if x[:2] == ("paper", n)
            )
            self.assertLessEqual(max(hist), D if r["mode"] == "all_cells" else m * m)

            def percent(k, total):
                return (20000 * k + total) // (2 * total)

            total_errors = sum(k * v for k, v in hist.items())
            self.assertEqual(percent(N * D - total_errors, N * D), acc)
            for target, reported in zip((98, 99, 100), (*cc.TIERS[n], perfect)):
                ok = sum(v for k, v in hist.items() if 100 * (D - k) >= D * target)
                self.assertEqual(percent(ok, N), reported)

    def test_old_model_ceiling(self):
        rows = cc.compare_archive()
        self.assertTrue(all(r["upper_minus_paper_pp"] < 0 for r in rows))
        self.assertAlmostEqual(rows[0]["grid_upper"], 79.23375)
        self.assertAlmostEqual(rows[0]["total_ratio"], 79.73 / 15.32)

    def test_write_outputs_lf(self):
        payload = cc.build_payload()
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "results" / "metrics.json"
            cc.write_outputs(out, payload)
            self.assertEqual(json.loads(out.read_text(encoding="utf-8")), payload)
            csv_path = out.with_name("comparison.csv")
            data = csv_path.read_bytes()
            self.assertNotIn(b"\r\n", data)
            with csv_path.open(encoding="utf-8", newline="") as fh:
                rows = list(csv.DictReader(fh))
            self.assertEqual(len(rows), 12)
            self.assertEqual(rows[0]["grid"], "10")
            self.assertEqual(rows[0]["paper_feasible"], "True")
            self.assertEqual(rows[0]["local_feasible"], "True")
            self.assertEqual(rows[0]["delta_acc_paper_minus_local_pp"], "42.01")
            self.assertEqual(rows[0]["delta_defect_free_paper_minus_local_pp"], "87.85")
            bijection_m2 = [
                r
                for r in rows
                if r["grid"] == "10"
                and r["denominator"] == "m2"
                and r["prediction"] == "bijection"
            ][0]
            self.assertEqual(bijection_m2["paper_feasible"], "False")


if __name__ == "__main__":
    unittest.main()
