"""Christandl, Datta, Ekert & Landahl, PRL 92, 187902 (2004): perfect state transfer."""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np
from scipy.linalg import eigh, expm

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "results/christandl-perfect-transfer-20261219"


def uniform_chain_hamiltonian(N):
    """Single-excitation Hamiltonian of the uniform XX chain, Eq. (eq:xxham)."""
    return np.diag(np.ones(N - 1), 1) + np.diag(np.ones(N - 1), -1)


def uniform_chain_amplitude(N, t):
    """Analytic sine-sum F(t) for the uniform chain."""
    k = np.arange(1, N + 1)
    s = math.pi * k / (N + 1)
    E = -2.0 * np.cos(s)
    return complex(2.0 / (N + 1) * np.sum(np.sin(s) * np.sin(s * N) * np.exp(-1j * E * t)))


def engineered_chain_hamiltonian(N, lam=2.0):
    """Tridiagonal chain with J_n = (lambda/2) sqrt(n (N - n)), Eq. (eq:hamhopp)."""
    n = np.arange(1, N)
    J = 0.5 * lam * np.sqrt(n * (N - n))
    return np.diag(J, 1) + np.diag(J, -1)


def engineered_chain_amplitude(N, t, lam=2.0):
    """Eq. (eq:transferamplitude): F(t) = [-i sin(lambda t / 2)]^{N-1}."""
    return complex((-1j * math.sin(0.5 * lam * t)) ** (N - 1))


def hypercube_adjacency(d):
    """Adjacency matrix of the d-dimensional hypercube K_2^{x d} (N = 2^d vertices)."""
    N = 1 << d
    A = np.zeros((N, N), dtype=float)
    for x in range(N):
        for b in range(d):
            y = x ^ (1 << b)
            A[x, y] = 1.0
    return A


def path3_product_adjacency(d):
    """Adjacency of P_3^x d, built directly as a Cartesian graph product."""
    path = np.diag(np.ones(2), 1) + np.diag(np.ones(2), -1)
    result = np.zeros((1, 1))
    for _ in range(d):
        result = np.kron(result, np.eye(3)) + np.kron(np.eye(result.shape[0]), path)
    return result


def column_projection(A, d):
    """Project the hypercube adjacency matrix onto Hamming-weight column states."""
    N = 1 << d
    weights = np.array([int(x).bit_count() for x in range(N)])
    cols = []
    for n in range(d + 1):
        v = (weights == n).astype(float)
        v /= np.linalg.norm(v)
        cols.append(v)
    C = np.column_stack(cols)
    return C.T @ A @ C


def transfer_prob(H, t):
    """|F(t)|^2 between sites 0 and N-1 from matrix evolution in the single-excitation subspace."""
    N = H.shape[0]
    w, v = eigh(H)
    amps = np.exp(-1j * w * t) @ (v[N - 1, :] * v[0, :])
    return float(abs(amps) ** 2)


def maximize_bounded(func, lo, hi, tol=1e-12):
    """Golden-section maximization on one grid-local interval."""
    ratio = (math.sqrt(5.0) - 1.0) / 2.0
    x1, x2 = hi - ratio * (hi - lo), lo + ratio * (hi - lo)
    f1, f2 = func(x1), func(x2)
    while hi - lo > tol:
        if f1 < f2:
            lo, x1, f1 = x1, x2, f2
            x2 = lo + ratio * (hi - lo)
            f2 = func(x2)
        else:
            hi, x2, f2 = x2, x1, f1
            x1 = hi - ratio * (hi - lo)
            f1 = func(x1)
    x = 0.5 * (lo + hi)
    return x, func(x)


def heisenberg_single_excitation(J, B):
    """Single-excitation matrix of H = (1/2) sum J_j sigma_j.sigma_{j+1} + sum B_j sigma_j^z."""
    N = len(B)
    diag = []
    for j in range(N):
        left = J[j - 1] if j > 0 else 0.0
        right = J[j] if j < N - 1 else 0.0
        diag.append(2.0 * B[j] - left - right)
    H = np.diag(diag)
    for j in range(N - 1):
        H[j, j + 1] = H[j + 1, j] = J[j]
    return H


def run(output, plot=False):
    rows = []
    # 1. Uniform chain: perfect transfer only for N = 2 (t=pi/2) and N = 3 (t=pi/sqrt(2)).
    for N in range(2, 13):
        H = uniform_chain_hamiltonian(N)
        t_id = math.pi / 2.0 if N == 2 else math.pi / math.sqrt(2.0) if N == 3 else None
        if t_id is not None:
            p_num = transfer_prob(H, t_id)
            p_ana = abs(uniform_chain_amplitude(N, t_id)) ** 2
            rows.append(dict(check="uniform_perfect", N=N, time=t_id, value=p_num, analytic=p_ana,
                             paper=1.0, diff=p_num - 1.0))
        else:
            # Check a broad window [0, 200] on a fine grid + local refinement of the best peak.
            ts = np.linspace(0.0, 200.0, 40001)
            w, v = eigh(H)
            amps = np.abs(np.exp(-1j * np.outer(ts, w)) @ (v[-1, :] * v[0, :])) ** 2
            i = int(np.argmax(amps))
            t_peak, p_peak = maximize_bounded(lambda t: transfer_prob(H, t),
                                              ts[max(0, i - 2)], ts[min(len(ts) - 1, i + 2)])
            rows.append(dict(check="uniform_max_prob", N=N, time=t_peak, value=p_peak,
                             analytic=None, paper=1.0, diff=p_peak - 1.0))

    # 2. Engineered chain: equally spaced spin-S spectrum and perfect transfer at t = pi/lambda.
    lam = 2.0
    for N in (2, 3, 4, 6, 8, 10, 15, 20, 40):
        H = engineered_chain_hamiltonian(N, lam=lam)
        w = eigh(H, eigvals_only=True)
        expected_w = np.arange(-(N - 1) / 2.0, (N - 1) / 2.0 + 0.1, 1.0) * lam
        spec_err = float(np.max(np.abs(w - expected_w)))
        t_id = math.pi / lam
        p_num = transfer_prob(H, t_id)
        p_ana = abs(engineered_chain_amplitude(N, t_id, lam)) ** 2
        rows.append(dict(check="engineered_chain", N=N, time=t_id, value=p_num, analytic=p_ana,
                         paper=1.0, diff=p_num - 1.0))
        rows.append(dict(check="engineered_spectrum_err", N=N, time=0.0, value=spec_err, analytic=0.0,
                         paper=0.0, diff=spec_err))
        if N == 6:
            n = np.arange(1, N)
            J6 = 0.5 * lam * np.sqrt(n * (N - n))
            fig1 = [math.sqrt(1 * 5), math.sqrt(2 * 4), math.sqrt(3 * 3), math.sqrt(4 * 2), math.sqrt(5 * 1)]
            rows.append(dict(check="fig1_N6_couplings", N=6, time=0.0, value=float(np.max(np.abs(J6 - fig1))),
                             analytic=0.0, paper=0.0, diff=float(np.max(np.abs(J6 - fig1)))))

    # 3. Hypercube column projection and exact antipodal transfer at t = pi/2.
    for d in range(1, 7):
        A = hypercube_adjacency(d)
        C = column_projection(A, d)
        eng = engineered_chain_hamiltonian(d + 1, lam=2.0)
        proj_err = float(np.max(np.abs(C - eng)))
        N = 1 << d
        t_id = math.pi / 2.0
        p_num = transfer_prob(A, t_id)
        p_ana = abs(-1j * math.sin(t_id)) ** (2 * d)
        rows.append(dict(check="hypercube_column_proj", N=N, time=0.0, value=proj_err, analytic=0.0,
                         paper=0.0, diff=proj_err))
        rows.append(dict(check="hypercube_perfect", N=N, time=t_id, value=p_num, analytic=p_ana,
                         paper=1.0, diff=p_num - 1.0))

    # 4. Two-link hypercube P_3^{x d}: perfect antipodal transfer at t = pi/sqrt(2), distance log_3 N.
    for d in range(1, 5):
        N = 3 ** d
        t_id = math.pi / math.sqrt(2.0)
        p_num = transfer_prob(path3_product_adjacency(d), t_id)
        p_ana = abs(-math.sin(t_id / math.sqrt(2.0)) ** 2) ** (2 * d)
        rows.append(dict(check="two_link_hypercube", N=N, time=t_id, value=p_num, analytic=p_ana,
                         paper=1.0, diff=p_num - 1.0))
        rows.append(dict(check="two_link_distance_2log3N", N=N, time=t_id, value=2.0 * math.log(N) / math.log(3.0),
                         analytic=2 * d, paper=2 * d, diff=0.0))

    # 5. Heisenberg interaction with local fields B_n = (J_{n-1}+J_n)/2 - sum(J_k)/(2(N-2)).
    for N in (3, 6, 10):
        n = np.arange(1, N)
        J = list(0.5 * 2.0 * np.sqrt(n * (N - n)))
        Jpad = [0.0] + J + [0.0]
        B = [0.5 * (Jpad[i] + Jpad[i + 1]) - sum(J) / (2.0 * (N - 2)) for i in range(N)]
        H_heis = heisenberg_single_excitation(J, B)
        H_xx = engineered_chain_hamiltonian(N, lam=2.0)
        heis_err = max(abs(transfer_prob(H_heis, t) - transfer_prob(H_xx, t)) for t in np.linspace(0.0, 3.0, 25))
        rows.append(dict(check="heisenberg_equivalence", N=N, time=0.0, value=float(heis_err), analytic=0.0,
                         paper=0.0, diff=float(heis_err)))

    uniform_ok = all(
        (r["value"] > 1.0 - 1e-11 if r["N"] in (2, 3) else r["value"] < 1.0 - 1e-5)
        for r in rows if r["check"] in ("uniform_perfect", "uniform_max_prob")
    )
    passed = uniform_ok and all(abs(r["diff"]) < 1e-11 for r in rows if not r["check"].startswith("uniform"))
    metrics = dict(
        paper_reproduced=bool(passed),
        uniform_chain_max_probs={str(r["N"]): r["value"] for r in rows if r["check"] == "uniform_max_prob"},
        checks_summary={k: sum(1 for r in rows if r["check"] == k) for k in sorted({r["check"] for r in rows})},
        note="Uniform-chain N>=4 maxima are finite-window numerical diagnostics; the no-perfect-transfer conclusion follows from the paper's analytic classification. Two-link products are checked by independent full-graph evolution.",
        rows=rows,
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2))
    with output.with_name("comparison.csv").open("w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=["check", "N", "time", "value", "analytic", "paper", "diff"], lineterminator="\n")
        wr.writeheader()
        wr.writerows(rows)
    if plot:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.0))
        ts = np.linspace(0, 8, 800)
        for N in (2, 3, 6):
            H = engineered_chain_hamiltonian(N, lam=2.0)
            ax1.plot(ts, [transfer_prob(H, t) for t in ts], lw=1.2, label=f"Engineered N={N}")
        H3 = uniform_chain_hamiltonian(3)
        ax1.plot(ts, [transfer_prob(H3, t) for t in ts], "k--", lw=1.0, label="Uniform N=3")
        ax1.set(xlabel="t (lambda=2)", ylabel="|F(t)|^2", title="Christandl et al.: perfect transfer at t=pi/lambda")
        ax1.legend(fontsize=8)
        ns = list(range(2, 13))
        mx = [1.0 if n in (2, 3) else metrics["uniform_chain_max_probs"][str(n)] for n in ns]
        ax2.bar(ns, mx, color="#b93d22", alpha=0.8)
        ax2.axhline(1.0, color="gray", ls="--")
        ax2.set(xlabel="Uniform chain length N", ylabel="Max |F(t)|^2 in [0,200]", title="Uniform chain: only N=2,3 reach 1")
        ax2.set_ylim(0, 1.05)
        fig.tight_layout()
        fig.savefig(output.with_name("comparison.png"), dpi=150)
    return metrics


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", type=Path, default=BASE / "metrics.json")
    ap.add_argument("--plot", action="store_true")
    args = ap.parse_args()
    res = run(args.output, plot=args.plot)
    print(json.dumps({k: res[k] for k in ("paper_reproduced", "uniform_chain_max_probs", "checks_summary")}, ensure_ascii=False, indent=2))
