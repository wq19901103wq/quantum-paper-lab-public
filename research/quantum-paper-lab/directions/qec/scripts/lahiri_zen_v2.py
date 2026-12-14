"""Rescore Zen's PRX Appendix M and S circuits under Lahiri v2 Table I."""
import argparse
import json
from pathlib import Path

import stim

from lahiri_state_preparation import CHECKS, elementary_gates, score
from zen_table1 import REFERENCE


def perfect(upstream):
    ref = json.loads(REFERENCE.read_text())
    checks = [stim.PauliString(word) for word in [*ref["code_generators"]["Perfect"], "-ZZZZZ"]]
    stim.Tableau.from_stabilizers(checks)
    appendix = stim.Circuit(ref["circuits"]["2"].replace("; ", "\n"))
    result = {"appendix_m_2": score(appendix, 5, checks, "Appendix M 2", full_pauli=True)}
    base = (upstream / "circuits/integrated-ft-logical-state-preparation"
            / "fully-connected/5-1-3/one_logical")
    counts = {}
    for path in sorted(base.glob("*.stim")):
        gates = list(elementary_gates(stim.Circuit.from_file(path)))
        counts[path.name] = sum(len(g) == 3 for g in gates)
        if counts[path.name] != 12:
            continue
        # Remove holes in the upstream ancillary wire numbering, keeping order.
        wires = sorted({q for _, *qs in gates for q in qs})
        compact = stim.Circuit()
        for gate, *qs in gates:
            compact.append(gate, [wires.index(q) for q in qs])
        result[path.name] = dict(original_wires=wires,
                                 **score(compact, 5, checks, path.name, full_pauli=True))
    if len(result) == 1:
        raise ValueError(f"No matching upstream circuit found at {base}")
    result["archive_two_qubit_gates"] = counts
    return result


def color():
    ref = json.loads(REFERENCE.with_name("zen-appendix-s.json").read_text())["19"]
    circuit = stim.Circuit()
    circuit.append("H", ref["H"])
    for pair in ref["encoding"] + ref["verification"]:
        circuit.append("CX", pair)
    return score(circuit, 19, CHECKS[19], "Appendix S")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--upstream", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    results = {"perfect": perfect(args.upstream), "color_appendix_s": color()}
    args.output.write_text(json.dumps(results, indent=2) + "\n")
