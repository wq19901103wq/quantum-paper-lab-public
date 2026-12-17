"""Full measure-prepare channel and Fern CSS row-map diagnostics (stdlib only)."""

import argparse, csv, json, math
from pathlib import Path

EPSILONS = (0.001, 0.03, 0.05, 0.074, 0.075, 0.3)
TOL = 1e-12


def g(a, b, c, d):
    return (
        7 * a**3 - 3 * a**7 - 21 * a**3 * (b**4 + c**4 + d**4)
    ) / 4 + 63 * a * b * b * c * c * d * d / 2


def step(row):
    a, b, c, d = row
    return g(a, b, c, d), g(b, c, d, a), -g(c, d, a, b), g(d, a, b, c)


def eigenvalues_hermitian(h):
    """Hermitian Jacobi via its real symmetric 2n-dimensional representation."""
    n = len(h)
    m = [[0.0] * (2 * n) for _ in range(2 * n)]
    for i in range(n):
        for j in range(n):
            z = h[i][j]
            m[i][j] = z.real
            m[i][j + n] = -z.imag
            m[i + n][j] = z.imag
            m[i + n][j + n] = z.real
    for _ in range(100 * (2 * n) ** 2):
        p, q = max(
            ((i, j) for i in range(2 * n) for j in range(i + 1, 2 * n)),
            key=lambda ij: abs(m[ij[0]][ij[1]]),
        )
        if abs(m[p][q]) < 1e-16:
            break
        tau = (m[q][q] - m[p][p]) / (2 * m[p][q])
        t = (
            math.copysign(1, tau) / (abs(tau) + math.sqrt(1 + tau * tau))
            if tau
            else 1.0
        )
        c = 1 / math.sqrt(1 + t * t)
        s = t * c
        ap, aq, off = m[p][p], m[q][q], m[p][q]
        m[p][p] = ap - t * off
        m[q][q] = aq + t * off
        m[p][q] = m[q][p] = 0.0
        for k in range(2 * n):
            if k in (p, q):
                continue
            x, y = m[k][p], m[k][q]
            m[k][p] = m[p][k] = c * x - s * y
            m[k][q] = m[q][k] = s * x + c * y
    vals = sorted(m[i][i] for i in range(2 * n))
    return [(vals[2 * i] + vals[2 * i + 1]) / 2 for i in range(n)]


def channel(eps, xc):
    a = xc + 7 * eps**4
    b = c = d = eps
    I = [[1, 0], [0, 1]]
    X = [[0, 1], [1, 0]]
    Y = [[0, -1j], [1j, 0]]
    Z = [[1, 0], [0, -1]]
    terms = [(I, I, 1), (X, I, a), (X, X, b), (X, Y, -c), (X, Z, d)]
    j = [[0j] * 4 for _ in range(4)]
    for u, v, w in terms:
        for r in range(2):
            for s in range(2):
                for t in range(2):
                    for z in range(2):
                        j[2 * r + t][2 * s + z] += w * u[r][s] * v[t][z] / 4
    eig = eigenvalues_hermitian(j)
    phi = [1 / math.sqrt(2), 0, 0, 1 / math.sqrt(2)]
    fe = sum((phi[r] * j[r][s] * phi[s]).real for r in range(4) for s in range(4))
    return (a, b, c, d), eig[0], (2 * fe + 1) / 3, fe


def run():
    xc = math.sqrt((math.sqrt(57) - 3) / 6)
    out = []
    for eps in EPSILONS:
        row, mineig, favg, fe = channel(eps, xc)
        feasible = abs(row[0]) + math.sqrt(sum(v * v for v in row[1:])) <= 1 + 1e-15
        initial = [
            (1.0, 0.0, 0.0, 0.0),
            row,
            (0.0, 0.0, 0.0, 0.0),
            (0.0, 0.0, 0.0, 0.0),
        ]
        cur = initial
        first = None
        zeros = 0.0
        for level in range(1, 121):
            # Trace preservation fixes the identity-output row; the paper's
            # four-component recursion is applied to the three Pauli rows.
            cur = [cur[0]] + [step(r) for r in cur[1:]]
            zeros = max(zeros, max(abs(v) for r in cur[2:] for v in r))
            if (
                first is None
                and max(abs(x - y) for x, y in zip(cur[1], (1.0, 0.0, 0.0, 0.0))) <= TOL
            ):
                first = level
        err = max(abs(x - y) for x, y in zip(cur[1], (1.0, 0.0, 0.0, 0.0)))
        out.append(
            {
                "epsilon": eps,
                "initial_row": list(row),
                "single_row_feasible": feasible,
                "choi_min_eigenvalue": mineig,
                "average_identity_fidelity": favg,
                "entanglement_fidelity": fe,
                "initial_ptm": [list(r) for r in initial],
                "levels_120": {
                    "average_identity_fidelity": 0.5
                    + sum(cur[j][j] for j in (1, 2, 3)) / 6,
                    "rows": [list(r) for r in cur],
                    "target_row_error": err,
                    "non_target_rows_max_abs": zeros,
                    "target_row_first_hit": first,
                    "target_row_converged": first is not None,
                    "other_rows_preserve_zero": zeros <= TOL,
                },
            }
        )
    return {
        "source": {
            "paper": "Fern et al., arXiv:quant-ph/0409084v2, pp.9-10",
            "local_prior": "FERN_ROW_COMPARISON.md; results/fern-row-20261217/metrics.json",
        },
        "model": {
            "povm": "E±=(I±A)/2, A=aI+bX+cY+dZ",
            "preparation": "|±X><±X|",
            "bloch_row": "[a,b,c,d]=[xc+7ε⁴,ε,ε,ε]",
            "ptm_rows": "identity-output row [1,0,0,0]; X-output row [a,b,c,d]; Y/Z-output rows zero",
            "choi": "J=1/4[I⊗I+a X⊗I+b X⊗X-c X⊗Y+d X⊗Z]",
            "xc": xc,
        },
        "paper_targets": {
            "target_row": [1, 0, 0, 0],
            "reference": "p.10 left column",
            "tolerance": TOL,
        },
        "budget": {
            "iterations": 120,
            "deterministic": True,
            "training": False,
            "sampling": False,
        },
        "paper_reproduced": False,
        "diagnostic_only": True,
        "cases": out,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", required=True)
    args = ap.parse_args()
    data = run()
    target = Path(args.output)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf8"
    )
    fields = [
        "epsilon",
        "single_row_feasible",
        "choi_min_eigenvalue",
        "average_identity_fidelity",
        "target_row_first_hit",
        "target_row_error",
        "other_rows_preserve_zero",
        "paper_target",
        "difference_max_abs",
    ]
    with target.with_name("comparison.csv").open(
        "w", newline="", encoding="utf8"
    ) as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for c in data["cases"]:
            lv = c["levels_120"]
            writer.writerow(
                {
                    "epsilon": c["epsilon"],
                    "single_row_feasible": c["single_row_feasible"],
                    "choi_min_eigenvalue": c["choi_min_eigenvalue"],
                    "average_identity_fidelity": c["average_identity_fidelity"],
                    "target_row_first_hit": lv["target_row_first_hit"],
                    "target_row_error": lv["target_row_error"],
                    "other_rows_preserve_zero": lv["other_rows_preserve_zero"],
                    "paper_target": "[1,0,0,0]",
                    "difference_max_abs": lv["target_row_error"],
                }
            )


if __name__ == "__main__":
    main()
