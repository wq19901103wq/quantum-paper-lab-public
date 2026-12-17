"""Exhaustive BDSW bilateral-ancilla amplitude simulation (stdlib only)."""

import argparse
import csv
import json
from pathlib import Path

import bdsw_coherent as c
import bdsw_five as f
import bdsw_logical as logical
import bdsw_recovery as recovery

TOL = 1e-12


def distance(a, b):
    return max(abs(a[i][j] - b[i][j]) for i in range(2) for j in range(2))


def transpose_encode(v):
    # U1^T: reverse the gate list and transpose each gate. Ry^T changes its sign.
    for kind, q, *target in reversed(f.GATES):
        if kind == "Ry":
            r = 2**-0.5
            v = c.local(v, ((r, -r), (r, r)), q - 1)
        elif kind == "BXOR":
            mask, t = 1 << (5 - q), 1 << (5 - target[0])
            v = [v[i ^ (t if i & mask else 0)] for i in range(32)]
        # The unilateral Z is on Alice and is included in U1^T.
        elif kind == "Z":
            v = c.local(v, c.Z, q - 1)
    return v


def encode(a, bit):
    v = [0j] * 32
    v[(bit << 4) | a] = 1
    return transpose_encode(v)


def errors():
    yield "I", None, c.I
    for q in range(5):
        for name, op in (("X", c.X), ("Y", c.Y), ("Z", c.Z)):
            yield f"{name}{q + 1}", q, op


def pauli_label(label):
    return {"00": c.I, "01": c.X, "10": c.Z, "11": c.Y}[label]


def fidelity(ks, labels):
    # Apply each recovery before forming the channel, including zero branches.
    corrected = (
        c.mm(pauli_label(label), k) for k, label in zip(ks, labels, strict=True)
    )
    return logical.fe(corrected)


def evaluate():
    expected = {row["initial"]: int(row["measurement"], 2) for row in f.references()}
    table = {int(row["measurement"], 2): row["final"][:2] for row in f.references()}
    code = {a: [encode(a, bit) for bit in range(2)] for a in range(16)}
    rows = []
    worst_leak = worst_scalar = 0.0
    labels_by_b = [set() for _ in range(16)]
    unique_fail = 0
    for a in range(16):
        for ename, q, op in errors():
            columns = [v[:] if q is None else c.local(v, op, q) for v in code[a]]
            columns = [logical.bob(v) for v in columns]
            ks = []
            nonzero = []
            for b in range(16):
                k = logical.matrix(columns, b)
                ks.append(k)
                if max(abs(z) for row in k for z in row) > TOL:
                    nonzero.append(b)
            word = ["I"] * 5
            if q is not None:
                word[q] = ename[0]
            initial = "".join(map(str, recovery.word_bits(word)))
            chosen = a ^ expected[initial]
            unique_fail += nonzero != [chosen]
            leak = max(
                abs(z)
                for b, k in enumerate(ks)
                if b != chosen
                for row in k
                for z in row
            )
            worst_leak = max(worst_leak, leak)
            labels = [table[a ^ b] for b in range(16)]
            for b in nonzero:
                labels_by_b[b].add(labels[b])
            corrected = c.mm(pauli_label(labels[chosen]), ks[chosen])
            alpha = (corrected[0][0] + corrected[1][1]) / 2
            worst_scalar = max(worst_scalar, distance(corrected, c.scaled(c.I, alpha)))
            rows.append(
                dict(
                    ancilla=f"{a:04b}",
                    error=ename,
                    expected_b=f"{chosen:04b}",
                    nonzero_b=";".join(f"{x:04b}" for x in nonzero),
                    leakage=leak,
                    label=labels[chosen],
                    Fe_eq73=fidelity(ks, [z[::-1] for z in labels]),
                    Fe_unknown=fidelity(ks, [table[b] for b in range(16)]),
                    corrected_scalar=[alpha.real, alpha.imag],
                    corrected_matrix_error=distance(corrected, c.scaled(c.I, alpha)),
                    Fe=fidelity(ks, labels),
                )
            )
    # Compare fixed printed labels for a=0, without a column swap.
    paper = [[x / 8 for x in v] for v in recovery.paper_vectors()]
    printed_diff = max(
        abs(code[0][j][i] - paper[j][i]) for j in range(2) for i in range(32)
    )
    # Negative control: random secret a with b-only table cannot select a unique recovery label.
    # For each b, enumerate a and show conflicting a XOR b lookup labels.
    neg_conflicts = sum(len(tags) > 1 for tags in labels_by_b)
    min_fe = min(r["Fe"] for r in rows)
    max_delta = max(abs(r["Fe"] - 1) for r in rows)
    result = dict(
        source="quant-ph/9604024v2 Fig.16/Fig.18/Table 1/Table 3/Eq.73",
        tolerance=TOL,
        error_patterns=16,
        ancillas=16,
        readouts_per_case=16,
        cases=len(rows),
        expected_nonzero_branch_failures=unique_fail,
        maximum_other_branch_leakage=worst_leak,
        maximum_corrected_matrix_not_scalar_I=worst_scalar,
        minimum_entanglement_fidelity=min_fe,
        a0000_printed_codeword_max_difference=printed_diff,
        integer_counts_exact=unique_fail == 0,
        maximum_fidelity_error=max_delta,
        eq73_recovered=sum(abs(r["Fe_eq73"] - 1) <= TOL for r in rows),
        unknown_recovered=sum(abs(r["Fe_unknown"] - 1) <= TOL for r in rows),
        unknown_uniform_mean_Fe=sum(r["Fe_unknown"] for r in rows) / len(rows),
        negative_control="temporary unknown ancilla; direct b-only lookup",
        negative_control_conflicting_b_values=neg_conflicts,
        passed=unique_fail == 0
        and worst_leak <= TOL
        and worst_scalar <= TOL
        and max_delta <= TOL,
        rows=rows,
    )
    return result


def run(path):
    m = evaluate()
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(m, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    with path.with_name("comparison.csv").open(
        "w", newline="", encoding="utf-8"
    ) as stream:
        w = csv.writer(stream, lineterminator="\n")
        w.writerow(("metric", "paper_target", "actual", "difference"))
        for name, target, value in (
            ("unique_branch_failures", 0, m["expected_nonzero_branch_failures"]),
            ("other_branch_leakage", 0, m["maximum_other_branch_leakage"]),
            ("corrected_matrix_error", 0, m["maximum_corrected_matrix_not_scalar_I"]),
            ("entanglement_fidelity", 1, m["minimum_entanglement_fidelity"]),
            ("eq73_recovered", 256, m["eq73_recovered"]),
            (
                "a0000_printed_codeword_difference",
                0,
                m["a0000_printed_codeword_max_difference"],
            ),
        ):
            w.writerow((name, target, value, value - target))
    return m


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, required=True)
    result = run(p.parse_args().output)
    print(
        json.dumps({k: v for k, v in result.items() if k != "rows"}, ensure_ascii=False)
    )
