import importlib.util
import json
import unittest
from pathlib import Path

p = Path(__file__).resolve().parents[1] / "scripts/rlions_gaps.py"
s = importlib.util.spec_from_file_location("gaps", p)
g = importlib.util.module_from_spec(s)
s.loader.exec_module(g)


class TestGaps(unittest.TestCase):
    def test_archive(self):
        r = g.compare(json.loads(g.SOURCE.read_text()))
        self.assertEqual((r["matched"], r["total"]), (14, 30))
        self.assertEqual(r["events"][0], [2363, 1800, 725, 112])
        self.assertEqual(set(r["zero_event_upper95"]), {"10", "100"})
        self.assertAlmostEqual(r["zero_event_upper95"]["10"], 0.000598967, places=8)

    def test_invalid(self):
        for key, value in [
            ("Method", "SAT"),
            ("Time", r"\SI{2}{\second}"),
            ("Opt. Gap 0", 0.47261),
            ("Opt. Gap 0", float("nan")),
        ]:
            d = json.loads(g.SOURCE.read_text())
            d["tables"][0][0][key] = value
            with self.assertRaises(ValueError):
                g.compare(d)


if __name__ == "__main__":
    unittest.main()
