"""Boundary, inversion and integration checks, standard library only."""
import importlib.util
from pathlib import Path
import sys
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
spec = importlib.util.spec_from_file_location("mek_switches", SCRIPTS / "mek_switches.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class SwitchTests(unittest.TestCase):
    def test_axis_anchors(self):
        self.assertAlmostEqual(m.invert(329.814, "cost"), 1)
        self.assertAlmostEqual(m.invert(329.814-264.527, "cost"), 1000)
        self.assertAlmostEqual(m.invert(98.647, "error"), .01)
        self.assertAlmostEqual(m.invert(98.647+470.026, "error") / 1e-24, 1)

    def test_rounding_carry(self):
        for actual, expected in zip(m.error_bin(1e-8), [0.95e-8, 1.5e-8]):
            self.assertAlmostEqual(actual / expected, 1)
        self.assertTrue(m.overlap([1, 2], [2, 3]))
        self.assertFalse(m.overlap([1, 2], [2.01, 3]))

    def test_intervals_contain_fixed(self):
        for axis in ("cost", "error"):
            a = m.interval(200, axis)
            b = m.interval(200, axis, calibration=True)
            self.assertLessEqual(b[0], a[0])
            self.assertGreaterEqual(b[1], a[1])
        self.assertEqual(m.ratio_interval([2, 4], [2, 4]), [.5, 2])

    def test_raw_figure_and_missing_edges(self):
        rows = m.collect()
        self.assertEqual(len(rows), 56)
        self.assertFalse(any(r["axis"] == "error" and r["sequence"] in ("BAAA", "BBB")
                             for r in rows))
        report = m.analyze(rows)
        self.assertLess(report["archive_csv_max_relative_difference"], 1e-12)
        self.assertEqual(report["summary"]["exact_cost"]["linewidth_ok"], 15)
        self.assertEqual(report["summary"]["exact_error"]["linewidth_ok"], 13)
        for seq in ("AA", "AAA", "AAAA"):
            row = next(r for r in report["table"] if r["sequence"] == seq)
            self.assertFalse(row["error"]["table_calibrated_compatible"])


if __name__ == "__main__":
    unittest.main()
