import csv
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import colmenarez_mirror as mirror


class ResetTests(unittest.TestCase):
    def test_full_comparison(self):
        data = json.loads((mirror.HERE/"sampled.json").read_text())
        metrics, rows = mirror.analyze(data)
        self.assertEqual(metrics["shots"], 235000000)
        self.assertEqual(len(rows), 75)
        self.assertEqual(sum("figure" in r for r in rows), 64)
        self.assertEqual((metrics["original_pass"], metrics["extra_z_pass"]), (64, 1))
        self.assertEqual(metrics["joint"]["intervals"], [])
        self.assertEqual(metrics["joint"]["upper_points"], ["X:d3:i6"])
        self.assertEqual(metrics["joint"]["lower_points"], ["Z:d3:i13"])
        for row in rows:
            self.assertEqual(row["bridges"], (row["d"]**2-1)//2)
            self.assertEqual(row["original"], row["original_errors"]/row["shots"])
            if "figure" in row:
                self.assertEqual(row["outside"], abs(row["delta"])>row["limit"])
        for key, value in [("index", 1), ("shots", 1), ("seed", 1), ("x_unchanged",False)]:
            row = data["points"][0]
            before, row[key] = row[key], value
            with self.assertRaises(ValueError):
                mirror.analyze(data)
            row[key] = before

    def test_supplement(self):
        with (mirror.HERE/"s4.csv").open(newline="") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 487)
        self.assertEqual(len({mirror.plus.keyof(r) for r in rows}), 362)
        self.assertEqual(len({mirror.plus.keyof(r) for r in rows if r["outside"]=="1"}), 2)
        for row in rows:
            self.assertLess(abs(float(row["journal"])/float(row["preprint"])-1), .002)
            self.assertEqual(row["previous"], row["outside"])

    def test_gate_and_targets(self):
        import stim
        circuit = stim.Circuit("RX 0 9\nZ_ERROR(0.02) 0\nZ_ERROR(0.01) 9\n"
                               "CX 9 0\nMX 9\nOBSERVABLE_INCLUDE(0) rec[-1]")
        same, changed, ids = mirror.variants(circuit, 3)
        self.assertEqual(ids, [9])
        self.assertEqual(same[3].name, "X_ERROR")
        self.assertEqual(changed[2].targets_copy(), [stim.GateTarget(9)]*2)
        # Z on the target propagates back to control 9 as well.
        self.assertTrue(changed.detector_error_model().approx_equals(
            stim.DetectorErrorModel("error(0.039008) L0"), atol=1e-12))
        for prefix in ("R 9\nZ_ERROR(0.01) 9", "RX 9", "RX 9\nZ_ERROR(0.01) 9 9",
                       "RX 9\nZ_ERROR(0.01) 0 9", "RX 9\nCX 9 0\nZ_ERROR(0.01) 9"):
            with self.assertRaises(ValueError):
                mirror.variants(stim.Circuit(prefix+"\nCX 9 0"), 3)
