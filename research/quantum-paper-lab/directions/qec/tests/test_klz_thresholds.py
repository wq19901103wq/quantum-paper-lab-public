from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import klz_thresholds as klz


class KLZThresholds(unittest.TestCase):
    def test_macros_and_thresholds(self):
        counts, thresholds, _ = klz.compute_counts()
        for k, v in klz.PAPER_MACROS.items():
            self.assertEqual(counts[k], v)
        self.assertAlmostEqual(thresholds["two_qubit_operational"], 3.0, delta=0.05)
        self.assertAlmostEqual(thresholds["two_qubit_with_memory"], 1.3, delta=0.05)
        self.assertAlmostEqual(thresholds["pi8_operational"], 2.2, delta=0.05)
        self.assertAlmostEqual(thresholds["pi8_with_memory"], 0.9, delta=0.05)

    def test_overhead_and_conjugation(self):
        self.assertEqual(klz.min_levels(1e6, 1e-6, 1e-3), 3)
        self.assertEqual(klz.min_levels(1e6, 1e-3, 1e-3), 2)
        conj = klz.check_conjugation()
        self.assertEqual(len(conj), 9)
        self.assertEqual(sum(c["exact"] for c in conj), 7)
        self.assertEqual([c["identity"] for c in conj if not c["up_to_phase"]], ["NSi = -i SiN"])
        mismatches = [c["identity"] for c in conj if not c["exact"]]
        self.assertEqual(set(mismatches), {"NSi = -i SiN", "(S⊗I)N2 = -N2(S⊗I)"})

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = klz.run(Path(tmp)/"metrics.json")
            self.assertFalse(res["paper_reproduced"])
            self.assertTrue(res["macro_exact_match"])
            self.assertTrue(res["threshold_match"])


if __name__ == "__main__":
    unittest.main()
