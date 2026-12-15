"""MEK actual encoded inputs, joint postselection, exact error enumeration."""

import argparse
import csv
import json
import math
from pathlib import Path
from mek_identities import B, G, R, code_basis

TOL = 1e-12
C, S = math.cos(math.pi / 8), math.sin(math.pi / 8)
HB = [[C, S], [S, -C]]
V = code_basis()
PAPER = {
    "accept": [1, -10, 58, -192, 400, -544, 480, -256, 64],
    "first": [0, 0, 9, -56, 160, -256, 240, -128, 32],
    "either": [0, 0, 13, -80, 228, -368, 352, -192, 48],
}


def gate(state, matrix, target, control=None):
    n = int(math.log2(len(state)))
    mask = 1 << (n - 1 - target)
    for low in range(len(state)):
        if low & mask or (control is not None and not low & (1 << (n - 1 - control))):
            continue
        high = low | mask
        a, b = state[low], state[high]
        state[low] = matrix[0][0] * a + matrix[0][1] * b
        state[high] = matrix[1][0] * a + matrix[1][1] * b


def run_block(label, error=0):
    logical = [C * C, C * S, S * C, S * S]
    for q in (0, 1):
        if error & (1 << q):
            gate(logical, G["Y"], q)
    encoded = [sum(row[j] * logical[j] for j in range(4)) for row in V]
    state = [R * z for z in encoded] * 2

    def ch(target, bit):
        gate(state, G["H"], target, 0)
        if error & (1 << bit):
            gate(state, G["Z"], 0)
            gate(state, G["Y"], target)
        if error & (1 << (bit + 1)):
            gate(state, G["Y"], target)

    ch(2, 2)
    ch(4, 4)
    if label == "fig4":
        # Transcription of bravyi_haah.mek_projection; wire names unchanged.
        columns = [
            [("H", 2), ("H", 3)],
            [("S", 2), ("Sd", 4)],
            [("Z", 4, 2)],
            [("Z", 2, 0)],
            [("Y", 3, 2)],
            [("H", 2)],
            [("Y", 3, 4)],
            [("Z", 4, 0)],
        ]
    elif label == "corrected_b3":
        columns = [col[:] for col in B[2]]
        columns[3] = [("Z", 2, 0)]
    else:
        columns = B[int(label[1:]) - 1]
    for column in columns:
        for name, target, *controls in column:
            gate(state, G[name], target, controls[0] if controls else None)
    ch(2, 6)
    ch(4, 8)
    plus = [(state[i] + state[i + 16]) * R for i in range(16)]
    ancilla = sum(abs(z) ** 2 for z in plus)
    # V V† is the simultaneous +1 stabilizer projector. V† also decodes.
    decoded = [sum(V[i][j].conjugate() * plus[i] for i in range(16)) for j in range(4)]
    accepted = sum(abs(z) ** 2 for z in decoded)
    hread = decoded[:]
    gate(hread, HB, 0)
    gate(hread, HB, 1)
    probs = [abs(z) ** 2 for z in hread]
    return dict(
        ancilla_plus=ancilla,
        accept=accepted,
        first=probs[2] + probs[3],
        second=probs[1] + probs[3],
        either=sum(probs[1:]),
    ), decoded


def evaluate(sums, n, p):
    raw = {
        key: sum(row[key] * p**w * (1 - p) ** (n - w) for w, row in enumerate(sums))
        for key in sums[0]
    }
    return {
        key: value if key in ("accept", "ancilla_plus") else value / raw["accept"]
        for key, value in raw.items()
    }


def enumerate_block(label, n):
    sums = [
        dict.fromkeys(("ancilla_plus", "accept", "first", "second", "either"), 0.0)
        for _ in range(n + 1)
    ]
    for error in range(1 << n):
        values, _ = run_block(label, error)
        for key, value in values.items():
            sums[error.bit_count()][key] += value
    return sums


def polynomial(coeffs, p):
    return sum(c * p**j for j, c in enumerate(coeffs))


def build():
    labels = ["fig4", "b1", "b2", "b3", "b4", "corrected_b3"]
    patterns = []
    for error in range(4):
        ref, refstate = run_block("fig4", error)
        for label in labels:
            values, state = run_block(label, error)
            denom = ref["accept"] * values["accept"]
            fidelity = (
                abs(sum(a.conjugate() * b for a, b in zip(refstate, state))) ** 2
                / denom
                if denom > TOL
                else None
            )
            patterns.append(
                dict(
                    label=label,
                    input_Y_mask=error,
                    **values,
                    conditional_fidelity_to_fig4=fidelity,
                )
            )
    rows, spectra = [], {}
    for n in (2, 10):
        for label in labels:
            # Only extend literal circuits with a matching ideal accepted output.
            ideal = next(
                r for r in patterns if r["label"] == label and r["input_Y_mask"] == 0
            )
            if n == 10 and (
                abs(ideal["accept"] - 1) > TOL
                or ideal["conditional_fidelity_to_fig4"] is None
                or abs(ideal["conditional_fidelity_to_fig4"] - 1) > TOL
            ):
                continue
            sums = enumerate_block(label, n)
            spectra[f"{label}_{n}"] = sums
            for p in (0, 0.001, 0.01, 0.05):
                values = evaluate(sums, n, p)
                for metric, value in values.items():
                    if metric == "ancilla_plus":
                        continue
                    baseline = evaluate(spectra.get(f"fig4_{n}", sums), n, p)[metric]
                    paper = None
                    if n == 10:
                        a = polynomial(PAPER["accept"], p)
                        paper = (
                            a
                            if metric == "accept"
                            else polynomial(
                                PAPER["first" if metric == "second" else metric], p
                            )
                            / a
                        )
                    rows.append(
                        dict(
                            label=label,
                            noise_inputs=n,
                            p=p,
                            metric=metric,
                            paper=paper,
                            value=value,
                            difference_from_paper=None
                            if paper is None
                            else value - paper,
                            fig4=baseline,
                            difference_from_fig4=value - baseline,
                        )
                    )
    return dict(
        source="https://arxiv.org/pdf/1204.4221v1",
        tolerance=TOL,
        patterns=patterns,
        weight_sums=spectra,
        rows=rows,
        ten_input_b3="not extended: ideal joint postselection does not match fig4",
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = build()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    summary = {k: v for k, v in result.items() if k != "rows"}
    summary["comparison_file"] = "comparison.csv"
    summary["max_paper_difference"] = max(
        abs(r["difference_from_paper"])
        for r in result["rows"]
        if r["difference_from_paper"] is not None
    )
    args.output.write_text(
        json.dumps(summary, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    )
    with args.output.with_name("comparison.csv").open("w", newline="") as f:
        writer = csv.DictWriter(
            f, fieldnames=list(result["rows"][0]), lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(result["rows"])


if __name__ == "__main__":
    main()
