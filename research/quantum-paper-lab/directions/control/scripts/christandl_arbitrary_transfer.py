"""Christandl et al., PRA 71, 032312 (2005): perfect transfer of arbitrary states in spin networks."""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np
from scipy.linalg import expm
from scipy.sparse import lil_matrix
from scipy.sparse.linalg import spsolve

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "results/christandl-arbitrary-transfer-20261220"


def cartesian_power_p3(d):
    """Adjacency matrix of P_3^{x d} (3^d vertices)."""
    A1 = np.array([[0.0, 1.0, 0.0], [1.0, 0.0, 1.0], [0.0, 1.0, 0.0]])
    A = A1
    for _ in range(d - 1):
        A = np.kron(A, np.eye(3)) + np.kron(np.eye(A.shape[0]), A1)
    return A


def antipodal_transfer_prob(A, t):
    N = A.shape[0]
    w, v = np.linalg.eigh(A)
    amp = np.exp(-1j * w * t) @ (v[-1, :] * v[0, :])
    return float(abs(amp) ** 2)


def classical_hitting_time_exact(d):
    """Exact mean hitting time from (1,...,1) to (3,...,3) on P_3^{x d} via (I-Q)^{-1} 1."""
    N = 3 ** d
    # Encode each site as base-3 integer; start = 0, target = N-1
    P = lil_matrix((N, N), dtype=float)
    for x in range(N):
        deg = 0
        nbrs = []
        digits = [(x // (3 ** i)) % 3 for i in range(d)]
        for i in range(d):
            if digits[i] > 0:
                nbrs.append(x - 3 ** i)
            if digits[i] < 2:
                nbrs.append(x + 3 ** i)
        for y in nbrs:
            P[x, y] = 1.0 / len(nbrs)
    # Fundamental matrix for transient states (all except target)
    keep = [i for i in range(N) if i != N - 1]
    Q = P[keep][:, keep].toarray()
    t_vec = np.linalg.solve(np.eye(len(keep)) - Q, np.ones(len(keep)))
    return float(t_vec[0])


def uniform_chain_spectrum(N):
    k = np.arange(1, N + 1)
    return -2.0 * np.cos(np.pi * k / (N + 1))


def run(output, plot=False):
    output.parent.mkdir(parents=True, exist_ok=True)
    # 1. Two-link hypercube P_3^{x d}: quantum constant time vs classical exponential hitting time (Eq. 52).
    rows = []
    for d in range(1, 5):
        t_q = math.pi / math.sqrt(2.0)
        p_ana = abs(-math.sin(t_q / math.sqrt(2.0)) ** 2) ** (2 * d)
        t_cl_formula = 2.0 * d - 2.0 + (4.0 / 3.0) * (3.0 ** d)
        t_cl_exact = classical_hitting_time_exact(d)
        rows.append(dict(d=d, N=3 ** d, quantum_time=t_q, quantum_prob=antipodal_transfer_prob(cartesian_power_p3(d), t_q), quantum_formula=p_ana,
                         classical_asymptotic=t_cl_formula, classical_exact=t_cl_exact,
                         ratio_cl_to_q=t_cl_exact / t_q))
    # 2. Engineered chain from column projection J_i = sqrt(i(N_C - i)) (Eq. 58).
    eng_rows = []
    for NC in (2, 3, 4, 6, 10, 20):
        J = np.sqrt(np.arange(1, NC) * (NC - np.arange(1, NC)))
        H = np.diag(J, 1) + np.diag(J, -1)
        eng_rows.append(dict(NC=NC, prob=antipodal_transfer_prob(H, math.pi / 2.0)))

    # 3. Uniform chain rational-ratio test (Eq. 25): cos(2 theta)/cos(theta) with theta = pi/(N+1).
    # Finite denominator approximations are diagnostics only.
    rat_rows = []
    for N in range(4, 21):
        theta = math.pi / (N + 1)
        ratio = math.cos(2.0 * theta) / math.cos(theta)
        # Closest fraction in the finite denominator range.
        from fractions import Fraction
        frac = Fraction(ratio).limit_denominator(10 ** 4)
        err = abs(float(frac) - ratio)
        rat_rows.append(dict(N=N, ratio=ratio, best_rational=str(frac), abs_err=err))

    # Independently solve the hitting time equations on the lumped walk.
    # A state counts coordinates on sites 1, 2, 3. The last corner is absorbing.
    for row in rows:
        d = row["d"]
        states = [(a, b) for a in range(d+1) for b in range(d+1-a) if a+b]
        q = np.zeros((len(states), len(states)))
        for i, (a,b) in enumerate(states):
            for dest, count in (((a-1,b+1),a), ((a+1,b-1),b), ((a,b-1),b), ((a,b+1),d-a-b)):
                if count and dest != (0,0):
                    q[i, states.index(dest)] += count/(d+b)
        row["classical_lumped"] = float(np.linalg.solve(np.eye(len(q))-q, np.ones(len(q)))[states.index((d,0))])
    passed = (all(abs(r["classical_exact"]-r["classical_lumped"]) <= 1e-9 for r in rows)
              and all(abs(r["quantum_prob"] - r["quantum_formula"]) < 1e-11 for r in rows)
              and all(abs(r["prob"] - 1.0) < 1e-11 for r in eng_rows))
    metrics = dict(
        paper_reproduced=bool(passed),
        two_link_hypercube=rows,
        engineered_chain=dict(checks=eng_rows),
        uniform_chain_rational_approximations=dict(checks=rat_rows),
        note="Eq. (52) is asymptotic. Markov hitting times are finite-d solutions. Rational approximants do not prove irrationality.",
    )
    output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2))
    with output.with_name("comparison.csv").open("w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=["d", "N", "quantum_time", "quantum_prob", "quantum_formula", "classical_asymptotic", "classical_exact", "classical_lumped", "ratio_cl_to_q"], lineterminator="\n")
        wr.writeheader()
        for r in rows:
            wr.writerow({k: r[k] for k in wr.fieldnames})
    if plot:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.0))
        ds = [r["d"] for r in rows]
        ax1.semilogy(ds, [r["classical_asymptotic"] for r in rows], "ro-", lw=1.3, label="Asymptotic estimate (Eq. 52)")
        ax1.semilogy(ds, [r["classical_exact"] for r in rows], "ko", ms=6, mfc="none", label="Exact Markov chain solve")
        ax1.axhline(math.pi / math.sqrt(2.0), color="blue", lw=1.4, label="Quantum PST time pi/sqrt(2)")
        ax1.set(xlabel="Dimension d", ylabel="Time", title="Christandl et al.: quantum vs classical on P_3^{x d}")
        ax1.legend(fontsize=8)
        Ns = [r["N"] for r in rows]
        ax2.plot(Ns, [r["ratio_cl_to_q"] for r in rows], "bs-", lw=1.3)
        ax2.set(xlabel="Number of sites N = 3^d", ylabel="t_cl / t_quantum", title="Exponential separation")
        fig.tight_layout()
        fig.savefig(output.with_name("comparison.png"), dpi=150)
    return metrics


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", type=Path, default=BASE / "metrics.json")
    ap.add_argument("--plot", action="store_true")
    args = ap.parse_args()
    res = run(args.output, plot=args.plot)
    print(json.dumps(res, ensure_ascii=False, indent=2))
