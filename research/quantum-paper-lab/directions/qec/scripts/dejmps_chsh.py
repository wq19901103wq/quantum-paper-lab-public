"""Check Deutsch et al. quant-ph/9604039v1 p.9 Eq (11) and CHSH claim. Pure stdlib."""

import argparse, csv, json, math
from pathlib import Path

TOL = 1e-10
ROUNDS = 10
GRID = [round(0.5 + 0.05 * i, 2) for i in range(11)]
SQ2 = math.sqrt(2.0)
S = 1 / SQ2
A_STAR = (1 + 3 / SQ2) / 4


def eye(n):
    return [[1 + 0j if i == j else 0j for j in range(n)] for i in range(n)]


def add(a, b, z=1.0):
    return [[x + z * y for x, y in zip(r, q)] for r, q in zip(a, b)]


def scale(a, z):
    return [[z * x for x in r] for r in a]


def mm(a, b):
    return [
        [sum(a[i][t] * b[t][j] for t in range(len(b))) for j in range(len(b[0]))]
        for i in range(len(a))
    ]


def dag(a):
    return [[a[j][i].conjugate() for j in range(len(a))] for i in range(len(a[0]))]


def kron(a, b):
    nb, mb = len(b), len(b[0])
    return [
        [a[i // nb][j // mb] * b[i % nb][j % mb] for j in range(len(a[0]) * mb)]
        for i in range(len(a) * nb)
    ]


def trace(a):
    return sum(a[i][i] for i in range(len(a)))


def apply_u(u, r):
    return mm(mm(u, r), dag(u))


def expect(r, o):
    return sum(r[j][i] * o[i][j] for i in range(len(r)) for j in range(len(r)))


def ketbra(v):
    return [[v[i] * v[j].conjugate() for j in range(len(v))] for i in range(len(v))]


def matvec(a, v):
    return [sum(a[i][j] * v[j] for j in range(len(v))) for i in range(len(a))]


def jacobi_eigh(a, tol=1e-15, sweeps=60):
    n = len(a)
    m = [r[:] for r in a]
    v = [[1.0 if i == j else 0.0 for j in range(n)] for i in range(n)]
    for _ in range(sweeps):
        if sum(m[i][j] ** 2 for i in range(n) for j in range(i + 1, n)) <= tol * tol:
            break
        for p in range(n - 1):
            for q in range(p + 1, n):
                apq = m[p][q]
                if abs(apq) <= 1e-18:
                    continue
                tau = (m[q][q] - m[p][p]) / (2 * apq)
                t = (1.0 if tau >= 0 else -1.0) / (abs(tau) + math.sqrt(1 + tau * tau))
                c = 1 / math.sqrt(1 + t * t)
                s = t * c
                for k in range(n):
                    if k not in (p, q):
                        x, y = m[k][p], m[k][q]
                        m[k][p] = m[p][k] = c * x - s * y
                        m[k][q] = m[q][k] = s * x + c * y
                m[p][p] -= t * apq
                m[q][q] += t * apq
                m[p][q] = m[q][p] = 0.0
                for k in range(n):
                    x, y = v[k][p], v[k][q]
                    v[k][p] = c * x - s * y
                    v[k][q] = s * x + c * y
    o = sorted(range(n), key=lambda i: m[i][i], reverse=True)
    return [m[i][i] for i in o], [[v[k][i] for i in o] for k in range(n)]


I2, I4 = eye(2), eye(4)
SC = complex(S)
X = [[0j, 1 + 0j], [1 + 0j, 0j]]
Y = [[0j, -1j], [1j, 0j]]
Z = [[1 + 0j, 0j], [0j, -1 + 0j]]
PAULI = (X, Y, Z)
PHI = [SC, 0j, 0j, SC]
BELL = [PHI, [0j, SC, -SC, 0j], [0j, SC, SC, 0j], [SC, 0j, 0j, -SC]]
RX = [[SC, complex(0, -S)], [complex(0, -S), SC]]
OPPOSITE = kron(RX, dag(RX))
# Local W maps Phi+ to equal-modulus Bell coefficients; all fixed-Bell overlaps 1/4.
W = [[SC, complex(0, -S)], [SC, complex(0, S)]]
TO_COH = kron(W, I2)
TO_PHI = kron(dag(W), I2)
CHI = [PHI] + [[1j * z for z in matvec(kron(p, I2), PHI)] for p in PAULI]


def werner(a):
    r = (1 - a) / 3.0
    return add(scale(I4, r), ketbra(PHI), a - r)


def coherent(a):
    return apply_u(TO_COH, werner(a))


def bell_pops(r):
    return [expect(r, ketbra(b)).real for b in BELL]


def max_chsh(r):
    t = [[expect(r, kron(PAULI[i], PAULI[j])).real for j in range(3)] for i in range(3)]
    c = [[sum(t[k][i] * t[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
    ev, _ = jacobi_eigh(c)
    v = sorted((max(0.0, x) for x in ev), reverse=True)
    return 2 * math.sqrt(v[0] + v[1])


def fef(r):
    # MES=(U x I)|Phi+>, U=q0 I+i(q1 X+q2 Y+q3 Z); F=max q^T S q=lambda_max(S).
    rc = [matvec(r, v) for v in CHI]
    s = [[0.0] * 4 for _ in range(4)]
    for k in range(4):
        for l in range(k, 4):
            val = sum(CHI[k][i].conjugate() * rc[l][i] for i in range(4)).real
            s[k][l] = s[l][k] = val
    ev, vec = jacobi_eigh(s)
    q = [vec[i][0] for i in range(4)]
    u = [[q[0] + 1j * q[3], 1j * q[1] + q[2]], [1j * q[1] - q[2], q[0] - 1j * q[3]]]
    psi = matvec(kron(u, I2), PHI)
    wit = expect(r, ketbra(psi)).real
    return ev[0], wit, abs(ev[0] - wit), q


def purify(c, t):
    joint = kron(apply_u(OPPOSITE, c), apply_u(OPPOSITE, t))
    out = [[0j] * 16 for _ in range(16)]
    for i in range(16):
        for j in range(16):
            out[i ^ (i >> 2)][j ^ (j >> 2)] = joint[i][j]
    b00 = [[out[4 * a][4 * d] for d in range(4)] for a in range(4)]
    b11 = [[out[4 * a + 3][4 * d + 3] for d in range(4)] for a in range(4)]
    kept = add(b00, b11)
    p = trace(kept).real
    if p <= 0:
        raise ValueError("zero acceptance probability")
    return scale(kept, 1 / p), p, b00, b11


def eq7_step(p):
    a, b, c, d = p
    n = (a + b) ** 2 + (c + d) ** 2
    return [(a * a + b * b) / n, 2 * c * d / n, (c * c + d * d) / n, 2 * a * b / n], n


def branch_diff(b0, b1):
    p0, p1 = trace(b0).real, trace(b1).real
    if abs(p0) <= 1e-15 or abs(p1) <= 1e-15:
        return None
    n0, n1 = scale(b0, 1 / p0), scale(b1, 1 / p1)
    return max(abs(n0[i][j] - n1[i][j]) for i in range(4) for j in range(4))


def trajectory(r, a=None):
    p = [a, (1 - a) / 3, (1 - a) / 3, (1 - a) / 3] if a is not None else None
    frac, mp, mpr, m10, bs, bd, bdf, pd = 1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0
    mono = sign = True
    prev = a
    for rnd in range(1, ROUNDS + 1):
        old = p[:] if p is not None else None
        r, prob, b00, b11 = purify(r, r)
        frac *= prob / 2
        pd = max(pd, abs(prob - 0.5))
        t0, t1 = trace(b00).real, trace(b11).real
        bs = max(bs, abs(t0 + t1 - prob))
        df = branch_diff(b00, b11)
        if df is not None:
            bd = max(bd, df)
            if rnd == 1:
                bdf = df
        pops = bell_pops(r)
        if p is not None:
            p, n = eq7_step(old)
            mp = max(mp, max(abs(x - y) for x, y in zip(pops, p)))
            mpr = max(mpr, abs(prob - n))
            xo, xn = 2 * old[0] - 1, 2 * p[0] - 1
            m10 = max(m10, abs(xn - xo * (1 - 2 * old[1]) / n))
            if a > 0.5 + 1e-12:
                mono = mono and pops[0] >= prev - 1e-14
                sign = sign and pops[0] > 0.5 - 1e-14
            prev = pops[0]
    f, fw, fg, q = fef(r)
    return {
        "rho": r,
        "F": f,
        "Fw": fw,
        "gap": fg,
        "q": q,
        "CHSH": max_chsh(r),
        "pops": bell_pops(r),
        "fraction": frac,
        "branches": (b00, b11),
        "eq7_pop": mp,
        "eq7_prob": mpr,
        "eq10": m10,
        "branch_sum": bs,
        "branch_diff": bd,
        "branch_diff_first": bdf,
        "prob_half_dev": pd,
        "monotone": mono,
        "sign_preserved": sign,
    }


def mrec(m):
    n = len(m)

    def z(x):
        return 0.0 if abs(x) < 1e-15 else x

    return {
        "real": [[z(m[i][j].real) for j in range(n)] for i in range(n)],
        "imag": [[z(m[i][j].imag) for j in range(n)] for i in range(n)],
    }


def compute():
    recs, sums, ccd, cudata = [], [], {}, {}
    for a in GRID:
        iso, coh = werner(a), coherent(a)
        fi, _, gi, _ = fef(iso)
        fc, _, gc, _ = fef(coh)
        chi, chc = max_chsh(iso), max_chsh(coh)
        w = trajectory(werner(a), a)
        aligned = apply_u(TO_PHI, coh)
        align = max(abs(aligned[i][j] - iso[i][j]) for i in range(4) for j in range(4))
        cc, cu = trajectory(aligned, a), trajectory(coh)
        key = f"{a:.2f}"
        ccd[key], cudata[key] = cc, cu
        cat = (
            "eq11_boundary"
            if abs(fi - 0.5) <= TOL
            else "both_eq11_and_chsh_hold"
            if chi <= 2 + TOL
            else "eq11_holds_chsh_violated"
        )
        recs.append(
            {
                "A": a,
                "category": cat,
                "eq11": fi > 0.5 + TOL,
                "chsh_hold": chi <= 2 + TOL,
                "F": fi,
                "F_coh": fc,
                "CHSH": chi,
                "CHSH_coh": chc,
                "w10": {"F": w["F"], "CHSH": w["CHSH"], "fraction": w["fraction"]},
                "corr10": {
                    "F": cc["F"],
                    "CHSH": cc["CHSH"],
                    "fraction": cc["fraction"],
                },
                "uncorr10": {
                    "F": cu["F"],
                    "CHSH": cu["CHSH"],
                    "fraction": cu["fraction"],
                },
            }
        )
        sums.append((a, iso, aligned, w, cc, cu, align, fi, fc, chi, chc, gi, gc))
    b = A_STAR
    bi, bc = werner(b), coherent(b)
    fbi, _, _, _ = fef(bi)
    fbc, _, _, _ = fef(bc)
    chib, chcb = max_chsh(bi), max_chsh(bc)
    boundary = {
        "A": b,
        "category": "chsh_boundary",
        "eq11": fbi > 0.5 + TOL,
        "chsh_hold": chib <= 2 + TOL,
        "F": fbi,
        "F_coh": fbc,
        "CHSH": chib,
        "CHSH_coh": chcb,
        "bell_max_coh": max(bell_pops(bc)),
        "CHSH_minus_2": chib - 2,
    }
    wa = 0.75
    cc75 = ccd["0.75"]
    wi75, wc75 = fef(werner(wa)), fef(coherent(wa))
    b0, b1 = cc75["branches"]
    p0, p1 = trace(b0).real, trace(b1).real
    r00, r11 = scale(b0, 1 / p0), scale(b1, 1 / p1)
    witness = {
        "A": wa,
        "werner": {
            "F": wi75[0],
            "CHSH": max_chsh(werner(wa)),
            "bell_max": max(bell_pops(werner(wa))),
            "q": wi75[3],
        },
        "coherent": {
            "F": wc75[0],
            "CHSH": max_chsh(coherent(wa)),
            "bell_max": max(bell_pops(coherent(wa))),
            "bell_pops": bell_pops(coherent(wa)),
            "q": wc75[3],
        },
        "rotation_W": mrec(W),
        "branch_rho_after_10_corrected": {
            "basis": "[00,01,10,11] on control pair",
            "rho00": mrec(r00),
            "rho11": mrec(r11),
            "unnormalized_traces": [p0, p1],
            "normalized_max_abs_diff": branch_diff(b0, b1),
        },
    }
    mx7 = max(max(s[3]["eq7_pop"], s[4]["eq7_pop"]) for s in sums)
    mpr = max(s[j]["eq7_prob"] for s in sums for j in (3, 4))
    m10 = max(s[3]["eq10"] for s in sums)
    malign = max(s[6] for s in sums)
    mcorr = max(
        max(
            abs(s[4]["rho"][i][j] - s[3]["rho"][i][j])
            for i in range(4)
            for j in range(4)
        )
        for s in sums
    )
    gap = max(max(s[11], s[12]) for s in sums)
    fd = max(max(abs(s[7] - s[0]), abs(s[8] - s[0])) for s in sums)
    chd = max(
        max(
            abs(s[9] - 2 * SQ2 * (4 * s[0] - 1) / 3),
            abs(s[10] - 2 * SQ2 * (4 * s[0] - 1) / 3),
        )
        for s in sums
    )
    bsmax = max(
        max(s[3]["branch_sum"], s[4]["branch_sum"], s[5]["branch_sum"]) for s in sums
    )
    interior = [s for s in sums if s[0] > 0.5 + 1e-12]
    mono = all(s[3]["monotone"] for s in interior)
    sign = all(s[3]["sign_preserved"] for s in interior)
    cupd = max(s[5]["prob_half_dev"] for s in sums)
    cuq = max(max(abs(x - 0.25) for x in s[5]["pops"]) for s in sums)
    cuf = max(abs(s[5]["F"] - 0.25) for s in sums)
    cuch = max(abs(s[5]["CHSH"]) for s in sums)
    id4 = max(
        max(
            abs(s[5]["rho"][i][j] - (0.25 if i == j else 0.0))
            for i in range(4)
            for j in range(4)
        )
        for s in sums
        if s[0] < 1 - 1e-12
    )
    a1id4 = max(
        abs(cudata["1.00"]["rho"][i][j] - (0.25 if i == j else 0.0))
        for i in range(4)
        for j in range(4)
    )
    checks = {
        "tolerance": TOL,
        "rounds": ROUNDS,
        "points": len(GRID),
        "eq7_pop_max_abs": mx7,
        "eq7_prob_max_abs": mpr,
        "eq10_max_abs": m10,
        "corrected_vs_eq7_pop_max_abs": max(s[4]["eq7_pop"] for s in sums),
        "coherent_alignment_max_abs": malign,
        "corrected_vs_werner_rho_max_abs": mcorr,
        "F_spectral_witness_gap_max": gap,
        "F_formula_diff_max_abs": fd,
        "CHSH_formula_diff_max_abs": chd,
        "branch_trace_sum_max_abs": bsmax,
        "monotone_interior_all": mono,
        "sign_preserved_interior_all": sign,
        "A05_minus_half": sums[0][3]["pops"][0] - 0.5,
        "A1_minus_one": sums[-1][3]["pops"][0] - 1.0,
        "uncorrected_prob_minus_half_max": cupd,
        "uncorrected_bellpops_quarter_max": cuq,
        "uncorrected_F_quarter_max": cuf,
        "uncorrected_CHSH_abs_max": cuch,
        "uncorrected_A_lt_1_id4_dev_max": id4,
        "uncorrected_A1_id4_dev": a1id4,
        "uncorrected_A1_first_branch_diff": cudata["1.00"]["branch_diff_first"],
    }
    checks["passed"] = bool(
        max(
            mx7, mpr, m10, malign, mcorr, gap, fd, chd, bsmax, cupd, cuq, cuf, cuch, id4
        )
        <= TOL
        and mono
        and sign
    )
    summary = {
        "witness_A": wa,
        "eq11_boundary_A": 0.5,
        "chsh_boundary_A": b,
        "grid_both_count": sum(
            r["category"] == "both_eq11_and_chsh_hold" for r in recs
        ),
        "grid_chsh_violated_count": sum(
            r["category"] == "eq11_holds_chsh_violated" for r in recs
        ),
        "grid_eq11_boundary_count": sum(r["category"] == "eq11_boundary" for r in recs),
        "both_hold_range": "(0.5, (1+3/sqrt(2))/4]",
        "chsh_violated_range": "((1+3/sqrt(2))/4, 1]",
        "figure_status_unchanged": "DEJMPS_COMPARISON: Fig 1 121/121, Fig 2 11/11",
        "paper_reproduced_unchanged": False,
    }
    return recs, boundary, witness, checks, summary


CSV_FIELDS = [
    "A",
    "category",
    "eq11",
    "chsh_hold",
    "F",
    "F_coh",
    "CHSH",
    "CHSH_coh",
    "w10_F",
    "w10_CHSH",
    "w10_frac",
    "corr10_F",
    "corr10_CHSH",
    "corr10_frac",
    "uncorr10_F",
    "uncorr10_CHSH",
    "uncorr10_frac",
]


def csv_row(r):
    if "w10" not in r:
        return {k: "" for k in CSV_FIELDS} | {
            "A": r["A"],
            "category": r["category"],
            "eq11": r["eq11"],
            "chsh_hold": r["chsh_hold"],
            "F": r["F"],
            "F_coh": r["F_coh"],
            "CHSH": r["CHSH"],
            "CHSH_coh": r["CHSH_coh"],
        }
    return {
        "A": r["A"],
        "category": r["category"],
        "eq11": r["eq11"],
        "chsh_hold": r["chsh_hold"],
        "F": r["F"],
        "F_coh": r["F_coh"],
        "CHSH": r["CHSH"],
        "CHSH_coh": r["CHSH_coh"],
        "w10_F": r["w10"]["F"],
        "w10_CHSH": r["w10"]["CHSH"],
        "w10_frac": r["w10"]["fraction"],
        "corr10_F": r["corr10"]["F"],
        "corr10_CHSH": r["corr10"]["CHSH"],
        "corr10_frac": r["corr10"]["fraction"],
        "uncorr10_F": r["uncorr10"]["F"],
        "uncorr10_CHSH": r["uncorr10"]["CHSH"],
        "uncorr10_frac": r["uncorr10"]["fraction"],
    }


def fmt(x):
    if isinstance(x, bool):
        return str(x).lower()
    return f"{x:.12g}" if isinstance(x, float) else str(x)


def clean(x, d=12):
    if isinstance(x, float):
        return float(f"{x:.{d}g}") if math.isfinite(x) else x
    if isinstance(x, dict):
        return {k: clean(v, d) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [clean(v, d) for v in x]
    return x


def write_outputs(output, recs, boundary, witness, checks, summary):
    output = Path(output)
    folder = output.parent
    if output.exists() or (folder / "comparison.csv").exists():
        raise SystemExit("Choose a new output directory")
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / "comparison.csv").open("w", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=CSV_FIELDS, lineterminator="\n")
        wr.writeheader()
        for row in [csv_row(r) for r in recs] + [csv_row(boundary)]:
            wr.writerow(
                {k: fmt(v) if not isinstance(v, str) else v for k, v in row.items()}
            )
    metrics = {
        "model": "ideal iid two-copy DEJMPS; Bell (Phi+,Psi-,Psi+,Phi-); Rx on A, Rx* on B; bilateral CNOT; keep control on target 00/11",
        "source": "https://arxiv.org/pdf/quant-ph/9604039v1#page=9",
        "grid": GRID,
        "rounds": ROUNDS,
        "tolerance": TOL,
        "boundaries": {
            "eq11_strict": 0.5,
            "chsh_equality": A_STAR,
            "both_hold": "(0.5, (1+3/sqrt(2))/4]",
            "chsh_violated": "((1+3/sqrt(2))/4, 1]",
        },
        "isotropic_formulas": {
            "F": "A",
            "CHSH": "2*sqrt(2)*(4*A-1)/3",
            "visibility": "(4*A-1)/3",
        },
        "records": recs,
        "chsh_boundary": boundary,
        "witness": witness,
        "checks": checks,
        "summary": summary,
        "limitations": [
            "Only 11 isotropic Werner inputs and one locally rotated coherent copy are checked, not all mixed two-qubit states.",
            "Ideal iid pairs; no noise, finite samples, eavesdropper or cross-pair correlations.",
            "A=0.5 and CHSH equality are separate boundaries; Eq (11) is strict.",
            "The separate 'about 1000 times' stopping-rule comparison is not repeated; its limitation remains.",
        ],
    }
    output.write_text(
        json.dumps(
            clean(metrics), ensure_ascii=False, separators=(",", ":"), allow_nan=False
        )
        + "\n"
    )
    return metrics


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", required=True, type=Path)
    args = p.parse_args()
    recs, boundary, witness, checks, summary = compute()
    write_outputs(args.output, recs, boundary, witness, checks, summary)
    if not checks["passed"]:
        raise SystemExit("Numerical acceptance check failed")


if __name__ == "__main__":
    main()
