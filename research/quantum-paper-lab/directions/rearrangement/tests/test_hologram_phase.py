import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import hologram_phase as h


class PhaseTests(unittest.TestCase):
    def test_synthetic(self):
        d = {
            "per_sample_metrics": {
                k: [{h.FIELD: v} for v in values]
                for k, values in zip(h.KEYS, ([0.1, 0.3], [0.2, 0.4], [0.1, 0.3]))
            }
        }
        r = h.analyze(d, 100)
        self.assertAlmostEqual(r["summary"]["physical"]["mean_rad"], 0.2)
        self.assertEqual(r["summary"]["physical"]["above_reference"], 1)
        p = r["paired"]["physical_minus_unprojected"]
        self.assertEqual(p["win_tie_loss"], [2, 0, 0])
        for v in p["ci95_rad"]:
            self.assertAlmostEqual(v, -0.1)
        self.assertEqual(
            r["paired"]["physical_minus_teacher"]["win_tie_loss"], [0, 2, 0]
        )
        self.assertEqual(h.quantile([0, 10], 0.25), 2.5)

    def test_archive(self):
        d = json.loads(h.SOURCE.read_text())
        r = h.analyze(d)
        self.assertEqual(r["n"], 26)
        for k, s in zip(
            h.KEYS,
            ("test_metrics", "unprojected_diagnostics", "teacher_cropped_metrics"),
        ):
            self.assertAlmostEqual(r["summary"][k]["mean_rad"], d[s][h.FIELD])
        self.assertEqual(r, h.analyze(d))


if __name__ == "__main__":
    unittest.main()
