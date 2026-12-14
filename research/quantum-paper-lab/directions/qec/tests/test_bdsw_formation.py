"""Deterministic standard-library tests; run from the qec direction."""
from decimal import Decimal
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import bdsw_formation as formation


class FormationTests(unittest.TestCase):
    def test_known_limits_and_threshold(self):
        for weights, expected in [
            ([1, 0, 0, 0], 1), ([0.25]*4, 0),
            ([0.5, 0.5, 0, 0], 0), ([0, 0, 1, 0], 1)]:
            self.assertAlmostEqual(float(formation.bell_formation(weights)["entropy"]),
                                   expected, places=14)

    def test_invalid_spectrum(self):
        for weights in ([1, 0], [-0.1, 0.1, 0.5, 0.5], [0.2]*4):
            with self.assertRaises(ValueError):
                formation.bell_formation(weights)

    def test_high_precision(self):
        w = ["0.625", "0.125", "0.125", "0.125"]
        lo, hi = formation.bell_formation(w), formation.bell_formation(w, 80)
        self.assertEqual(Decimal(lo["concurrence"]), Decimal("0.25"))
        self.assertLess(abs(Decimal(lo["entropy"])-Decimal(hi["entropy"])),
                        Decimal("1e-58"))
        self.assertAlmostEqual(float(hi["entropy"]), 0.1176188737709178, places=14)

    def test_spin_flip_and_bell_spectrum(self):
        rho = formation.target_density()
        # (sigma_y tensor sigma_y)|00,01,10,11> = -|11>,|10>,|01>,-|00>.
        sign = [-1, 1, 1, -1]
        flipped = [[sign[i]*sign[j]*rho[3-i][3-j] for j in range(4)]
                   for i in range(4)]
        self.assertEqual(flipped, rho)
        for vector, value in [([0, 1, -1, 0], 0.625),
                              ([0, 1, 1, 0], 0.125),
                              ([1, 0, 0, 1], 0.125),
                              ([1, 0, 0, -1], 0.125)]:
            self.assertEqual([sum(rho[i][j]*vector[j] for j in range(4))
                              for i in range(4)], [value*x for x in vector])

    def test_independent_decomposition(self):
        result = formation.inspect_ensemble(formation.four_states())
        self.assertTrue(result["feasible"])
        self.assertLess(result["mixing_max_diff"], 1e-14)
        for c in result["per_state_concurrence"]:
            self.assertAlmostEqual(c, 0.25, places=14)
        for e in result["per_state_entropy"]:
            self.assertAlmostEqual(e, 0.1176188737709178, places=14)
        altered = formation.four_states()
        altered[0][0] += 0.01
        self.assertFalse(formation.inspect_ensemble(altered)["feasible"])

    def test_archive_and_negative_claim(self):
        result = formation.evaluate()
        self.assertFalse(result["paper_reproduced"])
        self.assertEqual(result["archive"]["selected_start"], 8)
        self.assertEqual(len(result["archive_audit"]), 16)
        for run in result["archive_audit"]:
            self.assertTrue(run["feasible"])
            self.assertAlmostEqual(run["average_entropy"], 0.1176188737709178, places=9)
        self.assertTrue(result["conclusions"]["exact_bound_attained"])
        self.assertFalse(result["conclusions"]["all_states_in_printed_interval_possible"])
        self.assertGreater(result["conclusions"]["minimum_minus_printed_interval_upper"], 0)
        self.assertEqual(result["conclusions"]["round_to_three_decimals"], "0.118")
        self.assertFalse(result["archived_best"]["all_states_match_print"])

    def test_cli_deterministic_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp)/"metrics.json"
            command = [sys.executable, "scripts/bdsw_formation.py", "--output", str(output)]
            subprocess.run(command, check=True)
            first = (output.read_bytes(), output.with_name("comparison.csv").read_bytes())
            subprocess.run(command, check=True)
            self.assertEqual(first, (output.read_bytes(),
                                     output.with_name("comparison.csv").read_bytes()))
            self.assertEqual(len(json.loads(first[0])["comparison"]), 7)
            self.assertEqual(len(first[1].splitlines()), 8)


if __name__ == "__main__":
    unittest.main()
