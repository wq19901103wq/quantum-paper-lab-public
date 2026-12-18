"""Enumerate one shared logical Clifford convention for BDSW v2 (stdlib only)."""

import argparse
import csv
import itertools
import math
import json
from pathlib import Path
import bdsw_five as five
import bdsw_recovery as recovery

AXES = "XYZ"


def cliffords():
    # Proper signed permutations are exactly the 24 Pauli conjugation actions.
    for perm in itertools.permutations(range(3)):
        inversions = sum(perm[i] > perm[j] for i in range(3) for j in range(i + 1, 3))
        parity = -1 if inversions % 2 else 1
        for signs in itertools.product((-1, 1), repeat=3):
            if parity * signs[0] * signs[1] * signs[2] == 1:
                yield tuple((AXES[perm[i]], signs[i]) for i in range(3))


def transform_axis(axis, c):
    j = AXES.index(axis)
    return c[j]


def apply_axis(action, v):
    axis, sign = action
    a, b = v
    x, y = {"X": (b, a), "Y": (-1j * b, 1j * a), "Z": (a, -b)}[axis]
    return sign * x, sign * y


def columns(c):
    # Gaussian integer columns. Divide both by sqrt(norm) for a unitary.
    z, sign = c[2]
    first = {"X": (1, sign), "Y": (1, 1j * sign), "Z": (1, 0) if sign == 1 else (0, 1)}[
        z
    ]
    second = apply_axis(c[0], first)
    assert apply_axis(c[1], first) == tuple(1j * v for v in second)
    return first, second


def inverse(axis, c):
    if axis == "I":
        return ("I", 1)
    return next((a, sign) for a, (b, sign) in zip(AXES, c) if axis == b)


def relabel(bits, c):
    z, x = bits
    return inverse(recovery.LABELS[z * 2 + x], c)[0]


def transformed_columns(c, encoded, paper):
    basis = columns(c)
    norm = sum(int((z.conjugate() * z).real) for z in basis[0])
    pairs = [
        (a * u + b * v, a * x + b * y)
        for a, b in basis
        for u, v, x, y in zip(*encoded, *paper)
    ]
    diff_sq = max(int(((e - p).conjugate() * (e - p)).real) for e, p in pairs)
    overlap = sum(e.conjugate() * p for e, p in pairs)
    # Proportional matrices saturate Cauchy-Schwarz. No per-column phases.
    for j in (0, 1):
        assert sum((t[j].conjugate() * t[j]).real for t in pairs) == 128 * norm
    return diff_sq, norm, overlap


def evaluate():
    paper, encoded = recovery.paper_vectors(), recovery.circuit_vectors()
    # Integer vectors share denominator 8. Compare only one phase common to both columns.
    swapped = encoded == paper[::-1]
    amp_diff = max(
        abs(a - b) for col_a, col_b in zip(encoded, paper) for a, b in zip(col_a, col_b)
    )
    refs = five.references()
    table = {
        tuple(map(int, r["measurement"])): tuple(map(int, r["final"][:2])) for r in refs
    }
    good, eq73_good, bad = 0, 0, 0
    error_rows = []
    raw_labels = []
    for label, err in enumerate(five.single_errors()):
        out = five.circuit(err)
        s = five.measurement(out)
        correction = table[s]
        restored = recovery.xor(out[:2], correction)
        ok = restored == (0, 0)
        good += ok
        # Eq.73 interchanges the X and Z recovery labels (bits 01 and 10).
        reversed_correction = (correction[1], correction[0])
        eq73_good += recovery.xor(out[:2], reversed_correction) == (0, 0)
        raw_labels.append((out[:2], correction, reversed_correction))
        error_rows.append(
            dict(
                error=five.string(err),
                syndrome=five.string(s),
                table3_recovery=five.string(correction),
                table1_restored=five.string(restored),
                table1_success=ok,
            )
        )
    results = []
    for i, c in enumerate(cliffords()):
        sq, norm, overlap = transformed_columns(c, encoded, paper)
        post = [tuple(relabel(b, c) for b in triple) for triple in raw_labels]
        t1 = sum(a == b for a, b, d in post)
        t73 = sum(a == d for a, b, d in post)
        common = overlap.conjugate() * overlap == (128 * norm) ** 2
        results.append(
            dict(
                id=i,
                conjugation=dict(zip(AXES, c)),
                relative_pauli=inverse("X", c),
                fixed_phase_max_amplitude_gap=math.sqrt(sq / norm) / 8,
                exact_squared_gap=[sq, 64 * norm],
                relative_trace_abs=abs(overlap) / (64 * norm),
                common_phase_equal=common,
                table3_table1_single_errors=t1,
                eq73_single_errors=t73,
            )
        )
        bad += int(not common or t1 != 16 or t73 != 16)
    return dict(
        source="arXiv:quant-ph/9604024v2",
        paper_version="v2 (1996-08-08)",
        scope=["Fig.18", "Table 1", "Table 3", "Eqs. (73), (91), (92)"],
        model="five ideal pairs; Fig.18 U1 transpose encoding and U2 decoding; ancilla 0000; fixed Table 3 recovery",
        tolerance=0,
        cliffords_enumerated=len(results),
        state_and_operator_transform="same C on both codeword columns, Pauli errors, and recovery operators",
        printed_codeword_relation=dict(
            circuit_columns_are_paper_columns_reversed=swapped,
            fixed_phase_amplitude_difference_numerator=amp_diff,
            denominator=8,
            permitted_global_phase="common to both columns",
        ),
        recovery=dict(
            table3_then_table1_success=good,
            eq73_order_success=eq73_good,
            errors=len(error_rows),
            rows=error_rows,
        ),
        conflicts=[
            "Fixed printed columns require the relative logical X (Fig.18 columns are (p1,p0)); common C on states and operators conjugates this X but cannot turn it into identity.",
            "Eq.(73) swaps X/Z relative to Table 1; common conjugation preserves the disagreement, while Table 3 + Table 1 restores all 16 errors and Eq.(73) restores only 6.",
            "Thus no one of the 24 common Clifford conventions resolves both discrepancies; Table 3/Table 1 is the directly computed consistent recovery pair.",
        ],
        clifford_results=results,
        failed_shared_conventions=bad,
        extra_codeword_state_difference=str(
            recovery.code_comparison()["amplitude_max_difference"]
        ),
        provenance={
            "runtime_reads": {
                "scripts/bdsw_five.py": "Fig.18 gate sequence; reads results/bdsw-five-20261214/reference.csv",
                "results/bdsw-five-20261214/reference.csv": "v2 Table 3 transcription",
                "scripts/bdsw_recovery.py": "exact vectors and Pauli action; AST-reads scripts/bdsw_codewords.py",
                "scripts/bdsw_codewords.py": "printed Eq.(91)/(92) bitstrings",
            },
            "research_inputs_read_for_protocol": [
                "research/quantum-paper-lab/AGENTS.md",
                "research/quantum-paper-lab/docs/AGENT_GUIDE.md",
                "research/quantum-paper-lab/catalog/knowledge.json",
                "research/quantum-paper-lab/directions/qec/BDSW_ALICE_COMPARISON.md",
                "research/quantum-paper-lab/directions/qec/BDSW_LOGICAL_COMPARISON.md",
                "research/quantum-paper-lab/directions/qec/BDSW_FRAMES_COMPARISON.md",
                "research/quantum-paper-lab/directions/qec/BDSW_FIVE_COMPARISON.md",
                "research/quantum-paper-lab/directions/qec/BDSW_RECOVERY_COMPARISON.md",
                "research/quantum-paper-lab/directions/qec/BDSW_HASHING_COMPARISON.md",
                "research/quantum-paper-lab/directions/qec/results/bdsw-frames-20261216/protocol.md",
                "research/quantum-paper-lab/directions/qec/results/bdsw-alice-20261218/protocol.md",
                "research/quantum-paper-lab/directions/qec/results/bdsw-logical-20261216/protocol.md",
            ],
        },
    )


def run(path):
    m = evaluate()
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(m, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    with path.with_name("comparison.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(("comparison", "paper_target", "current", "difference", "scope"))
        w.writerow(
            (
                "fixed-phase fixed-column amplitude numerator",
                0,
                m["printed_codeword_relation"][
                    "fixed_phase_amplitude_difference_numerator"
                ],
                m["printed_codeword_relation"][
                    "fixed_phase_amplitude_difference_numerator"
                ],
                "two columns, denominator 8; exact integer arithmetic",
            )
        )
        w.writerow(
            (
                "Table3 plus Table1 single-error recoveries",
                16,
                m["recovery"]["table3_then_table1_success"],
                m["recovery"]["table3_then_table1_success"] - 16,
                "no error plus 15 Pauli errors",
            )
        )
        w.writerow(
            (
                "Eq73-order single-error recoveries",
                16,
                m["recovery"]["eq73_order_success"],
                m["recovery"]["eq73_order_success"] - 16,
                "same fixed errors and encoded states",
            )
        )
        w.writerow(
            (
                "existence of a shared resolving Clifford",
                1,
                int(m["failed_shared_conventions"] < 24),
                -int(m["failed_shared_conventions"] == 24),
                "all 24 proper signed Pauli-axis permutations",
            )
        )
    return m


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", required=True, type=Path)
    run(p.parse_args().output)
