"""Check the original Table I baselines, including the measurement record mapping."""
import json
from pathlib import Path
import sys
import unittest

import stim

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from lahiri_code_switch import single_faults
from lahiri_surface import encoder, fault_groups, ideal, layout, target
from lahiri_surface_sources import ARCHIVE, SOURCE, TABLE, compare, preparation, wires


def forward_groups(ops, n, rows):
    """Propagate each fault through the remaining Clifford gates with Stim."""
    total = 2*n - 1
    suffix = [stim.Circuit() for _ in range(len(ops)+1)]
    for i in reversed(range(len(ops))):
        gate, *qubits = ops[i]
        if gate != "M":  # Final ancilla readouts only control Z on data.
            suffix[i].append(gate, qubits)
        suffix[i] += suffix[i+1]
    # Match the reverse pass order, then the input positions in qubit order.
    groups = [[] for _ in range(len(ops)+total)]
    for fault in single_faults(ops, total):
        p = stim.PauliString(total)
        for q, axis in fault.paulis:
            p[q] = axis
        if fault.kind == "readout":
            p[ops[fault.after][1]] = "X"
        data = p.after(suffix[fault.after+1])[:n]
        location = len(ops) - 1 - fault.after if fault.after >= 0 else len(ops) + fault.paulis[0][0]
        groups[location].append(sum((not data.commutes(row)) << i for i, row in enumerate(rows)))
    return groups


class SurfaceSourceTests(unittest.TestCase):
    def test_original_circuits_and_timing(self):
        archive = json.loads(ARCHIVE.read_bytes())
        for method, d in TABLE:
            with self.subTest(method=method, d=d):
                row = compare(method, d, archive)
                self.assertEqual(row["metrics"], row["paper"])
                self.assertFalse(any(row["delta"].values()))
                if method == "ME":
                    self.assertEqual(row["ideal_branches"], 1 << ((d*d-1)//2))
                    self.assertEqual((row["explicit_depth"], row["explicit_depth_delta"]), (8, 1))
                else:
                    self.assertEqual(row["ideal_branches"], 1)

                # Directly enumerate distinct-location pairs without the cached grouping.
                # Terminal Z corrections leave all X residuals unchanged.
                ops = preparation(stim.Circuit.from_file(SOURCE / row["source"]), d, method)
                x, z = layout(d)
                checks, units = target(d*d, x, z)
                forward = forward_groups(ops, d*d, checks[len(x):])
                backward = fault_groups(ops, 2*d*d-1, units, [], len(z)+1)
                self.assertEqual(forward, [list(group) for _, group in backward])
                self.assertEqual(sum(map(len, forward)), row["matched_single_faults"])
                one = {0, *units}
                two = {a ^ b for a in one for b in one}
                previous = []
                silent2 = 0
                for group in forward:
                    if d >= 5:
                        silent2 += sum((a ^ b) not in two for a in group for b in previous)
                    previous.extend(group)
                self.assertEqual(sum(e not in one for e in previous), row["metrics"]["silent1"])
                if d >= 5:
                    self.assertEqual(silent2, row["metrics"]["silent2"])

    def test_layout_order_feedback_fails_on_original_mx(self):
        x, z = layout(3)
        raw = stim.Circuit.from_file(SOURCE / "measurement_encoding_Z_L3.stim")
        ops = preparation(raw, 3, "ME")
        self.assertEqual([op[1] for op in ops if op[0] == "M"], [9, 16, 11, 14])
        ref = encoder(3, x, z, "ME-ancilla", x_order=(3, 2, 0, 1))
        ops.extend(op for op in ref if op[0] == "Z_IF")
        with self.assertRaisesRegex(ValueError, "Wrong logical zero"):
            ideal(ops, target(9, x, z)[0], z)

    def test_wrong_control_and_non_data_detector(self):
        raw = (SOURCE / "measurement_encoding_Z_L3.stim").read_text()
        ops = preparation(stim.Circuit(raw), 3, "ME")
        reversed_cx = raw.replace("CX 9 2", "CX 2 9")
        self.assertNotEqual(wires(ops), wires(preparation(stim.Circuit(reversed_cx), 3, "ME")))
        with self.assertRaisesRegex(ValueError, "non-data record"):
            preparation(stim.Circuit(raw.replace("rec[-9]", "rec[-10]", 1)), 3, "ME")
