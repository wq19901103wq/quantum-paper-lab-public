from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import volya_zelevinsky_superradiance as vz


class VolyaZelevinskySuperradiance(unittest.TestCase):
    def test_two_spin_exceptional_point(self):
        ep, em = vz.two_spin_energies(1.0, 1.0)
        self.assertAlmostEqual(-2 * ep.imag, 0.5, places=12)
        self.assertAlmostEqual(-2 * em.imag, 0.5, places=12)
        ep2, em2 = vz.two_spin_energies(1.0, 4.0)
        self.assertAlmostEqual(ep2.real, em2.real, places=12)

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = vz.run(Path(tmp) / "metrics.json")
            self.assertFalse(res["paper_reproduced"])
            self.assertLess(res["manybody_sum_rule_max_err"], 1e-9)


if __name__ == "__main__":
    unittest.main()
