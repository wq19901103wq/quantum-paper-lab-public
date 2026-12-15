"""Fixed printed BDSW inputs through Fig18; standard library only."""

import argparse
import csv
import json
from pathlib import Path
import bdsw_coherent as c
import bdsw_recovery as r
import bdsw_five as f

TOL = 1e-12


def bob(v):
    for kind, q, *target in f.GATES:
        if kind == "Ry":
            v = c.local(v, ((2**-0.5, 2**-0.5), (-(2**-0.5), 2**-0.5)), q - 1)
        elif kind == "BXOR":
            mask, t = 1 << (5 - q), 1 << (5 - target[0])
            v = [v[i ^ (t if i & mask else 0)] for i in range(32)]
        # Unilateral Z belongs to Alice, hence absent on Bob.
    return v


def matrix(columns, s):
    return tuple(tuple(columns[j][16 * i + s] for j in range(2)) for i in range(2))


def distance(a, b):
    return max(abs(a[i][j] - b[i][j]) for i in range(2) for j in range(2))


def pack(a):
    return [
        [[round(complex(z).real, 15), round(complex(z).imag, 15)] for z in row]
        for row in a
    ]


def channel_error(ks):
    return max(
        abs(
            sum(k[a][i] * complex(k[b][j]).conjugate() for k in ks)
            - (a == i and b == j)
        )
        for a in range(2)
        for b in range(2)
        for i in range(2)
        for j in range(2)
    )


def fe(ks):
    return sum(abs(k[0][0] + k[1][1]) ** 2 for k in ks) / 4


def branches():
    table = {int(x["measurement"], 2): x["final"][:2] for x in f.references()}
    paulis = {"00": c.I, "01": c.X, "10": c.Z, "11": c.Y}
    code = [[x / 8 for x in v] for v in r.paper_vectors()]
    errors = [("I", None, c.I)] + [
        (name + str(q + 1), q, p)
        for q in range(5)
        for name, p in (("X", c.X), ("Y", c.Y), ("Z", c.Z))
    ]
    result = []
    for name, q, p in errors:
        cols = [bob(v[:] if q is None else c.local(v, p, q)) for v in code]
        result.append(
            (name, [c.mm(paulis[table[s]], matrix(cols, s)) for s in range(16)])
        )
    return result


def evaluate():
    data = branches()
    k0 = next(k for k in data[0][1] if sum(abs(z) ** 2 for row in k for z in row) > TOL)
    # Inverse of the no-error unitary, fixed once. No per-error fit.
    correction = c.dag(k0)
    rows = []
    raw_error = fixed_error = common_error = zero_max = 0
    cross_max = 0
    fixed = []
    for name, ks in data:
        corrected = [c.mm(correction, k) for k in ks]
        fixed.append(corrected)
        raw_error = max(raw_error, channel_error(ks))
        fixed_error = max(fixed_error, channel_error(corrected))
        nonzero = 0
        for s, (k, h) in enumerate(zip(ks, corrected)):
            prob = sum(abs(z) ** 2 for row in k for z in row) / 2
            if prob <= TOL:
                zero_max = max(zero_max, max(abs(z) for row in k for z in row))
                continue
            nonzero += 1
            alpha = (h[0][0] + h[1][1]) / 2
            common_error = max(common_error, distance(h, c.scaled(c.I, alpha)))
            rows.append(
                dict(
                    error=name,
                    measurement=f"{s:04b}",
                    probability=prob,
                    residual=pack(k),
                    phase=[alpha.real, alpha.imag],
                    Fe=fe(ks),
                    corrected_Fe=fe(corrected),
                )
            )
        assert nonzero == 1
    # Trace measurement register of every coherent error cross term.
    for a in range(16):
        for b in range(16):
            for i in range(2):
                for j in range(2):
                    for x in range(2):
                        for y in range(2):
                            out = sum(
                                fixed[a][s][x][i]
                                * complex(fixed[b][s][y][j]).conjugate()
                                for s in range(16)
                            )
                            cross_max = max(
                                cross_max, abs(out - ((a == b) and x == i and y == j))
                            )
    paper = [[x / 8 for x in v] for v in r.paper_vectors()]
    actual = [[x / 8 for x in v] for v in r.circuit_vectors()]
    overlap = tuple(
        tuple(c.inner(paper[i], actual[j]) for j in range(2)) for i in range(2)
    )
    amplitude = max(
        abs(paper[j][i] - actual[j][i]) for j in range(2) for i in range(32)
    )
    m = dict(
        tolerance=TOL,
        errors=16,
        branches=256,
        nonzero_branches=len(rows),
        zero_branches=256 - len(rows),
        zero_branch_max=zero_max,
        printed_overlap=pack(overlap),
        fixed_label_amplitude_error=amplitude,
        uncorrected_channel_error=raw_error,
        uncorrected_Fe_min=min(x["Fe"] for x in rows),
        fixed_correction=pack(correction),
        common_residual_error=common_error,
        corrected_channel_error=fixed_error,
        corrected_Fe_min=min(x["corrected_Fe"] for x in rows),
        coherent_cross_checks=1024,
        coherent_cross_error=cross_max,
        original_fixed_labels_passed=amplitude <= TOL and raw_error <= TOL,
        supplemental_fixed_correction_passed=max(
            common_error, fixed_error, cross_max, zero_max
        )
        <= TOL,
        rows=rows,
    )
    return m


def run(output):
    m = evaluate()
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(m, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    comparisons = [
        ("printed_amplitude", 0, m["fixed_label_amplitude_error"]),
        ("raw_channel_residual", 0, m["uncorrected_channel_error"]),
        ("raw_Fe", 1, m["uncorrected_Fe_min"]),
        ("supplemental_corrected_channel", 0, m["corrected_channel_error"]),
        ("supplemental_corrected_Fe", 1, m["corrected_Fe_min"]),
        ("supplemental_coherent_cross", 0, m["coherent_cross_error"]),
    ]
    with output.with_name("comparison.csv").open(
        "w", newline="", encoding="utf-8"
    ) as stream:
        w = csv.writer(stream, lineterminator="\n")
        w.writerow(("metric", "paper_target", "actual", "difference"))
        w.writerows(
            (name, goal, value, value - goal) for name, goal, value in comparisons
        )
    return m


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, required=True)
    m = run(p.parse_args().output)
    print(json.dumps({k: v for k, v in m.items() if k != "rows"}))
