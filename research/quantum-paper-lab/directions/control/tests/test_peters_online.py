import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import peters_online as p


class OnlineTests(unittest.TestCase):
    def test_simultaneous_completion_precedes_four_episode_log(self):
        events = [(i, 10 if i < 5 else 12, float(i)) for i in range(8)]
        self.assertEqual(p.reconstruct(events, 96), [(80, 4, 2.), (96, 8, 3.5)])
        with self.assertRaisesRegex(ValueError, "unfinished"):
            p.reconstruct(events, 944)

    def test_preserve_crossing_definition(self):
        data, _ = p.bin_log(p.LOG)
        self.assertIn(("pre", 350), data)
        self.assertIn(("train", 350), data)
        self.assertEqual(p.crossing(data)["first"], 2650)
        self.assertFalse(p.crossing(data)["within_half_bin"])
        self.assertEqual(p.crossing(data, 10)["first"], 2250)

    def test_no_partial_budget(self):
        with tempfile.TemporaryDirectory() as td:
            f = Path(td)
            cfg = json.loads((p.ROOT / "budget.json").read_text())
            cfg["_n_updates"] -= 256
            (f / "budget.json").write_text(json.dumps(cfg))
            with self.assertRaisesRegex(ValueError, "unexpected run"):
                p.compare(f, f / "metrics.json")

    def test_archive(self):
        with tempfile.TemporaryDirectory() as td:
            output = Path(td) / "metrics.json"
            result = p.compare(p.ROOT, output)
            self.assertEqual(result["logged"], result["episodes"] // 4)
            self.assertLess(result["max_logging_difference"], 1e-9)
            self.assertEqual(result["original_points"], 106)
            self.assertEqual(output.read_bytes(), (p.ROOT / output.name).read_bytes())
            self.assertEqual(output.with_name("comparison.csv").read_bytes(),
                             (p.ROOT / "comparison.csv").read_bytes())
