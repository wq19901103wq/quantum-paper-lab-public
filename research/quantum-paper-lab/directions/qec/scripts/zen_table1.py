"""Replay PRX Table I and test every single gate fault in its Appendix M circuits."""
import argparse
from collections import defaultdict
import hashlib
from itertools import product
import json
from pathlib import Path

import stim


REFERENCE = Path(__file__).resolve().parents[1] / "references/zen-table1.json"
CODE_DIR = {"Perfect": "5-1-3", "Steane": "7-1-3", "Shor": "9-1-3-shor",
            "Surface-17": "9-1-3-surface", "Reed-Muller": "15-1-3"}
STATE_DIR = {"1": "one_logical", "-": "minus_logical", "0": "zero-logical", "+": "plus-logical"}


def signature(error, checks):
    return tuple(not error.commutes(g) for g in checks)


def possible_faults(size, sites):
    for axes in product(range(4), repeat=len(sites)):
        if any(axes):
            error = stim.PauliString(size)
            for site, axis in zip(sites, axes):
                error[site] = axis
            yield error


def light_signatures(checks, n):
    light = {signature(stim.PauliString(n), checks)}
    for q in range(n):
        light.update(signature(e, checks) for e in possible_faults(n, [q]))
    return light


def evaluate_axis(operations, code_words, state, axis, css):
    n = len(code_words[0])
    sign = "-" if state in "1-" else "+"
    checks = [stim.PauliString(word) for word in [*code_words, sign + axis * n]]
    # Fail on redundant, incomplete or inconsistent target generators.
    target = stim.TableauSimulator()
    target.set_state_from_stabilizers(checks)
    selected = [j for j, word in enumerate([*code_words, axis * n])
                if not css or set(word) <= {"I", axis}]
    scored = [checks[j] for j in selected]
    light = light_signatures(checks, n)
    projected_light = light_signatures(scored, n)

    # Negative control on the independently defined ideal target.
    opposite = stim.PauliString(("X" if axis == "Z" else "Z") * n)
    target.do(opposite)
    flipped_signs = [target.peek_observable_expectation(g) for g in checks]
    if flipped_signs != [1] * (n - 1) + [-1] or signature(opposite, scored) in projected_light:
        raise ValueError("Logical flip was accepted by the target or weight check")

    full = sum(operations, stim.Circuit())
    size = full.num_qubits
    flags = sorted({q.value for op in operations for q in op[0].targets_copy() if q.value >= n})
    ideal = stim.TableauSimulator()
    ideal.do(full)
    signs = [ideal.peek_observable_expectation(g) for g in checks]
    flag_signs = [ideal.peek_z(q) for q in flags]

    count = dict(faults=0, flagged=0, harmful_ignoring_flags=0, silent_harmful=0,
                 full_pauli_silent_harmful=0)
    examples = {}
    prefix = stim.TableauSimulator()
    prefix.set_num_qubits(size)
    for i, op in enumerate(operations):
        sites = [q.value for q in op[0].targets_copy()]
        prefix.do(op)
        suffix = sum(operations[i+1:], stim.Circuit())
        for error in possible_faults(size, sites):
            final = error.after(suffix)
            symptoms = signature(final[:n], checks)
            alarm = any(final[q] in (1, 2) for q in flags)
            harmful = tuple(symptoms[j] for j in selected) not in projected_light
            full_harmful = symptoms not in light

            # Independently insert the Pauli after the gate and read data and flags.
            trial = prefix.copy()
            trial.do(error)
            trial.do(suffix)
            observed = [trial.peek_observable_expectation(g) for g in checks]
            readout = [trial.peek_z(q) for q in flags]
            if observed != [s * (-1 if b else 1) for s, b in zip(signs, symptoms)]:
                raise ValueError(f"Data propagation mismatch at {i}: {error}")
            if readout != [s * (-1 if final[q] in (1, 2) else 1) for q, s in zip(flags, flag_signs)]:
                raise ValueError(f"Flag propagation mismatch at {i}: {error}")
            count["faults"] += 1
            count["flagged"] += alarm
            count["harmful_ignoring_flags"] += harmful
            count["silent_harmful"] += harmful and not alarm
            count["full_pauli_silent_harmful"] += full_harmful and not alarm
            if not alarm and full_harmful:
                label = "harmful_by_paper_score" if harmful else "full_pauli_only"
                if label not in examples:
                    examples[label] = dict(gate_index=i+1, gate=str(op), injected=str(error),
                                           final_data=str(final[:n]))
    return dict(logical_axis=axis, css_component_score=css, target_expectations=signs,
                flags=flags, flag_z_expectations=flag_signs, **count, first_examples=examples,
                logical_flip_control=dict(target_expectations=flipped_signs, accepted=False))


def wire_order(circuit):
    wires = defaultdict(list)
    for instruction in circuit:
        name = instruction.name
        if name == "I":
            continue
        if name not in {"H", "S", "CX", "CZ"}:
            raise ValueError(f"Unsupported author gate {name}")
        step = 2 if name in {"CX", "CZ"} else 1
        targets = [q.value for q in instruction.targets_copy()]
        for start in range(0, len(targets), step):
            sites = targets[start:start+step]
            gate = (name, *(sorted(sites) if name == "CZ" else sites))
            for q in sites:
                wires[q].append(gate)
    return dict(wires)


def archive_matches(upstream, code, state, method, circuit):
    if method == "IFT-LSP":
        directory = upstream / "circuits/integrated-ft-logical-state-preparation/fully-connected"
        paths = sorted((directory / CODE_DIR[code] / STATE_DIR[state]).glob("*.stim"))
    else:
        directory = upstream / "circuits/verification-circuit-synthesis"
        paths = sorted((directory / CODE_DIR[code]).glob("*_combined.stim"))
    if not paths:
        raise ValueError(f"Missing author archive for {code}, {method}: {directory}")
    expected = wire_order(circuit)
    matches = [str(path.relative_to(upstream)) for path in paths
               if wire_order(stim.Circuit.from_file(path)) == expected]
    return dict(files_compared=len(paths), same_wire_order=matches)


def accepted(result):
    return (all(s == 1 for s in result["target_expectations"])
            and all(abs(s) == 1 for s in result["flag_z_expectations"])
            and result["silent_harmful"] == 0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--upstream", type=Path, required=True)
    args = parser.parse_args()
    raw = REFERENCE.read_bytes()
    inputs = json.loads(raw)
    circuits = {}
    rows = []
    for row in inputs["table_i"]:
        code, state = row["code"], row["state"]
        axis = "Z" if state in "01" else "X"
        for method, figure, paper in zip(("LSP+VCS", "IFT-LSP"), row["appendix_m"], row["paper"]):
            operations = [stim.Circuit(g) for g in inputs["circuits"][str(figure)].split("; ")]
            if figure not in circuits:
                def evaluate(logical_axis):
                    return evaluate_axis(operations, inputs["code_generators"][code], state,
                                         logical_axis, css=code != "Perfect")
                result = dict(table_axis=evaluate(axis))
                if code == "Shor":
                    result["section_iv_axis"] = evaluate("X" if axis == "Z" else "Z")
                circuits[figure] = result
            result = circuits[figure]["table_axis"]
            alternate = circuits[figure].get("section_iv_axis", result)
            observed = [sum(len(op[0].targets_copy()) == 2 for op in operations), len(result["flags"])]
            legacy = (all(s == 1 for s in result["target_expectations"] + result["flag_z_expectations"])
                      and result["full_pauli_silent_harmful"] == 0)
            rows.append(dict(code=code, state=state, method=method, diagram=figure, paper=paper,
                             simulated=observed, delta=[x-y for x,y in zip(observed, paper)],
                             first_pass=observed == paper and legacy,
                             table_axis_pass=observed == paper and accepted(result),
                             section_iv_pass=observed == paper and accepted(alternate),
                             archive=archive_matches(args.upstream, code, state, method,
                                                     sum(operations, stim.Circuit()))))
    totals = {k:sum(r[k] for r in rows) for k in ("first_pass", "table_axis_pass", "section_iv_pass")}
    metrics = dict(reference_sha256=hashlib.sha256(raw).hexdigest(), table_i=rows, circuits=circuits,
                   passed_cells=totals, unique_circuits=len(circuits), distinct_location_paulis=sum(
                       r["table_axis"]["faults"] for r in circuits.values()))
    args.output.write_text(json.dumps(metrics, indent=2) + "\n")


if __name__ == "__main__":
    main()
