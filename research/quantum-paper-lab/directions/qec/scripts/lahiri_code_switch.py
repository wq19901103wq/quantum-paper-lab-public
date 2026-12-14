"""Exact branch and single-fault simulation of the two code switches in Table III."""
import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass
from fractions import Fraction
from itertools import combinations, product
import json
from pathlib import Path

import stim


def forward():
    # Fig. 3b, read each CNOT from its small control dot to its circled target.
    # A solid dot at both ends denotes CZ. One layer can span multiple columns.
    return [
        ("CX", 1, 9), ("H", 15), ("H", 16), ("CX", 2, 10), ("CX", 3, 11),
        ("CX", 4, 12), ("CX", 6, 14), ("H", 7), ("CX", 7, 13), ("CX", 15, 9),
        ("CX", 7, 9), ("CX", 15, 10), ("CX", 13, 14), ("CX", 7, 10),
        ("CX", 13, 11), ("CX", 15, 12), ("CX", 5, 13), ("CX", 7, 12),
        ("CX", 15, 11), ("CX", 0, 7), ("CX", 15, 13), ("CX", 16, 7),
        ("CX", 15, 14), ("CX", 15, 7), ("CX", 7, 8), ("H", 15),
        ("CX", 3, 7), ("CX", 16, 8), ("M", 15), ("CX", 6, 7), ("CX", 16, 15),
        ("CZ", 4, 16), ("CX", 7, 15), ("CX", 6, 7), ("CX", 9, 15),
        ("CZ", 11, 16), ("CX", 4, 7), ("CZ", 14, 16), ("M", 15),
        ("CZ", 5, 16), ("CX", 7, 15), ("CX", 16, 7), ("CX", 10, 15),
        ("CX", 12, 15), ("CX", 16, 15), ("H", 16), ("CX", 13, 15),
        ("M", 15), ("M", 16),
    ]


def reverse():
    # Appendix D.4. The auxiliary register starts after the two data blocks.
    ops = []
    for j in range(8):
        ops.extend([("H", 7 + j), ("CX", 7 + j, 22 + j), ("M", 22 + j)])
    for j in range(7):
        ops.extend([("CX", j, 15 + j), ("CX", 15 + j, j)])
    for q, bits in [(16, (1, 3, 5, 7)), (17, (1, 2, 5, 6)),
                    (15, (2, 3, 4, 5)), (19, (4, 5, 6, 7))]:
        ops.append(("Z_IF", q, bits))
    return ops


def choi_checks(n, offset, ref):
    """CSS checks and logical XX/ZZ to the untouched reference qubit."""
    def observable(axis, sites):
        p = stim.PauliString(ref + 1)
        for q in sites:
            p[q] = axis
        return p
    planes = [{offset + j for j in range(n) if ((j + 1) >> b) & 1}
              for b in range(n.bit_length())]
    z_checks = list(planes)
    if n == 15:
        z_checks += [a & b for a, b in combinations(planes, 2)]
    logical = [*range(offset, offset + n), ref]
    return ([observable("X", s) for s in planes] + [observable("Z", s) for s in z_checks]
            + [observable("X", logical), observable("Z", logical)])


def prepare(n_input, ref):
    checks = choi_checks(n_input, 0, ref)
    for q in range(n_input, ref):
        p = stim.PauliString(ref + 1)
        p[q] = "Z"
        checks.append(p)
    sim = stim.TableauSimulator()
    sim.set_inverse_tableau(stim.Tableau.from_stabilizers(checks).inverse())
    return sim


@dataclass(frozen=True)
class Fault:
    after: int
    kind: str
    paulis: tuple = ()


def single_faults(ops, n_qubits):
    for q in range(n_qubits):
        for axis in "XYZ":
            yield Fault(-1, "input", ((q, axis),))
    for i, (gate, *qubits) in enumerate(ops):
        if gate == "M":
            yield Fault(i, "readout")
        if gate in ("CX", "CZ", "H"):
            for axes in product("IXYZ", repeat=len(qubits)):
                paulis = tuple((q, a) for q, a in zip(qubits, axes) if a != "I")
                if paulis:
                    yield Fault(i, gate, paulis)


def inject(sim, paulis):
    for q, axis in paulis:
        getattr(sim, axis.lower())(q)


def branches(initial, ops, checks, fault=None):
    """Visit every nonzero-probability projective outcome, then apply feedforward."""
    initial = initial.copy()
    if fault and fault.after == -1:
        inject(initial, fault.paulis)

    def visit(sim, start, record, count):
        for i in range(start, len(ops)):
            gate, q, *args = ops[i]
            at_fault = fault is not None and fault.after == i
            if gate == "M":
                sign = sim.peek_z(q)
                outcomes = (0, 1) if sign == 0 else (int(sign < 0),)
                for physical in outcomes:
                    post = sim.copy()
                    post.postselect_z(q, desired_value=bool(physical))
                    reported = physical ^ at_fault
                    yield from visit(post, i + 1, record | (reported << count), count + 1)
                return
            if gate == "CX":
                sim.cx(q, args[0])
            elif gate == "CZ":
                sim.cz(q, args[0])
            elif gate == "H":
                sim.h(q)
            elif gate in ("Z_IF", "X_IF"):
                if sum((record >> j) & 1 for j in args[0]) % 2:
                    (sim.z if gate == "Z_IF" else sim.x)(q)
            else:
                raise ValueError(gate)
            if at_fault:
                inject(sim, fault.paulis)
        signs = [sim.peek_observable_expectation(p) for p in checks]
        if 0 in signs:
            raise ValueError("Output is not an eigenstate of an expected Choi observable")
        yield record, sum((s < 0) << j for j, s in enumerate(signs))
    yield from visit(initial, 0, 0, 0)


def detector_basis(ideal_records, n_measurements):
    """Find independent constant parities; record the expected sign of each."""
    span = {0}
    basis = []
    for mask in range(1, 1 << n_measurements):
        values = {(mask & r).bit_count() % 2 for r in ideal_records}
        if len(values) == 1 and mask not in span:
            span.update([s ^ mask for s in span])
            basis.append((mask, values.pop()))
    return basis


def resources(ops, n_data, n_qubits, *, conditional_layers=1, wait_for_measurement=True):
    """Pack operations in wire order. Timing controls leave the circuit intact."""
    available_at = [0] * n_qubits
    measured_at = []
    touched = set()
    for gate, q, *args in ops:
        qubits = [q, args[0]] if gate in ("CX", "CY", "CZ") else [q]
        needs = [available_at[k] for k in qubits]
        conditional = gate in ("Z_IF", "X_IF")
        if conditional and wait_for_measurement:
            needs.extend(measured_at[j] for j in args[0])
        finish = max(needs) + (conditional_layers if conditional else 1)
        for k in qubits:
            available_at[k] = finish
            touched.add(k)
        if gate == "M":
            measured_at.append(finish)
    return dict(available_ancillas=n_qubits - n_data,
                used_ancillas=sum(q >= n_data for q in touched),
                depth=max(available_at), two_qubit_gates=sum(g[0] in ("CX", "CY", "CZ") for g in ops))


def score(ops, n_input, n_output, output_start, n_data, n_qubits, *, css_hadamard=False):
    initial = prepare(n_input, n_qubits)
    checks = choi_checks(n_output, output_start, n_qubits)
    if css_hadamard:
        checks[-2][n_qubits] = "Z"  # logical X with reference Z
        checks[-1][n_qubits] = "X"
    ideal = dict(branches(initial, ops, checks))
    if not ideal or any(ideal.values()):
        raise ValueError("Incorrect ideal logical action")
    n_meas = sum(op[0] == "M" for op in ops)
    detectors = detector_basis(ideal, n_meas)
    units = {axis: {0} for axis in "XYZ"}
    for q in range(output_start, output_start + n_output):
        for axis in "XYZ":
            p = stim.PauliString(n_qubits + 1)
            p[q] = axis
            units[axis].add(sum((not p.commutes(check)) << j for j, check in enumerate(checks)))
    joint = set.union(*units.values())
    light = ({x ^ z for x in units["X"] for z in units["Z"]} if css_hadamard else joint)
    synd_mask = (1 << (len(checks) - 2)) - 1
    events = []
    labels = defaultdict(set)
    n_branches = 0
    for fault in single_faults(ops, n_qubits):
        signatures = set()
        for record, sig in branches(initial, ops, checks, fault):
            pattern = sum((((record & m).bit_count() % 2) ^ value) << j
                          for j, (m, value) in enumerate(detectors))
            signatures.add((pattern, sig))
            n_branches += 1
        if len(signatures) != 1:
            raise ValueError(f"Branch-dependent fault signature {fault}: {signatures}")
        pattern, sig = signatures.pop()
        labels[pattern, sig & synd_mask].add(sig)
        events.append((fault, pattern, sig))
    silent, undecodable, forfeited = [], [], []
    for fault, pattern, sig in events:
        if pattern == 0 and sig not in light:
            silent.append(fault)
        if pattern and len(labels[pattern, sig & synd_mask]) > 1:
            (forfeited if sig in light else undecodable).append(fault)
    weights = {"input": Fraction(1, 3), "CX": Fraction(1, 15), "CZ": Fraction(1, 15), "H": Fraction(1, 3),
               "readout": Fraction(1)}
    metrics = resources(ops, n_data, n_qubits)
    metrics.update(detectors=len(detectors), silent1=len(silent),
                   undecodable_cost=float(sum(weights[f.kind] for f in undecodable)))
    result = dict(metrics=metrics, ideal_branches=len(ideal),
                valid_choi_branches=sum(sig == 0 for sig in ideal.values()),
                detector_masks=detectors, single_faults=len(events),
                fault_counts=Counter(f.kind for f, _, _ in events),
                fault_branches=n_branches, detected_faults=sum(bool(p) for _, p, _ in events),
                undecodable_events=len(undecodable), forfeited_events=len(forfeited),
                silent_fault_details=[dict(after=f.after, op=ops[f.after] if f.after >= 0 else None,
                                           paulis=f.paulis) for f in silent])
    if css_hadamard:
        extra = [(f, s) for f, p, s in events if p == 0 and s in light and s not in joint]
        result["joint_weight_control"] = dict(silent1=len(silent) + len(extra))
        if extra:
            f, s = extra[0]
            result["joint_weight_control"]["first_extra"] = dict(
                after=f.after, op=ops[f.after] if f.after >= 0 else None, paulis=f.paulis,
                signature=s, pattern=0)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    fwd = forward()
    results = {"steane_to_rm": score(fwd, 7, 15, 0, 15, 17),
               "rm_to_steane": score(reverse(), 15, 7, 15, 22, 38)}
    # Fig. 6a also reports a valid circuit with one silent fault when the
    # temporary data orientation of the *first* Z-check probe is reversed.
    variant = fwd.copy()
    first = variant.index(("CX", 6, 7))
    last = variant.index(("CX", 6, 7), first + 1)
    for i in range(first, last + 1):
        if variant[i] == ("CX", 6, 7):
            variant[i] = ("CX", 7, 6)
        elif variant[i] == ("CX", 7, 15):
            variant[i] = ("CX", 6, 15)
    results["figure6a_failed_orientation"] = score(variant, 7, 15, 0, 15, 17)
    args.output.write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    main()
