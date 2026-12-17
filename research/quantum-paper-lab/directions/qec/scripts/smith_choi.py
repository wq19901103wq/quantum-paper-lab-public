"""Smith–Smolin p.4 two-Pauli degradability matrix calculation."""

import argparse
import csv
import json
import math
from pathlib import Path

GRID = (0.1, 0.25, 0.49, 0.5, 0.51, 0.75, 0.9)
TOL = 1e-12
PRINTED = {
    "N": [
        ["1-t", 0, 0, "t"],
        [0, "1-3*t", "t", 0],
        [0, "t", "1-3*t", 0],
        ["t", 0, 0, "1-t"],
    ],
    "Nc": [
        ["t", 0, 0, 0, "t", "a", 0, "a", "u"],
        [0, "-t", "a", "t", 0, 0, "a", 0, 0],
        [0, "t", "a", "-t", 0, 0, "a", 0, 0],
        ["t", 0, 0, 0, "t", "-a", 0, "-a", "u"],
    ],
    "D": [
        ["t", 0, 0, 0, "t", "b", 0, "b", "u"],
        [0, "-g", "b", "g", 0, 0, "b", 0, 0],
        [0, "g", "-b", "g", 0, 0, "b", 0, 0],
        ["t", 0, 0, 0, "t", "-b", 0, "-b", "u"],
    ],
    "C": [
        ["t", 0, 0, 0, "-g", "b"],
        [0, "t", "b", "g", 0, 0],
        [0, "b", "u", "b", 0, 0],
        [0, "g", "b", "t", 0, 0],
        ["-g", 0, 0, 0, "t", "-b"],
        ["b", 0, 0, 0, "-b", "u"],
    ],
}


def solve(a, b, tol=1e-14):
    n = len(a)
    m = len(b[0])
    z = [list(map(float, a[i])) + list(map(float, b[i])) for i in range(n)]
    piv = []
    r = 0
    for c in range(n):
        if r == n:
            break
        q = max(range(r, n), key=lambda i: abs(z[i][c]))
        if abs(z[q][c]) <= tol:
            continue
        z[r], z[q] = z[q], z[r]
        v = z[r][c]
        z[r] = [x / v for x in z[r]]
        for i in range(n):
            if i != r:
                v = z[i][c]
                z[i] = [x - v * y for x, y in zip(z[i], z[r])]
        piv.append(c)
        r += 1
    if any(max(map(abs, row[:n])) <= tol and max(map(abs, row[n:])) > tol for row in z):
        raise ValueError("inconsistent")
    out = [[0.0] * m for _ in range(n)]
    for i, c in enumerate(piv):
        out[c] = z[i][n:]
    return out, len(piv)


def build(p):
    ks = []
    for mat, w in (
        ([[0, 1], [1, 0]], p / 2),
        ([[1, 0], [0, -1]], p / 2),
        ([[1, 0], [0, 1]], 1 - p),
    ):
        s = math.sqrt(w)
        ks.append([[s * x for x in row] for row in mat])
    nmap = [[0.0] * 4 for _ in range(4)]
    cmap = [[0.0] * 4 for _ in range(9)]
    for col in range(4):
        i, j = divmod(col, 2)
        for a, k in enumerate(ks):
            for b, l in enumerate(ks):
                cmap[3 * a + b][col] = sum(k[m][i] * l[m][j] for m in range(2))
        for r in range(2):
            for s in range(2):
                nmap[2 * r + s][col] = sum(k[r][i] * k[s][j] for k in ks)
    # N D = Nc, where D and Nc are 4x9 in the paper's printed convention.
    nc = [[cmap[col][row] for col in range(9)] for row in range(4)]
    nrow = [[nmap[col][row] for col in range(4)] for row in range(4)]
    try:
        d, rank = solve(nrow, nc)
    except ValueError:
        if p != 0.5:
            raise
        d = None
        rank = solve(nrow, [[0.0]] * 4)[1]
    nmap = nrow
    choi = (
        None
        if d is None
        else [
            [d[2 * i + j][3 * k + l] for j in range(2) for l in range(3)]
            for i in range(2)
            for k in range(3)
        ]
    )
    return nmap, nc, d, choi, rank


def value(x, p):
    if isinstance(x, (int, float)):
        return float(x)
    t = p / 2
    u = 1 - p
    a = math.sqrt(p * (1 - p) / 2)
    b = math.sqrt(p / (2 - 2 * p))
    g = 0.0 if p == 0.5 else p / (2 - 4 * p)
    return {
        "t": t,
        "-t": -t,
        "u": u,
        "a": a,
        "-a": -a,
        "b": b,
        "-b": -b,
        "g": g,
        "-g": -g,
        "1-t": 1 - t,
        "1-3*t": 1 - 3 * t,
    }[x]


def calculate():
    rows = []
    entries = []
    for p in GRID:
        n, nc, d, c, rank = build(p)
        mats = {"N": n, "Nc": nc, "D": d, "C": c}
        for name, m in mats.items():
            if m is None:
                continue
            for i, row in enumerate(m):
                for j, x in enumerate(row):
                    printed = value(PRINTED[name][i][j], p)
                    entries.append(
                        dict(
                            p=p,
                            matrix=name,
                            row=i,
                            column=j,
                            actual=x,
                            printed=printed,
                            difference=x - printed,
                        )
                    )
        block = None if c is None else [[c[i][j] for j in (0, 4)] for i in (0, 4)]
        eig = (
            None
            if block is None
            else (
                block[0][0]
                + block[1][1]
                - math.sqrt((block[0][0] - block[1][1]) ** 2 + 4 * block[0][1] ** 2)
            )
            / 2
        )

        def residual(matrix):
            return max(
                abs(sum(n[i][k] * matrix[k][j] for k in range(4)) - nc[i][j])
                for i in range(4)
                for j in range(9)
            )

        local_error = paper_error = None
        if d is not None:
            local_error = residual(d)
            paper_error = residual([[value(x, p) for x in row] for row in PRINTED["D"]])
        rows.append(
            dict(
                p=p,
                rank_N=rank,
                computed_residual=local_error,
                printed_residual=paper_error,
                N=n,
                Nc=nc,
                D=d,
                C=c,
                choi_negative_block_indices=[0, 4],
                choi_negative_block=block,
                choi_block_min_eigenvalue=eig,
            )
        )
    n, nc, _, _, _ = build(0.5)
    y = [0.0, -1.0, 1.0, 0.0]
    # Row-vector convention: Y=i*(|1><0|-|0><1|); record imaginary parts.
    ny = [sum(x * z for x, z in zip(col, y, strict=True)) for col in zip(*n)]
    ncy = [sum(x * z for x, z in zip(col, y, strict=True)) for col in zip(*nc)]
    witness = dict(
        input="Y",
        N_Y_imag=ny,
        Nc_Y_imag=ncy,
        N_Y_max_abs=max(map(abs, ny)),
        Nc_Y_max_abs=max(map(abs, ncy)),
        valid=max(map(abs, ny)) <= TOL and max(map(abs, ncy)) > TOL,
    )
    return dict(
        source="Smith–Smolin arXiv:quant-ph/0604107v2 p.4",
        model="p total; Kraus sqrt(p/2)X, sqrt(p/2)Z, sqrt(1-p)I",
        tolerance=TOL,
        grid=list(GRID),
        rows=rows,
        singular_witness=witness,
        printed_entry_comparisons=entries,
        scope="Only the stated page and channel.",
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", required=True, type=Path)
    o = ap.parse_args().output
    r = calculate()
    o.parent.mkdir(parents=True, exist_ok=True)
    summary = {
        name: max(
            abs(e["difference"])
            for e in r["printed_entry_comparisons"]
            if e["matrix"] == name
        )
        for name in PRINTED
    }
    r["maximum_difference"] = summary
    o.write_text(
        json.dumps(
            {k: v for k, v in r.items() if k != "printed_entry_comparisons"},
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    with o.with_name("comparison.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(
            f, fieldnames=list(r["printed_entry_comparisons"][0]), lineterminator="\n"
        )
        w.writeheader()
        w.writerows(r["printed_entry_comparisons"])
    print(
        json.dumps(
            {
                "points": len(r["rows"]),
                "entries": len(r["printed_entry_comparisons"]),
                "witness": r["singular_witness"],
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
