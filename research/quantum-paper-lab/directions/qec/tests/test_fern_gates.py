import importlib.util
from pathlib import Path
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "fern_gates.py"
SPEC = importlib.util.spec_from_file_location("fern_gates", SCRIPT)
fern_gates = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(fern_gates)


class FernGatesTests(unittest.TestCase):
    def test_repetition_code_corrects_zero_and_one_flip(self):
        zero = fern_gates.pure_density([1, 0])
        for p in (0.0, 0.07):
            output = fern_gates.logical_bit_flip_channel(zero, p)
            expected_failure = 3 * p * p * (1 - p) + p ** 3
            self.assertAlmostEqual(output[0][0].real, 1 - expected_failure, places=14)
            self.assertAlmostEqual(output[1][1].real, expected_failure, places=14)
            self.assertAlmostEqual(float(fern_gates.trace(output).real), 1.0, places=14)

    def test_ideal_channel_on_coherences_and_mixed_state(self):
        for p in fern_gates.P_VALUES:
            q = 3*p*p - 2*p**3
            for v in fern_gates.six_states().values():
                rho = fern_gates.pure_density(v)
                ideal = fern_gates.logical_bit_flip_channel(rho, p)
                for r in range(2):
                    for c in range(2):
                        self.assertAlmostEqual(ideal[r][c], (1-q)*rho[r][c]+q*rho[1-r][1-c])
        mixed = fern_gates.mix_identity(fern_gates.encode(rho), 1)
        self.assertEqual(fern_gates.decode_recover(mixed), [[.5, 0], [0, .5]])

    def test_all_protocol_grid_identities_and_trace(self):
        result = fern_gates.evaluate()
        self.assertEqual(result["grid"]["combinations"], 162)
        self.assertTrue(result["identity"]["all_passed"])
        self.assertLessEqual(result["identity"]["maximum_exact_error"], 1e-12)
        self.assertLessEqual(result["identity"]["maximum_first_order_residual_error"], 1e-12)
        self.assertLessEqual(result["identity"]["maximum_trace_error"], 1e-12)
        self.assertEqual(result["paper_comparison"]["eq10_first_row_conflicts"], 144)
        self.assertAlmostEqual(result["paper_comparison"]["max_delta_from_first_order"], .02)
        self.assertAlmostEqual(min(r["eq10_trace"] for r in result["records"]), .8)
        self.assertGreater(max(row["predicted_second_order_max_abs_error"]
                               for row in result["records"]), 0.0)

    def test_outputs_are_reproducible_and_csv_has_lf(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            target = Path(temp_dir) / "metrics.json"
            first = fern_gates.write_outputs(target)
            csv_path = target.with_name("comparison.csv")
            csv_bytes = csv_path.read_bytes()
            second = fern_gates.write_outputs(target)
            self.assertEqual(first, second)
            self.assertIn(b"\n", csv_bytes)
            self.assertNotIn(b"\r", csv_bytes)
            self.assertEqual(csv_bytes.count(b"\n"), 163)


if __name__ == "__main__":
    unittest.main()
