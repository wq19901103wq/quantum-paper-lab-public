"""Replay the three cited cube-code gates with the Table II distance-two fault model."""
import argparse
from collections import Counter
from fractions import Fraction
from itertools import product
import json
from pathlib import Path

import stim

from lahiri_code_switch import resources


def choi_checks(encoding, hadamards):
    # Eight data qubits, the flag at 8 and three noiseless references at 9–11.
    rows = []
    for bits in encoding:
        row = stim.PauliString(12)
        for q in range(8):
            row[q] = {(0, 0): "I", (1, 0): "X", (0, 1): "Z", (1, 1): "Y"}[bits[q], bits[8 + q]]
        rows.append(row)
    checks = rows[6:]
    for j in range(3):
        logical_x, logical_z = rows[j], rows[j + 3]
        if j in hadamards:
            logical_x, logical_z = logical_z, logical_x
        for data, axis in [(logical_x, "X"), (logical_z, "Z")]:
            bell = data.copy()
            bell[9 + j] = axis
            checks.append(bell)
    return checks


def gate_sequence(source, *, use_z_readout=True):
    ops = []
    for op in stim.Circuit(source):
        targets = [t.value for t in op.targets_copy()]
        if op.name in ("RX", "MX") and targets == [8] and not use_z_readout:
            ops.append((op.name, 8))
        elif op.name == "RX" and targets == [8]:
            ops.append(("H", 8))  # Available ancilla starts in |0>.
        elif op.name == "MX" and targets == [8]:
            ops.extend([("H", 8), ("M", 8)])
        elif op.name == "DETECTOR" and targets == [-1]:
            continue
        elif op.name in ("S", "H", "X", "Z", "SQRT_X"):
            ops.extend((op.name, q) for q in targets)
        elif op.name in ("CX", "CY", "CZ"):
            ops.extend((op.name, a, b) for a, b in zip(targets[::2], targets[1::2], strict=True))
        else:
            raise ValueError(f"Unexpected upstream instruction: {op}")
    return ops


def score(ops, encoding, logicals, cube):
    for gate, q, *other in ops:
        if other and 8 not in (q, *other) and not cube[q][other[0]]:
            raise ValueError(f"Non-native coupling: {q}, {other[0]}")
    initial = stim.TableauSimulator()
    flag = stim.PauliString("________Z___")
    checks = choi_checks(encoding, logicals)
    initial.set_inverse_tableau(stim.Tableau.from_stabilizers([*choi_checks(encoding, ()), flag]).inverse())
    # A terminal flag readout can be deferred past operations on other wires.
    if [op for op in ops if op[0] == "M"] != [("M", 8)]:
        raise ValueError("Expected one readout on qubit 8")
    readout = ops.index(("M", 8))
    if any(8 in op[1:] for op in ops[readout + 1:]):
        raise ValueError("This scorer expects one terminal measurement on the flag")
    unitary = stim.Circuit()
    for gate, *qs in ops:
        if gate != "M":
            unitary.append(gate, qs)
    ideal = initial.copy()
    ideal.do(unitary)
    ideal_signs = [ideal.peek_observable_expectation(p) for p in [*checks, flag]]
    if ideal_signs != [1] * 12:
        raise ValueError(f"Incorrect signed Choi state or ideal flag: {ideal_signs}")

    counts = Counter()
    locations = Counter()
    by_kind = Counter()
    units = Counter()
    no_flag_silent = 0

    def record(p, flag_flip, kind, weight15):
        nonlocal no_flag_silent
        syndrome = any(not p.commutes(s) for s in checks[:5])
        logical = any(not p.commutes(s) for s in checks[5:])
        alarm = flag_flip ^ (not p.commutes(flag))
        if not syndrome and logical:
            no_flag_silent += 1
        if syndrome or (alarm and logical):
            outcome = "undecodable"
        elif logical:
            outcome = "silent"
        elif alarm:
            outcome = "forfeited"
        else:
            outcome = "harmless"
        by_kind[kind] += 1
        counts[outcome] += 1
        units[outcome] += weight15

    suffix = stim.Circuit()

    def inject(kind, qs):
        locations[kind] += 1
        for axes in product("IXYZ", repeat=len(qs)):
            if all(a == "I" for a in axes):
                continue
            p = stim.PauliString(12)
            for q, a in zip(qs, axes):
                p[q] = a
            record(p.after(suffix), False, kind, 5 if len(qs) == 1 else 1)

    for gate, *qs in reversed(ops):
        if gate == "M":
            locations["readout"] += 1
            record(stim.PauliString(12), True, "readout", 15)
        else:
            if gate not in ("X", "Z"):
                inject(gate, qs)
            step = stim.Circuit()
            step.append(gate, qs)
            suffix = step + suffix
    for q in range(9):
        inject("input", [q])
    metrics = resources(ops, 8, 9)
    cost = Fraction(units["undecodable"], 15)
    metrics.update(detectors=abs(ideal_signs[-1]), silent1=counts["silent"], undecodable_cost=float(cost))
    return dict(metrics=metrics, exact_undecodable_cost=str(cost), ideal_expectations=ideal_signs,
                single_faults=sum(counts.values()), locations_by_kind=locations, faults_by_kind=by_kind,
                fault_outcomes=counts, weights_in_fifteenths=units, silent1_if_flag_ignored=no_flag_silent)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--upstream", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    config = args.upstream / "src/htlogicalgates/resources"
    encoding = json.loads((config / "encodings.json").read_text())["8_3_2"]["enc_t"]
    cube = json.loads((config / "connectivities.json").read_text())["8_3_2_cube"]["con"]
    results = {}
    for label in ("0", "01", "012"):
        path = args.upstream / "examples" / f"color832_ht_H{label}.txt"
        source = path.read_text()
        result = score(gate_sequence(source), encoding, tuple(map(int, label)), cube)
        result["depth_with_native_x_readout"] = resources(gate_sequence(source, use_z_readout=False), 8, 9)["depth"]
        results[f"H{label}"] = result
    args.output.write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    main()
