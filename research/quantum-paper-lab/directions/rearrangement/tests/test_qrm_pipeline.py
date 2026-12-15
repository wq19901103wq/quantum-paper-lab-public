import importlib.util
import itertools
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location("qrm_pipeline", Path(__file__).resolve().parents[1] / "scripts/qrm_pipeline.py")
q = importlib.util.module_from_spec(spec)
spec.loader.exec_module(q)


class PipelineTests(unittest.TestCase):
    def test_observations_and_frame_order(self):
        self.assertEqual(len(q.observations()), 53)
        self.assertEqual(q.COLUMNS[6, 0][1:], ("11101", "10110"))
        p = q.simulate("purple", "01101", (1, 1), "pre", "inverse")
        self.assertEqual("".join(p[f"t3/queue/purple/{i}"] for i in range(3)), "011")
        self.assertEqual(p["t3/col0/purple"], "1")
        self.assertEqual(p["t3/col1/purple"], "0")

    def test_gate_truth_table_and_hold(self):
        for bit, enable in itertools.product((0, 1), repeat=2):
            initial = "0101" + str(bit)
            p = q.simulate("red", initial, (enable,), "gate", "inverse")
            self.assertEqual(int(p["t6/col0/red"]), (1-enable) | bit)
            self.assertEqual(int(p["t6/cmd0/red"]), enable & (1-bit))
            if not enable:
                self.assertEqual("".join(p[f"t6/queue/red/{i}"] for i in range(5)), initial)

    def test_fixed_red_cannot_match_queue(self):
        for enable in (0, 1):
            p = q.simulate("red", "01010", (enable,), "pre", "inverse")
            errors = [i for i in range(4) if p[f"t6/queue/red/{i}"] != "0010"[i]]
            self.assertEqual(errors, [1, 2, 3])

    def test_factorization_against_joint_enumeration(self):
        observed = q.observations()
        # Independent direct joint search for the two fully specified rows.
        scores = []
        for blue in itertools.product((0, 1), repeat=2):
            for orange in itertools.product((0, 1), repeat=2):
                p = {}
                for row, enables in (("blue", blue), ("orange", orange)):
                    p.update(q.simulate(row, q.INITIAL[row], enables, "gate", "inverse"))
                scores.append(sum(value != observed.get(key, "-") for key, value in p.items()))
        rows = q.solve("gate", "inverse")["rows"]
        self.assertEqual(min(scores), sum(rows[r]["minimum_mismatches"] for r in ("blue", "orange")))
        self.assertEqual(scores.count(min(scores)), rows["blue"]["minimizers"] * rows["orange"]["minimizers"])

    def test_forward_frame(self):
        self.assertEqual(q.forward_frame(), {"red": "0010", "orange": "110", "column0": "11101",
                          "cmd0": "10110", "column1": "1110", "cmd1": "0111"})
        self.assertEqual(q.run()["frame6"]["wrong_bits"], 0)

    def test_mux_inverse(self):
        result, conditional = q.run()["results"][-2:]
        self.assertEqual((result["candidate_count"], result["consistent_solutions"]), (1024, 1))
        self.assertEqual(conditional["consistent_solutions"], 8)
        for row, expected in (("purple", "11001"), ("green", "01000")):
            self.assertEqual(result["rows"][row]["witness"]["initial"], expected)

    def test_bit_and_particle_conservation(self):
        for i in range(32):
            original = format(i, "05b")
            for en in (0, 1):
                snap = q.simulate("red", original, (en,), "mux", "conditional")
                after = "".join(snap[f"t6/queue/red/{k}"] for k in range(4)) + snap["t6/col0/red"]
                shift = en and not i % 2
                self.assertEqual(int(after, 2), i >> shift)
                self.assertEqual(after.count("1"), original.count("1"))
                self.assertEqual(int(snap["t6/cmd0/red"]), int(shift))

    def test_exhaustive_outcomes(self):
        m = q.run()
        self.assertEqual([r["minimum_mismatches"] for r in m["results"][:9]], [7, 10, 10, 9, 7, 11, 7, 9, 8])
        self.assertTrue(all(r["consistent_solutions"] == 0 for r in m["results"][:9]))
        self.assertTrue(all(r["candidate_count"] == 32**2 * 2**9 for r in m["results"][:9]))
        self.assertEqual(m["caption_original_lsb"]["mismatches"], 2)


if __name__ == "__main__":
    unittest.main()
