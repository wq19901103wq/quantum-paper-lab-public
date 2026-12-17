import sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import yan_coverage as y


class CoverageTests(unittest.TestCase):
    def test_counts_and_full_ler(self):
        c = y.read(y.HERE / "counts.json")
        for d, seen, errors in [(3, 47460, 168), (5, 4357, 2130)]:
            a = y.analyze(d, c[str(d)])
            x, z = a["groups"][:2]
            self.assertEqual(x["n"], seen)
            self.assertEqual(
                x["all_three_wrong_mwpm_right"] + z["all_three_wrong_mwpm_right"],
                errors,
            )
            ref = y.read(y.archive(d) / "metrics.json")["comparisons"][0]["local_pct"]
            self.assertAlmostEqual(
                (x["mlp_pct"] * x["n"] + z["mlp_pct"] * z["n"]) / 50000, ref
            )

    def test_counts_must_add_up(self):
        x = y.read(y.HERE / "counts.json")["5"]
        x["selection"]["novel"]["errors"][1] += 1
        with self.assertRaises(ValueError):
            y.analyze(5, x)

    def test_paired_event_constraint(self):
        x = y.read(y.HERE / "counts.json")["5"]
        x["final"]["seen"]["shared"] = 200
        with self.assertRaises(ValueError):
            y.analyze(5, x)
