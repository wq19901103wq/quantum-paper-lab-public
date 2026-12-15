"""Offline arithmetic and local trace checks; standard library only."""
import importlib.util
import json
from fractions import Fraction as F
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "yan_incremental.py"
SPEC = importlib.util.spec_from_file_location("yan_incremental", SCRIPT)
yan = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(yan)


class IncrementalTest(unittest.TestCase):
    def test_resource_sums_and_rounding(self):
        rows = {x["name"]: x for x in yan.compute()["comparisons"]}
        for key in ("LUT", "FF", "DSP", "BRAM"):
            self.assertEqual(rows["table14_sum_" + key]["difference"], 0)
        self.assertEqual(rows["body_minus_table16"]["difference"], -4)
        self.assertFalse(rows["time_readout"]["within_tolerance"])
        self.assertFalse(rows["time_incremental_total"]["within_tolerance"])
        self.assertTrue(rows["time_body_4_3"]["within_tolerance"])
        self.assertTrue(rows["table15_BRAM_utilization_bound"]["within_tolerance"])

    def test_exact_frequency_incompatibility(self):
        lower, upper = yan.frequency_interval(46, "0.14")
        self.assertEqual((lower, upper), (F(9200, 29), F(9200, 27)))
        for rows in (yan.TIMES[:-1], yan.TIMES):
            result = yan.frequency_analysis(rows)
            self.assertFalse(result["nonempty"])
            self.assertGreater(F(result["intersection_lower_exact"]),
                               F(result["intersection_upper_exact"]))
        self.assertTrue(yan.frequency_analysis([("one", 28, "0.08")])["nonempty"])

    def test_serial_frames(self):
        trace = yan.simulate_frames(8)
        self.assertEqual(trace["total_cc"], 2136)
        for i, frame in enumerate(trace["frames"]):
            self.assertEqual((frame["start_cc"], frame["end_cc"]), (267*i, 267*(i+1)))
            self.assertEqual([s["latency_cc"] for s in frame["stages"]], [193, 28, 46])
            self.assertEqual(frame["stages"][0]["end_cc"], 267*i+193)
            self.assertEqual(frame["stages"][1]["end_cc"], 267*i+221)
        with self.assertRaises(ValueError):
            yan.simulate_frames(0)

    def test_cli_artifacts(self):
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp) / "nested" / "metrics.json"
            result = subprocess.run([sys.executable, "-B", str(SCRIPT), "--output", str(out)],
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            data = json.loads(out.read_text())
            self.assertEqual(len(data["comparisons"]), 16)
            csv_data = out.with_name("comparison.csv").read_bytes()
            self.assertNotIn(b"\r", csv_data)
            self.assertEqual(len(csv_data.splitlines()), 17)


if __name__ == "__main__":
    unittest.main()
