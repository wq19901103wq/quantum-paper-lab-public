import math
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import duan_clicks as dc  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "duan_clicks.py"


class ClicksTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = dc.build()
        cls.rows = cls.m["rows"]

    def test_all_checks_and_identities(self):
        self.assertTrue(self.m["all_checks_passed"], self.m["checks"])
        self.assertEqual([r["n"] for r in self.rows], list(range(2, 11)))
        for r in self.rows:
            n = r["n"]
            self.assertLessEqual(abs(r["ghz_fixed_prob"] - 2.0 ** (1 - n) / (n + 1)), dc.TOL)
            self.assertLessEqual(abs(r["baseline_fixed_prob"] - 1.0 / (n + 1)), dc.TOL)
            self.assertEqual(r["ghz_success_count"], 2 ** (n // 2) if n % 2 == 0 else 1)
            self.assertLessEqual(abs(1.0 - r["ghz_fixed_fidelity"]), dc.TOL)
            self.assertLessEqual(abs(1.0 - r["ghz_max_fidelity"]), dc.TOL)
            self.assertLessEqual(abs(0.5 - r["baseline_fixed_fidelity"]), dc.TOL)
            self.assertEqual(r["baseline_success_count"], 0)
            self.assertLessEqual(r["printed_prob_diff"], dc.TOL)
            self.assertLessEqual(
                abs(r["ghz_aggregate_prob"] - r["ghz_success_count"] * r["ghz_fixed_prob"]),
                dc.TOL,
            )

    def test_rotation_conjugation(self):
        for n in range(2, 11):
            fac = dc.ghz_factors(n)
            settings = dc.ghz_settings(n)
            for mu in (0, 1):
                phys = dc.channel(*settings[0], mu, False)
                printed = dc.channel(*settings[0], mu, True)
                self.assertLessEqual(abs(phys[0].conjugate() - printed[0]), dc.TOL)
                self.assertLessEqual(abs(phys[1].conjugate() - printed[1]), dc.TOL)
            h = dc.channel(*settings[0], 0, False)
            self.assertLessEqual(abs(h[0] - fac[0][0]), dc.TOL)
            self.assertLessEqual(abs(h[1] - fac[0][1]), dc.TOL)

    def test_baseline_uniform_over_excitation(self):
        target = [0j, 0j, 0j, 0j]
        target[0] = target[3] = 1 / math.sqrt(2)
        settings = [(0.0, 0.0)] * 3
        summary, probs, fids = dc.evaluate(3, settings, target)
        for bits, p in probs.items():
            k = bits.count(0)
            self.assertLessEqual(abs(p - 1.0 / (4 * math.comb(3, k))), dc.TOL)
        self.assertLessEqual(abs(summary["fixed_fidelity"] - 0.5), dc.TOL)

    def test_full_space(self):
        full = dc.full_space_check()
        self.assertEqual(full["records"], 56)
        self.assertLessEqual(full["max_prob_error"], dc.TOL)
        self.assertLessEqual(full["max_amplitude_error"], dc.TOL)
        self.assertLessEqual(full["max_symmetry_spread"], dc.TOL)

    def test_cli_deterministic_utf8_lf(self):
        with tempfile.TemporaryDirectory() as td:
            a = Path(td) / "a" / "metrics.json"
            b = Path(td) / "b" / "metrics.json"
            for out in (a, b):
                subprocess.run(
                    [sys.executable, "-B", str(SCRIPT), "--output", str(out)],
                    check=True,
                    cwd=ROOT,
                )
            for name in ("metrics.json", "comparison.csv"):
                xa = (a.parent / name).read_bytes()
                xb = (b.parent / name).read_bytes()
                self.assertEqual(xa, xb)
                self.assertNotIn(b"\r", xa)
                self.assertNotIn(b"elapsed", xa)
            self.assertTrue((a.parent / "comparison.csv").is_file())


if __name__ == "__main__":
    unittest.main()
