import importlib.util
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/w_high_r.py"
spec = importlib.util.spec_from_file_location("w_high_r_tested", SCRIPT)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class HighRTest(unittest.TestCase):
    def test_global_bound(self):
        self.assertAlmostEqual(module.hadamard_mixed_bound(0.2), 0.6)
        self.assertAlmostEqual(module.hadamard_mixed_bound(0.7), 0.225)
        self.assertAlmostEqual(module.hadamard_mixed_bound(0.8), 0.15)
        self.assertAlmostEqual(module.hadamard_mixed_bound(0.9), 0.075)
        with self.assertRaises(ValueError):
            module.hadamard_mixed_bound(1.1)

    def test_square_root_must_precede_averaging(self):
        # Product |1000> and |+>^4 in equal proportions. Only the latter
        # contributes off-diagonal terms; e2 of its conditional vector is 3/8.
        rows = [
            dict(weight=0.5, local=[[0, 1]] + [[1, 0]] * 3),
            dict(weight=0.5, local=[[1, 1]] * 4),
        ]
        v = module.observe(rows, module.wo.output_matrix(11, 0))
        alpha = 0.5 * (4 / 16) / v["q"]
        self.assertGreater(alpha * 3 / 8, v["p"] * v["r"] / v["q"] ** 2)
        self.assertGreaterEqual(v["delta"], module.hadamard_mixed_bound(v["R"]))

    def test_fresh_run_and_mixtures(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "metrics.json"
            result = module.run(out)
            self.assertEqual(len(result["records"]), 9)
            self.assertTrue(out.with_name("comparison.csv").exists())
            self.assertEqual(
                [r["R"] for r in result["records"] if r["within"]], [0.1, 0.2]
            )
            for row in result["records"]:
                fit = row["exact"]
                self.assertGreater(fit["support_margin"], 0.0)
                self.assertLess(fit["residual"], 1e-12)
                self.assertAlmostEqual(row["minimum"], row["upper"], places=12)
                self.assertGreater(row["minimum"], row["simple_bound"])
                # Independently expand all 16 basis states before conditioning.
                probs = [0.0] * 5
                for c in fit["components"]:
                    for n in range(16):
                        mass = c["weight"]
                        for k, (a, b) in enumerate(c["local"]):
                            mass *= (b if n & (1 << k) else a) ** 2 / (a * a + b * b)
                        probs[n.bit_count()] += mass
                self.assertAlmostEqual(sum(probs), 1.0, places=13)
                self.assertAlmostEqual(probs[1], module.Q, places=13)
                self.assertAlmostEqual(
                    8 * probs[0] * sum(probs[2:]) / (3 * probs[1] ** 2),
                    row["R"],
                    places=12,
                )
            self.assertAlmostEqual(
                result["records"][1]["minimum"], 0.60123192787204, places=12
            )


if __name__ == "__main__":
    unittest.main()
