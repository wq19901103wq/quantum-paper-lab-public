import unittest

from scripts.duan_pulses import CASES, assess, probabilities, run


class PulseCountTests(unittest.TestCase):
    def test_combination_and_dynamic_program_agree(self):
        for n, m in ((5, 3), (5, 10), (10, 50)):
            result = probabilities(n, m, 0.7)
            self.assertAlmostEqual(result["occupancy"], result["dp"], places=15)

    def test_joint_range_and_neighbor_diagnostics_exist(self):
        data, rows = run()
        self.assertEqual(len(data["cases"]), 4)
        self.assertEqual(
            [c["joint_m_values"] for c in data["cases"]], [[50, 51], [50, 51], [], []]
        )
        self.assertEqual(
            len(rows),
            sum(
                c["enumerated_through"] - c["feasible_m_min"] + 1 for c in data["cases"]
            ),
        )
        self.assertTrue(data["including_endpoints_at_paper_m"][1]["joint_ok"])
        for case in data["cases"]:
            ms = case["joint_m_values"]
            for m in ms:
                diagnostic_ms = {r["m"] for r in case["diagnostics"]}
                self.assertIn(m, diagnostic_ms)
                self.assertTrue(
                    assess(
                        next(c for c in CASES if c["n"] == case["n"]), case["model"], m
                    )["joint_ok"]
                )

    def test_paper_m_is_reported_and_probabilities_are_bounded(self):
        for n, m, eta in ((5, 3, 0.2), (5, 10, 0.2), (10, 50, 0.7)):
            got = probabilities(n, m, eta)
            self.assertGreaterEqual(got["occupancy"], 0)
            self.assertLessEqual(got["occupancy"], eta**n)
            self.assertGreaterEqual(got["printed"], 0)


if __name__ == "__main__":
    unittest.main()
