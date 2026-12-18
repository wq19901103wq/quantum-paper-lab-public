#!/usr/bin/env python3
"""Finite-block complex-amplitude simulation of BDSW Figs. 10 and 11."""

import argparse
import csv
import itertools
import json
import math
from pathlib import Path

SQRT2 = math.sqrt(2.0)
TOL = 1e-12
# EPP30.tex order: phase bit then amplitude bit; computational basis is |A,B>.
BELL = {
    (0, 0): (1, 0, 0, 1),  # Phi+
    (0, 1): (0, 1, 1, 0),  # Psi+
    (1, 0): (1, 0, 0, -1),  # Phi-
    (1, 1): (0, 1, -1, 0),  # Psi- (overall sign immaterial)
}
BELL = {k: tuple(complex(x) / SQRT2 for x in v) for k, v in BELL.items()}


def kron(a, b):
    return tuple(x * y for x in a for y in b)


PAULI = {
    "x": ((0, 1), (1, 0)),
    "y": ((0, -1j), (1j, 0)),
}


def rotation(axis):
    single = tuple(
        tuple(((1 if i == j else 0) + 1j * PAULI[axis][i][j]) / SQRT2 for j in range(2))
        for i in range(2)
    )
    return tuple(
        tuple(single[i // 2][j // 2] * single[i % 2][j % 2] for j in range(4))
        for i in range(4)
    )


BX, BY = rotation("x"), rotation("y")
SX = ((0, 1), (1, 0))


def apply_gate(state, nqubits, q1, q2, gate):
    """Apply a 4x4 gate; q0 is the most significant computational bit."""
    out = [0j] * len(state)
    for base in range(len(state)):
        if (base >> (nqubits - 1 - q1)) & 1 or (base >> (nqubits - 1 - q2)) & 1:
            continue
        indices = (
            base,
            base | (1 << (nqubits - 1 - q2)),
            base | (1 << (nqubits - 1 - q1)),
            base | (1 << (nqubits - 1 - q1)) | (1 << (nqubits - 1 - q2)),
        )
        values = [state[i] for i in indices]
        for r, idx in enumerate(indices):
            out[idx] = sum(gate[r][c] * values[c] for c in range(4))
    return out


def apply_single(state, nqubits, q, gate):
    out = [0j] * len(state)
    bit = 1 << (nqubits - 1 - q)
    for i in range(len(state)):
        if i & bit:
            continue
        a, b = state[i], state[i | bit]
        out[i] = gate[0][0] * a + gate[0][1] * b
        out[i | bit] = gate[1][0] * a + gate[1][1] * b
    return out


def cnot(state, nqubits, control, target):
    out = [0j] * len(state)
    cb, tb = 1 << (nqubits - 1 - control), 1 << (nqubits - 1 - target)
    for i, amp in enumerate(state):
        out[i ^ tb if i & cb else i] = amp
    return out


def product_state(labels):
    state = [1 + 0j]
    for label in labels:
        state = list(kron(state, BELL[label]))
    return state


def bits_of(value, n=4):
    return tuple((value >> (2 * (n - 1 - i))) & 3 for i in range(n))


def unpack(label):
    return (label >> 1, label & 1)


def transformed(labels, mask):
    """Apply the paper's pairwise preprocessing and return target index."""
    dest = next(i for i, m in enumerate(mask) if m != 0)
    out = list(labels)
    for i, m in enumerate(mask):
        if m == 2:  # 10: By exchanges phase/amplitude
            p, a = out[i]
            out[i] = (a, p)
        elif m == 3:  # 11: Bx then unilateral sigma_x
            p, a = out[i]
            out[i] = (p, a ^ p)
    return out, dest


def run_hash_circuit(labels, mask):
    state = product_state(labels)
    n = 8
    dest = next(i for i, m in enumerate(mask) if m)
    for i, m in enumerate(mask):
        if m == 2:
            state = apply_gate(state, n, 2 * i, 2 * i + 1, BY)
        elif m == 3:
            state = apply_gate(state, n, 2 * i, 2 * i + 1, BX)
            state = apply_single(state, n, 2 * i, SX)
    for i, m in enumerate(mask):
        if m and i != dest:
            state = cnot(state, n, 2 * i, 2 * dest)
            state = cnot(state, n, 2 * i + 1, 2 * dest + 1)
    return measure_pair(state, n, dest)


def measure_pair(state, n, pair):
    branches = {}
    positions = (2 * pair, 2 * pair + 1)
    for za in (0, 1):
        for zb in (0, 1):
            remaining = [0j] * (1 << (n - 2))
            for idx, amp in enumerate(state):
                if (
                    (idx >> (n - 1 - positions[0])) & 1,
                    (idx >> (n - 1 - positions[1])) & 1,
                ) != (za, zb):
                    continue
                compact = 0
                for q in range(n):
                    if q in positions:
                        continue
                    compact = (compact << 1) | ((idx >> (n - 1 - q)) & 1)
                remaining[compact] = amp
            prob = sum(abs(x) ** 2 for x in remaining)
            if prob > TOL * TOL:
                norm = math.sqrt(prob)
                remaining = [x / norm for x in remaining]
            branches[f"{za}{zb}"] = {"probability": prob, "state": remaining}
    return branches


def pure_target_circuit(labels, mask):
    state = product_state(tuple(labels) + ((0, 0),))
    n, target = 10, 4
    for i, m in enumerate(mask):
        if m == 2:
            state = apply_gate(state, n, 2 * i, 2 * i + 1, BY)
        elif m == 3:
            state = apply_gate(state, n, 2 * i, 2 * i + 1, BX)
            state = apply_single(state, n, 2 * i, SX)
    for i, m in enumerate(mask):
        if m:
            state = cnot(state, n, 2 * i, 2 * target)
            state = cnot(state, n, 2 * i + 1, 2 * target + 1)
    branches = measure_pair(state, n, target)
    # Undo pre-rotations on measured source pairs after obtaining the outcome.
    for b in branches.values():
        if b["probability"] <= TOL * TOL:
            continue
        st = b["state"]
        for i in reversed(range(4)):
            if mask[i] == 2:
                st = apply_gate(
                    st,
                    8,
                    2 * i,
                    2 * i + 1,
                    tuple(tuple(x.conjugate() for x in row) for row in zip(*BY)),
                )
            elif mask[i] == 3:
                invx = SX
                st = apply_single(st, 8, 2 * i, invx)
                st = apply_gate(
                    st,
                    8,
                    2 * i,
                    2 * i + 1,
                    tuple(tuple(x.conjugate() for x in row) for row in zip(*BX)),
                )
        b["state"] = st
    return branches


def overlap_label(state, index, n_pairs):
    # Test whether each pair is a Bell state, allowing the known circuit's global phase.
    labels, residual = [], list(state)
    # Full 3-pair vector compared against all 4^3 Bell products.
    for candidate in itertools.product(BELL, repeat=n_pairs):
        ref = product_state(candidate)
        amp = sum(a.conjugate() * b for a, b in zip(ref, residual))
        err = max((abs(a - amp * b) for a, b in zip(residual, ref)), default=0.0)
        if err < 1e-10:
            return [f"{p}{a}" for p, a in candidate], abs(amp) ** 2
    return None, None


def sparse_amplitudes(state, cutoff=1e-14):
    """Keep basis index and both real/imaginary parts, including back-action phase."""
    return [
        [i, float(z.real), float(z.imag)]
        for i, z in enumerate(state)
        if abs(z) > cutoff
    ]


def enumerate_results():
    mask = (0, 3, 1, 2)  # 00,11,01,10 in Fig. 10
    hash_rows, breeding_rows, mask_counts = [], [], {}
    for mcode in range(1, 4**4):
        m = bits_of(mcode)
        mask_counts[mcode] = 0
        for xcode in range(256):
            x = tuple(unpack(v) for v in bits_of(xcode))
            exp, dest = transformed(x, m)
            parity = 0
            for v, sub in zip(x, m):
                p, a = v
                if sub == 1:
                    parity ^= a
                elif sub == 2:
                    parity ^= p
                elif sub == 3:
                    parity ^= p ^ a
            # Boolean map for every nonempty subset, independently computed from GF(2).
            mask_counts[mcode] += parity
            if parity != (mcode & xcode).bit_count() % 2:
                raise AssertionError("dot")
            target_phase, target_amp = exp[dest]
            for i, sub in enumerate(m):
                if sub and i != dest:
                    ph, a = exp[i]
                    exp[i] = (ph ^ target_phase, a)
                    target_amp ^= a
            if target_amp != parity:
                raise AssertionError("BXOR")
            del exp[dest]
            if m != mask:
                continue
            branches = run_hash_circuit(x, m)
            one = sum(branches[b]["probability"] for b in ("01", "10"))
            zero = sum(branches[b]["probability"] for b in ("00", "11"))
            allowed = parity == 1
            rem, selected_branch, conditional = None, None, None
            for branch_name, b in branches.items():
                if b["probability"] > TOL * TOL:
                    rem, _ = overlap_label(b["state"], 0, 3)
                    selected_branch, conditional = (
                        branch_name,
                        sparse_amplitudes(b["state"]),
                    )
                    break
            if rem != [f"{p}{a}" for p, a in exp]:
                raise AssertionError("source back action")
            if abs(one - parity) > TOL or abs(zero + one - 1) > TOL:
                raise AssertionError("measurement")
            hash_rows.append(
                {
                    "x": [f"{p}{a}" for p, a in x],
                    "gf2_dot": parity,
                    "simulated_probability_result_1": one,
                    "simulated_probability_result_0": zero,
                    "allowed_by_result_1": allowed,
                    "selected_measurement_branch": selected_branch,
                    "remaining_bell_labels": rem,
                    "conditional_state_amplitudes_index_re_im": conditional,
                }
            )
            breeding = pure_target_circuit(x, m)
            bp1 = sum(breeding[b]["probability"] for b in ("01", "10"))
            bp0 = sum(breeding[b]["probability"] for b in ("00", "11"))
            restored, fidelity, selected_branch, conditional = None, None, None, None
            for branch_name, b in breeding.items():
                if b["probability"] > TOL * TOL:
                    restored, fidelity = overlap_label(b["state"], 0, 4)
                    selected_branch, conditional = (
                        branch_name,
                        sparse_amplitudes(b["state"]),
                    )
                    break
            if abs(bp1 - parity) > TOL or abs(bp0 + bp1 - 1) > TOL:
                raise AssertionError("pure ancilla")
            breeding_rows.append(
                {
                    "x": [f"{p}{a}" for p, a in x],
                    "gf2_dot": parity,
                    "simulated_probability_result_1": bp1,
                    "simulated_probability_result_0": bp0,
                    "selected_measurement_branch": selected_branch,
                    "restored_bell_labels": restored,
                    "restored_fidelity": fidelity,
                    "restored_state_amplitudes_index_re_im": conditional,
                }
            )
    mismatch = sum(
        r["allowed_by_result_1"] != (r["simulated_probability_result_1"] > 0.5)
        for r in hash_rows
    )
    figcaption_example = ["00", "11", "00", "00"]

    def example(labels):
        r = next(r for r in hash_rows if r["x"] == labels)
        return dict(
            x=labels,
            dot=r["gf2_dot"],
            result1_allowed=r["simulated_probability_result_1"] > 0.5,
        )

    ones = set(mask_counts.values())
    if len(ones) != 1:
        raise AssertionError("unbalanced")
    return {
        "fig10_mask": ["00", "11", "01", "10"],
        "gf2_subset_parity_all_nonempty_masks": {
            "candidate_strings": 256,
            "nonempty_masks": 255,
            "evaluations": len(mask_counts) * 256,
            "each_mask_outcome_1": ones.pop(),
            "distinct_strings_per_mask": 256,
            "mask_convention": "bitwise subset masks 00,01,10,11; nonempty mask means at least one selected bit",
        },
        "fig10_amplitude_simulation": {
            "cases": len(hash_rows),
            "simulator_dot_mismatches": mismatch,
            "result1_probability_min": min(
                r["simulated_probability_result_1"] for r in hash_rows
            ),
            "result1_probability_max": max(
                r["simulated_probability_result_1"] for r in hash_rows
            ),
            "rows": hash_rows,
        },
        "caption_claim": {
            "excluded_example": example(["00"] * 4),
            "allowed_example": example(figcaption_example),
            "consistent_with_stated_GF2_definition": example(figcaption_example)[
                "result1_allowed"
            ]
            and not example(["00"] * 4)["result1_allowed"],
            "reason": "the stated ordinary GF(2) dot product is 0 for x=00,11,00,00, so the specified circuit produces result 0; the caption names it as allowed after result 1. The example conflicts with the parity definition and the simulated circuit.",
        },
        "fig11_breeding": {
            "cases": len(breeding_rows),
            "candidate_counts_by_deterministic_result": {
                "result_1": sum(
                    r["simulated_probability_result_1"] > 0.5 for r in breeding_rows
                ),
                "result_0": sum(
                    r["simulated_probability_result_1"] < 0.5 for r in breeding_rows
                ),
            },
            "exact_restoration_count": sum(
                r["restored_fidelity"] is not None
                and abs(r["restored_fidelity"] - 1) <= TOL
                and r["restored_bell_labels"] == r["x"]
                for r in breeding_rows
            ),
            "rows": breeding_rows,
        },
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--output", required=True, type=Path)
    args = p.parse_args()
    data = enumerate_results()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(data, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    rows = []
    for section in ("fig10_amplitude_simulation", "fig11_breeding"):
        for r in data[section]["rows"]:
            rows.append(
                {
                    "figure": 10 if section.startswith("fig10") else 11,
                    "x": ",".join(r["x"]),
                    "gf2_dot": r["gf2_dot"],
                    "result1_probability": r["simulated_probability_result_1"],
                    "result0_probability": r["simulated_probability_result_0"],
                    "restored_bell_labels": ",".join(
                        "".join(map(str, pair))
                        for pair in (
                            r.get("restored_bell_labels")
                            or r.get("remaining_bell_labels")
                            or []
                        )
                    ),
                    "restored_fidelity": r.get("restored_fidelity", ""),
                }
            )
    with (args.output.parent / "comparison.csv").open(
        "w", newline="", encoding="utf-8"
    ) as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(
        json.dumps(
            {
                k: (
                    v
                    if not isinstance(v, dict)
                    else {a: b for a, b in v.items() if a != "rows"}
                )
                for k, v in data.items()
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
