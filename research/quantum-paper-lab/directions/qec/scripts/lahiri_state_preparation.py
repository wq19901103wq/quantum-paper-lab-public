"""Recompute the three named Zen et al. baselines in Lahiri and Marquardt, Table I."""
import argparse
from collections import Counter
from fractions import Fraction
from itertools import combinations
import json
from pathlib import Path

import stim

from lahiri_code_switch import resources, single_faults


CIRCUITS = {
    7: "integrated-ft-logical-state-preparation/fully-connected/7-1-3/zero-logical/7_3.stim",
    19: "distance-5/19-1-5/19_4_0_combined.stim",
    25: "distance-5/25-1-5/25_0_1_combined.stim",
}

# Zen et al., PRX 15, 041012, Table III. Leftmost character is wire 0.
STEANE = [(0, 2, 4, 6), (1, 2, 5, 6), (3, 4, 5, 6)]
COLOR = [(2, 5, 8, 9), (10, 12, 17, 18), (10, 11, 13, 18), (0, 1, 14, 15),
         (0, 1, 3, 4, 6, 16), (2, 4, 8, 16), (1, 6, 7, 15), (3, 6, 7, 10, 11, 12),
         (3, 4, 8, 9, 11, 13)]
SURFACE_X = [(0, 1), (2, 3), (1, 2, 6, 7), (3, 4, 8, 9), (5, 6, 10, 11),
             (7, 8, 12, 13), (11, 12, 16, 17), (13, 14, 18, 19), (15, 16, 20, 21),
             (17, 18, 22, 23), (21, 22), (23, 24)]
SURFACE_Z = [(0, 1, 5, 6), (2, 3, 7, 8), (4, 9), (5, 10), (6, 7, 11, 12),
             (8, 9, 13, 14), (10, 11, 15, 16), (12, 13, 17, 18), (14, 19), (15, 20),
             (16, 17, 21, 22), (18, 19, 23, 24)]
CHECKS = {7: (STEANE, STEANE), 19: (COLOR, COLOR), 25: (SURFACE_X, SURFACE_Z)}


def target_checks(n, x_sites, z_sites):
    rows = []
    for axis, supports in [("X", x_sites), ("Z", [*z_sites, range(n)])]:
        for support in supports:
            p = stim.PauliString(n)
            for q in support:
                p[q] = axis
            rows.append(p)
    stim.Tableau.from_stabilizers(rows)  # Require one independent row per data qubit.
    return rows


def elementary_gates(circuit):
    for inst in circuit:
        if inst.name == "I":
            continue
        if inst.name not in ("H", "CX", "CZ"):
            raise ValueError(f"Unsupported upstream gate: {inst}")
        targets = [target.qubit_value for target in inst.targets_copy()]
        width = 1 if inst.name == "H" else 2
        for j in range(0, len(targets), width):
            yield (inst.name, *targets[j:j + width])


def score(circuit, n, checks, source, *, full_pauli=False):
    total = circuit.num_qubits
    unitary = list(elementary_gates(circuit))
    ops = unitary + [("M", q) for q in range(n, total)]
    sim = stim.TableauSimulator()
    sim.do_circuit(circuit)
    target = checks if full_pauli else target_checks(n, *checks)
    signs = [sim.peek_observable_expectation(p) for p in target]
    flags = [sim.peek_z(q) for q in range(n, total)]
    if signs != [1] * n or flags != [1] * (total - n):
        raise ValueError(f"{source} fails the ideal state/flag test: {signs} {flags}")

    # For CSS zero states only Z rows (including logical Z) matter.
    # The non-CSS perfect code needs all five rows and the full Pauli.
    scored = target if full_pauli else target[len(checks[0]):]

    def syndrome(p):
        return sum((not p.commutes(row)) << j for j, row in enumerate(scored))

    units = set()
    for q in range(n):
        p = stim.PauliString(n)
        for axis in ("XYZ" if full_pauli else "X"):
            p[q] = axis
            units.add(syndrome(p))
    light1 = {0, *units}
    light2 = light1 | {a ^ b for a, b in combinations(units, 2)}
    # Stim merges adjacent gates of the same kind. Build suffixes from elementary
    # operations so each H, CX or CZ has its own fault location.
    suffix = stim.Circuit()
    suffixes = {}
    for i in reversed(range(len(unitary))):
        suffixes[i] = suffix
        gate, *qs = unitary[i]
        before = stim.Circuit()
        before.append(gate, qs)
        suffix = before + suffix
    suffixes[-1] = suffix

    events = []
    counts = Counter()
    weight15 = {"input": 5, "H": 5, "CX": 1, "CZ": 1, "readout": 15}
    for f in single_faults(ops, total):
        counts[f.kind] += 1
        location = (f.after, f.paulis[0][0]) if f.kind == "input" else (f.after,)
        if f.kind == "readout":
            pattern, sig = 1 << (ops[f.after][1] - n), 0
        else:
            p = stim.PauliString(total)
            for q, axis in f.paulis:
                p[q] = axis
            p = p.after(suffixes[f.after])
            pattern = sum(1 << (q - n) for q in range(n, total) if p[q] in (1, 2))
            sig = syndrome(p[:n])
        events.append((location, pattern, sig, weight15[f.kind]))

    heavy = [event for event in events if event[2] not in light1]
    alarming = {pattern for _, pattern, _, _ in heavy if pattern}
    herald = Fraction(sum(w for _, p, _, w in heavy if p), 15)
    waste = Fraction(sum(w for _, p, s, w in events if p in alarming and s in light1), 15)
    metrics = resources(ops, n, total)
    metrics.update(detectors=len(flags), silent1=sum(p == 0 for _, p, _, _ in heavy),
                   herald=float(herald), waste=float(waste))
    pairs = None
    if n in (19, 25):
        pairs = silent2 = 0
        for (loc1, p1, s1, _), (loc2, p2, s2, _) in combinations(events, 2):
            if loc1 != loc2:
                pairs += 1
                if p1 == p2 and (s1 ^ s2) not in light2:
                    silent2 += 1
        metrics["silent2"] = silent2
    details = {}
    if full_pauli:
        # Preserve which alarm and fault channel discarded an otherwise usable shot.
        wasted = Counter((p, f.kind) for f, (_, p, s, _) in zip(single_faults(ops, total), events)
                         if p in alarming and s in light1)
        details["waste_breakdown"] = [
            dict(alarm=p, kind=kind, faults=count, weight15=count * weight15[kind])
            for (p, kind), count in sorted(wasted.items())]
    return dict(metrics=metrics, **details,
                target_stabilizer_expectations=signs, ancillary_z_expectations=flags,
                exact_herald=str(herald), exact_waste=str(waste), single_faults=len(events),
                single_faults_by_kind=counts, distinct_location_fault_pairs=pairs,
                silent1_if_flags_ignored=len(heavy))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--upstream", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    results = {}
    for n, path in CIRCUITS.items():
        source = str(Path("circuits") / path)
        circuit = stim.Circuit.from_file(args.upstream / source)
        results[n] = dict(upstream_file=source, **score(circuit, n, CHECKS[n], source))
    args.output.write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    main()
