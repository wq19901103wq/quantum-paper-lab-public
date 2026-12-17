from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import mek_wiring as m


class Wiring(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = m.build()

    def test_finite_single_endpoint_space(self):
        self.assertEqual(self.r["candidate_count"], 52)
        self.assertEqual(self.r["candidate_metrics_file"], "comparison.csv")

    def test_printed_counterexample_retained(self):
        self.assertAlmostEqual(self.r["printed_counterexample"]["U_vs_b2"], 2**0.5)
        self.assertAlmostEqual(
            self.r["printed_counterexample"]["Kplus_vs_b2"], 1 / 2**0.5
        )

    def test_known_repair_and_equivalent_solutions(self):
        self.assertIsNotNone(self.r["known_CZ_repair"])
        checks = self.r["known_CZ_repair"]["checks"]
        self.assertTrue(all(x <= m.m.TOL for x in checks.values()))
        for criterion in ("U", "K+", "K-", "code_U", "code_K+", "code_K-"):
            self.assertIn(
                self.r["known_CZ_repair"]["id"],
                self.r["groups_common_equal_to_b2_and_b4"][criterion],
            )

    def test_no_silent_zip_truncation(self):
        with self.assertRaises(ValueError):
            m.restrict(m.m.identity(32), m.m.code_basis())
        for group in self.r["groups_common_equal_to_b2_and_b4"].values():
            self.assertEqual(group, ["c4g1e1:3->2"])

    def test_groups_are_actual_candidates(self):
        for group in self.r["groups_common_equal_to_b2_and_b4"].values():
            self.assertTrue(
                all(x.startswith("c") and "e" in x and "->" in x for x in group)
            )


if __name__ == "__main__":
    unittest.main()
