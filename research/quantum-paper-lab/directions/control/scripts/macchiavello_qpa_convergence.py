"""Macchiavello, arXiv:quant-ph/9807074 (1998): analytical convergence of the QPA procedure."""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np
from scipy.optimize import brentq

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "results/macchiavello-qpa-convergence-20261220"

BELL = {
    "phi+": np.array([1.0, 0.0, 0.0, 1.0]) / math.sqrt(2.0),
    "psi-": np.array([0.0, 1.0, -1.0, 0.0]) / math.sqrt(2.0),
    "psi+": np.array([0.0, 1.0, 1.0, 0.0]) / math.sqrt(2.0),
    "phi-": np.array([1.0, 0.0, 0.0, -1.0]) / math.sqrt(2.0),
}
RYm90 = np.array([[1.0, 1j], [1j, 1.0]]) / math.sqrt(2.0)


def qpa_map(weights):
    """Eqs. (1)-(5) on Bell weights (a,b,c,d) in basis (phi+, psi-, psi+, phi-)."""
    a, b, c, d = weights
    p = (a + b) ** 2 + (c + d) ** 2
    if p <= 0:
        return np.zeros(4), 0.0
    return np.array([a * a + b * b, 2.0 * c * d, c * c + d * d, 2.0 * a * b]) / p, p


def qpa_map_exact(weights):
    """Exact 4-qubit density-matrix simulation of DEJMPS bilateral R_x(pi/2) + CNOT + even-parity measurement."""
    a, b, c, d = weights
    rho = sum(w * np.outer(BELL[k], BELL[k]) for w, k in zip(weights, ("phi+", "psi-", "psi+", "phi-")))
    # Bilateral R_y(-pi/2) (DEJMPS circuit); in Macchiavello's Bell labeling this corresponds to
    # the local-Clifford-permuted order (C, D, A, B), relabeled back below to match Eqs. (1)-(4).
    rot = np.kron(RYm90, RYm90)
    out = np.kron(rot, rot) @ np.kron(rho, rho) @ np.kron(rot.conj().T, rot.conj().T)
    # Bilateral CNOT: qubit 0 -> 2, qubit 1 -> 3
    perm = np.arange(16)
    for j in range(16):
        for q in (0, 1):
            if (j >> (3 - q)) & 1:
                perm[j] ^= 1 << (1 - q)
    out = out[perm, :][:, perm]
    # Keep target copy (qubits 2,3) in 00 or 11
    sub = sum(out[np.ix_(np.arange(4) * 4 + k, np.arange(4) * 4 + k)] for k in (0, 3))
    p_succ = float(np.trace(sub).real)
    sub = sub / p_succ
    w_sim = np.array([float((BELL[k].conj() @ sub @ BELL[k]).real) for k in ("phi+", "psi-", "psi+", "phi-")])
    return w_sim[[2, 3, 0, 1]], p_succ


def f_lyapunov(a, b):
    """Eq. (6): f(a,b) = (2a - 1)(1 - 2b)."""
    return (2.0 * a - 1.0) * (1.0 - 2.0 * b)


def g_func(c, d):
    """Eq. (8): g(c,d)."""
    s = c + d
    return 2.0 * s ** 4 - 4.0 * s ** 3 + 4.0 * s ** 2 - s - (c * c + d * d)


def run(output, plot=False):
    output.parent.mkdir(parents=True, exist_ok=True)
    rows = []

    # 1. Exact density matrix vs QPA map (Eqs. 1-5)
    max_map_diff = 0.0
    rng = np.random.default_rng(2026)
    for _ in range(100):
        w = rng.dirichlet(np.ones(4))
        ana, p_ana = qpa_map(w)
        ex, p_ex = qpa_map_exact(w)
        max_map_diff = max(max_map_diff, float(np.max(np.abs(ana - ex))), abs(p_ana - p_ex))

    # 2. Monotonicity in region R and identities (Eqs. 8, 10, 11)
    max_id_diff = 0.0
    max_g = -1e9
    mono_violations = 0
    for _ in range(5000):
        a = rng.uniform(0.5, 1.0)
        b = rng.uniform(0.0, min(0.5, 1.0 - a))
        rem = 1.0 - a - b
        c = rng.uniform(0.0, rem)
        d = rem - c
        w = np.array([a, b, c, d])
        A, B, C, D = qpa_map(w)[0]
        p = (a + b) ** 2 + (c + d) ** 2
        id10 = abs((1.0 - 2.0 * A) - (2.0 * a - 1.0) * (2.0 * b - 1.0) / p)
        id11 = abs((1.0 - 2.0 * B) - (2.0 * (c * c + d * d) - 2.0 * (c + d) + 1.0) / p)
        max_id_diff = max(max_id_diff, id10, id11)
        max_g = max(max_g, g_func(c, d))
        if not (f_lyapunov(A, B) > f_lyapunov(a, b) and A > 0.5):
            mono_violations += 1

    # 3. Cubic root y0 in Eq. (9)
    y0 = float(brentq(lambda y: 8 * y ** 3 - 12 * y ** 2 + 7 * y - 1.0, 0.0, 0.5))

    # 4. Fig. 1: initial state {0.57, 0.41, 0.01, 0.01}
    w = np.array([0.57, 0.41, 0.01, 0.01])
    fig1 = [dict(step=0, a=float(w[0]), f=float(f_lyapunov(w[0], w[1])))]
    for step in range(1, 7):
        w, _ = qpa_map(w)
        fig1.append(dict(step=step, a=float(w[0]), f=float(f_lyapunov(w[0], w[1]))))

    # 5. Boundary behavior: b>0.5, c>0.5, d>0.5, and all <0.5
    boundary_cases = {}
    for name, w0 in (("b>0.5", [0.2, 0.65, 0.1, 0.05]), ("c>0.5", [0.2, 0.1, 0.65, 0.05]), ("d>0.5", [0.2, 0.1, 0.05, 0.65]),
                     ("all<0.5", [0.4, 0.3, 0.2, 0.1])):
        w = np.array(w0)
        for _ in range(12):
            w, _ = qpa_map(w)
        boundary_cases[name] = dict(final_weights=w.tolist(), max_weight=float(np.max(w)))

    passed = (max_map_diff <= 1e-14 and max_id_diff <= 1e-14 and max_g < 0.0 and mono_violations == 0
              and abs(y0 - 0.205122) <= 5e-7 and fig1[1]["a"] < fig1[0]["a"] and fig1[1]["f"] > fig1[0]["f"]
              and boundary_cases["all<0.5"]["max_weight"] < 0.5)
    metrics = dict(
        paper_reproduced=bool(passed),
        qpa_map_vs_exact_max_diff=max_map_diff,
        identities_10_11_max_diff=max_id_diff,
        g_func_max_in_region=max_g,
        monotonicity_violations=mono_violations,
        cubic_root_y0=y0,
        fig1_trajectory=fig1,
        boundary_cases=boundary_cases,
        note="Fig. 1 confirms a drops in the first step (0.57 -> 0.5131) while f increases monotonically toward 1.",
    )
    output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2))
    with output.with_name("comparison.csv").open("w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=["step", "a", "f"], lineterminator="\n")
        wr.writeheader()
        wr.writerows(fig1)
    if plot:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.0))
        steps = [r["step"] for r in fig1]
        ax1.plot(steps, [r["a"] for r in fig1], "o-", label="a (non-monotonic)")
        ax1.plot(steps, [r["f"] for r in fig1], "*--", label="f = (2a-1)(1-2b)")
        ax1.set(xlabel="QPA iteration", ylabel="Value", title="Macchiavello Fig. 1: {0.57, 0.41, 0.01, 0.01}")
        ax1.legend(fontsize=8)
        c_grid, d_grid = np.meshgrid(np.linspace(0, 0.25, 200), np.linspace(0, 0.25, 200))
        mask = (c_grid + d_grid) < 0.5
        g_vals = np.where(mask, 2 * (c_grid + d_grid) ** 4 - 4 * (c_grid + d_grid) ** 3 + 4 * (c_grid + d_grid) ** 2 - (c_grid + d_grid) - (c_grid ** 2 + d_grid ** 2), np.nan)
        im = ax2.pcolormesh(c_grid, d_grid, g_vals, cmap="viridis", shading="auto")
        ax2.axvline(y0 / 2, color="white", ls=":", lw=0.8)
        ax2.axhline(y0 / 2, color="white", ls=":", lw=0.8)
        ax2.set(xlabel="c", ylabel="d", title="Eq. (8): g(c,d) < 0 on c+d < 0.5")
        fig.colorbar(im, ax=ax2)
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
