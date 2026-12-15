import importlib.util
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("yan_cnn", ROOT / "scripts/yan_cnn.py")
cnn = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cnn)


class CNNTests(unittest.TestCase):
    def test_nominal_estimate_kept_separate(self):
        rows = [cnn.audit(d, 2) for d in cnn.PAPER]
        self.assertTrue(all(r["nominal_diagnostic"]["within"] for r in rows))
        self.assertEqual(rows[1]["status"], "excluded_storage")
        self.assertAlmostEqual(rows[1]["nominal_diagnostic"]["estimate"], 47.4390625)
        self.assertGreater(abs(rows[0]["reference_cycles"][1] - 13), 0.5)

    def test_archived_parameter_counts(self):
        archive = json.loads(
            (ROOT / "results/yan-tables-20261211/table9.json").read_text()
        )
        for r in archive:
            if r["model"] == "cnn":
                self.assertEqual(cnn.model(r["d"])["parameters"], r["observed"])
                self.assertEqual(cnn.model(r["d"], 2)["parameters"], r["paper"])

    def test_witnesses_and_storage_exclusions(self):
        for r in cnn.generate()["rows"]:
            ls = r["layers"]
            ns = r["witness"]["retained"]
            self.assertEqual(sum(ns[:-1]), r["retained_prunable"])
            self.assertEqual(ns[-1], ls[-1]["weights"])
            self.assertTrue(all(0 <= n <= layer["weights"] for n, layer in zip(ns, ls)))
            mac = sum(n * layer["uses"] for n, layer in zip(ns, ls))
            self.assertLessEqual(abs(mac - r["paper_macs"]), cnn.PAPER[r["d"]][2])
            for got, want in zip(cnn.clocks(ns, ls), r["paper_cycles"]):
                self.assertLessEqual(abs(got - want), 0.5)
            if r["status"] == "excluded_storage":
                self.assertFalse(any(s["within"] for s in r["storage"].values()))
        self.assertEqual(
            [cnn.audit(d, 4)["status"] for d in cnn.PAPER],
            ["feasible_witness"] + ["excluded_storage"] * 3,
        )

    def test_total_mac_scaling_is_not_exact(self):
        m = cnn.model(3)
        a = [0] * len(m["layers"])
        b = a.copy()
        a[0] = 1
        b[-2] = 1
        self.assertEqual(sum(a), sum(b))
        self.assertNotEqual(
            sum(n * layer["uses"] for n, layer in zip(a, m["layers"])),
            sum(n * layer["uses"] for n, layer in zip(b, m["layers"])),
        )


if __name__ == "__main__":
    unittest.main()
