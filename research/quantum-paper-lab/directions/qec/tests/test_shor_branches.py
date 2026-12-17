import importlib.util
import math
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).parents[1] / "scripts" / "shor_branches.py"
spec = importlib.util.spec_from_file_location("shor_branches", SCRIPT)
sb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sb)


class ShorBranchesTests(unittest.TestCase):
    def test_all_sixteen_amplitude_maps_match_physical_cnot_rule(self):
        rows = sb.audit_all_inputs()
        self.assertEqual(len(rows), 16)
        self.assertTrue(all(r["matches_label_rule"] for r in rows))
        self.assertTrue(all(abs(r["amplitude_total_probability"] - 1) < sb.TOL for r in rows))
        self.assertTrue(all(abs(r["same_probability"] - (r["output_branch"] == 0)) < sb.TOL
                            for r in rows))

    def test_measurement_branches_normalize_and_conditionals_have_unit_trace(self):
        result = sb.run(0.8)
        self.assertEqual(len(result["prefixes"]), 15)
        for step in range(1, 4):
            level = [p for p in result["prefixes"] if p["step"] == step]
            self.assertAlmostEqual(math.fsum(p["probability"] for p in level), 1.0, places=12)
            self.assertTrue(all(abs(p["trace"] - 1) < sb.TOL for p in level))

    def test_printed_table_and_equations(self):
        # Table I order is Psi-, Phi-, Phi+, Psi+ on each axis.
        order = ("Psi-", "Phi-", "Phi+", "Psi+")
        for ti, target in enumerate(order):
            for si, source in enumerate(order):
                _, pair = sb.amplitude_cnot_mapping(source,target)
                src = ((3,2,1,0) if ti<2 else (0,1,2,3))[si]
                dst = ((1,0,0,1),(0,1,1,0),(3,2,2,3),(2,3,3,2))[ti][si]
                self.assertAlmostEqual(pair[order[src],order[dst]], 1., places=12)
        first = sb.run(.8)["prefixes"][1]
        self.assertAlmostEqual(first["printed_6_trace"], 1+11/173, places=12)
        for branch in (0,1):
            state = [.3,.1,.2,.4]
            p,post = sb.update(state,.8,branch)
            prob,fixed,printed = sb.equations(state,.8,branch)
            self.assertAlmostEqual(p,prob,places=12)
            for i in range(4):
                self.assertAlmostEqual(p*post[i],fixed[i],places=12)
            if not branch:
                self.assertNotEqual(printed[1],fixed[1])
                self.assertNotEqual(printed[3],fixed[3])

    def test_protocol_entropy_threshold_and_output_pair(self):
        result = sb.run(0.8)
        self.assertEqual(result["purification_condition"], "S(4,W) < 1")
        self.assertAlmostEqual(result["S4_bits"],1.028162281410,places=11)
        self.assertLess(abs(result["difference"]),5e-5)
        self.assertAlmostEqual(sb.run_entropy_only(result["threshold_f_S_equals_1"]),1,places=12)
        self.assertLess(result["S4_bits"], 2)
        self.assertGreater(result["threshold_f_S_equals_1"], 0.5)
        self.assertLess(result["threshold_f_S_equals_1"], 1.0)
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "metrics.json"
            sb.write_outputs(out, result)
            self.assertTrue(out.exists())
            self.assertTrue(out.with_name("comparison.csv").exists())


if __name__ == "__main__":
    unittest.main()
