"""Replay and independently reconstruct the R=0.5 feasible mixture."""
import json
from pathlib import Path
import tempfile
import unittest
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import w_mixtures as search
import w_cohorts as base


class ExpandedMixtureTests(unittest.TestCase):
    def test_full_amplitude_reconstruction_and_constraints(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "metrics.json"
            result = search.run(path)
            saved = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(saved["result"], result["result"])
            self.assertTrue(path.with_name("comparison.csv").exists())

        witness = result["witness"]
        components = witness["components"]
        self.assertEqual(len(components), 2)
        self.assertAlmostEqual(sum(c["weight"] for c in components), 1.0, places=12)
        self.assertTrue(all(p > 0 for p in witness["component_vacuum_probabilities"]))
        states = [base.orth.wm.product(c["local"]) for c in components]
        mixture = [(c["weight"], state) for c, state in zip(components, states)]
        m = result["model"]["network"]
        direct = base.orth.direct(mixture, m)
        observed = witness["observed"]
        for key in ("p", "q", "r", "R", "delta"):
            self.assertAlmostEqual(direct[key], observed[key], delta=1e-12)
        for got, want in zip(direct["F"], observed["F"]):
            self.assertAlmostEqual(got, want, delta=1e-12)
        self.assertAlmostEqual(direct["q"], 0.1, delta=1e-10)
        self.assertAlmostEqual(direct["R"], 0.5, delta=1e-10)
        self.assertLessEqual(witness["max_error"], 1e-10)
        self.assertEqual(result["result"]["gain"], 0.0)
        self.assertEqual(result["result"]["status"], "unknown")

    def test_rerun_command_interface(self):
        import subprocess
        import sys

        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "metrics.json"
            completed = subprocess.run(
                [sys.executable, "-B", str(ROOT / "scripts" / "w_mixtures.py"),
                 "--output", str(output)],
                cwd=ROOT, check=True, capture_output=True, text=True,
            )
            self.assertIn('"R": 0.5', completed.stdout)
            self.assertTrue(output.is_file())
            self.assertTrue(output.with_name("comparison.csv").is_file())


if __name__ == "__main__":
    unittest.main()
