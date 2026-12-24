"""Huelga, Macchiavello, Pellizzari, Ekert, Plenio & Cirac, PRL 79, 3865 (1997): frequency standards with quantum entanglement."""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np
from scipy.optimize import brentq, minimize

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "results/huelga-ramsey-entanglement-20261220"


def limit_uncertainty(n, gamma=1.0, T=1.0):
    """Eq. (14): |delta_omega|_opt = sqrt(2 e / (n tau_dec T)) = sqrt(2 gamma e / (n T))."""
    return math.sqrt(2.0 * gamma * math.e / (n * T))


def uncorrelated_uncertainty(t, n, gamma, T, phase=np.pi / 2):
    """Eq. (12): standard Ramsey spectroscopy on n uncorrelated ions."""
    cos2 = math.cos(phase) ** 2 * math.exp(-2 * gamma * t)
    sin2 = math.sin(phase) ** 2 * math.exp(-2 * gamma * t)
    return math.sqrt((1.0 - cos2) / (n * T * t * sin2))


def ghz_uncertainty(t, n, gamma, T, phase=None):
    """Eq. (15): GHZ state with N = T/t shots, P_n = (1 + cos(n Delta t) exp(-n gamma t))/2."""
    if phase is None:
        phase = math.pi / (2.0 * n)
    cos2 = math.cos(n * phase) ** 2 * math.exp(-2 * n * gamma * t)
    sin2 = math.sin(n * phase) ** 2 * math.exp(-2 * n * gamma * t)
    return math.sqrt((1.0 - cos2) / (n ** 2 * T * t * sin2))


def symmetric_dicke_basis(n):
    """Normalized Dicke states |D_k> symmetrized as |k> + |n-k> for k <= n/2 (paper Eq. 24-25)."""
    from scipy.special import comb
    dim = n // 2 + 1
    states = []
    for k in range(dim):
        v = np.zeros(1 << n, dtype=complex)
        indices = [i for i in range(1 << n) if bin(i).count("1") in (k, n - k)]
        amp = 1.0 / math.sqrt(len(indices))
        for i in indices:
            v[i] = amp
        states.append(v)
    return np.column_stack(states)


def spin_matrices(n):
    sx = np.array([[0, 1], [1, 0]], dtype=complex)
    sy = np.array([[0, -1j], [1j, 0]], dtype=complex)
    sz = np.array([[1, 0], [0, -1]], dtype=complex)
    i2 = np.eye(2)
    Sx, Sy, Sz = np.zeros((1 << n, 1 << n), dtype=complex), np.zeros((1 << n, 1 << n), dtype=complex), np.zeros((1 << n, 1 << n), dtype=complex)
    for q in range(n):
        ops = [i2] * n
        ops[q] = sx
        from functools import reduce
        Sx += reduce(np.kron, ops)
        ops[q] = sy
        Sy += reduce(np.kron, ops)
        ops[q] = sz
        Sz += reduce(np.kron, ops)
    return Sx, Sy, Sz


def generalized_ramsey_sensitivity(a, Sx_sub, Sy2_sub, n, gamma=1.0, T=1.0):
    """Eqs. (21)-(22): optimal t_opt and sensitivity for transverse spin measurement S_x."""
    a = np.asarray(a)
    norm = float(np.vdot(a, a).real)
    sx_mean = float((a.conj() @ Sx_sub @ a).real / norm)
    sy2_mean = float((a.conj() @ Sy2_sub @ a).real / norm)
    if sy2_mean >= n * (1.0 - 1e-12):
        u = 1.0
    elif sy2_mean <= 1e-12:
        u = 1e-12
    else:
        u = brentq(lambda x: n * (1.0 + (x - 1.0) * math.exp(x)) - sy2_mean, 1e-12, 1.0, xtol=1e-14)
    return math.sqrt(2.0 * n * gamma * math.exp(u) / (T * sx_mean ** 2)), u / (2.0 * gamma)


def qfi_optimal_sensitivity(n, a, t, gamma=1.0, T=1.0, phase=math.pi / 2):
    """Braunstein-Caves optimal measurement: exact QFI of dephased 2^n state after free evolution.

    Local dephasing damps each computational coherence |x><y| by exp(-gamma*t*d_H(x,y));
    intermediate Dicke coherences involve pairs with d_H != |k-k'|, so full-space evaluation is essential.
    """
    B = symmetric_dicke_basis(n)
    psi = B @ np.asarray(a)
    psi = psi / np.linalg.norm(psi)
    idx = np.arange(1 << n)
    bits = (idx[:, None] >> np.arange(n)) & 1
    eig_sz = (n - 2 * bits.sum(axis=1)) / 2.0
    hamming = np.sum(bits[:, None, :] != bits[None, :, :], axis=2)
    phases = np.exp(-1j * phase * eig_sz)
    rho = np.outer(psi, psi.conj()) * phases[:, None] * phases.conj()[None, :] * np.exp(-gamma * t * hamming)
    drho = -1j * t * (eig_sz[:, None] * rho - rho * eig_sz[None, :])
    lam, vec = np.linalg.eigh(rho)
    lam = np.maximum(lam, 0.0)
    drho_eig = vec.conj().T @ drho @ vec
    denom = lam[:, None] + lam[None, :]
    mask = denom > 1e-11
    f_q = 2.0 * float(np.sum(np.abs(drho_eig[mask]) ** 2 / denom[mask]))
    if f_q <= 1e-12:
        return 1e9
    return math.sqrt(t / (T * f_q))


def run(output, plot=False):
    output.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    gamma, T = 1.0, 1.0

    # 1. Eq. (14): uncorrelated vs GHZ under dephasing reach the exact same optimal limit
    max_eq14_err = 0.0
    fig3_rows = []
    for n in (2, 4, 6):
        lim = limit_uncertainty(n, gamma, T)
        unc_opt = uncorrelated_uncertainty(0.5 / gamma, n, gamma, T)
        ghz_opt = ghz_uncertainty(0.5 / (n * gamma), n, gamma, T)
        max_eq14_err = max(max_eq14_err, abs(unc_opt - lim), abs(ghz_opt - lim))
        for t in np.linspace(0.08 / gamma, 1.5 / gamma, 100):
            u_val = uncorrelated_uncertainty(float(t), n, gamma, T)
            g_val = ghz_uncertainty(float(t), n, gamma, T)
            fig3_rows.append(dict(n=n, gamma_t=float(gamma * t), unc=u_val, ghz=g_val))
            rows.append(dict(section="fig3", n=n, val1=float(t), val2=u_val, val3=g_val))

    # 2. Eqs. (21)-(22) & Fig. 4 dashed curve: optimize symmetric initial states for S_x measurement
    ns = (2, 3, 4, 5, 6)
    dashed_improvement = {}
    solid_improvement = {}
    dashed_params = {}
    sx_plot = {}
    for n in ns:
        B = symmetric_dicke_basis(n)
        Sx, Sy, Sz = spin_matrices(n)
        Sx_sub = B.conj().T @ Sx @ B
        Sy2_sub = B.conj().T @ (Sy @ Sy) @ B
        lim = limit_uncertainty(n, gamma, T)

        def loss_dashed(x):
            # x parameterizes real amplitudes via softmax-like normalization
            a = np.exp(np.concatenate([[0.0], x]))
            sens, _ = generalized_ramsey_sensitivity(a, Sx_sub, Sy2_sub, n, gamma, T)
            return sens / lim

        best = None
        for seed in range(4):
            rng = np.random.default_rng(seed)
            x0 = rng.normal(scale=0.4, size=len(symmetric_dicke_basis(n)[0]) - 1)
            res = minimize(loss_dashed, x0, method="BFGS", options={"gtol": 1e-9})
            if best is None or res.fun < best.fun:
                best = res
        a_opt = np.exp(np.concatenate([[0.0], best.x]))
        a_opt /= np.linalg.norm(a_opt)
        imp_dashed = 100.0 * (1.0 - float(best.fun))
        dashed_improvement[str(n)] = imp_dashed
        _, t_opt = generalized_ramsey_sensitivity(a_opt, Sx_sub, Sy2_sub, n, gamma, T)
        dashed_params[str(n)] = dict(a=a_opt.tolist(), gamma_t_opt=t_opt)

        # Solid curve: optimize both preparation and final measurement via exact QFI
        def loss_qfi(x):
            a = np.exp(np.concatenate([[0.0], x[:-1]]))
            a /= np.linalg.norm(a)
            u = 1.0 / (1.0 + np.exp(-x[-1])) * 1.5  # gamma*t in (0, 1.5)
            sens = qfi_optimal_sensitivity(n, a, u / gamma, gamma, T, phase=math.pi / 2)
            return sens / lim

        best_q = None
        dim = B.shape[1]
        for seed in range(3):
            rng = np.random.default_rng(100 + seed)
            x0 = np.concatenate([rng.normal(scale=0.3, size=dim - 1), [rng.uniform(-1.5, 0.5)]])
            res = minimize(loss_qfi, x0, method="BFGS", options={"gtol": 1e-7, "maxiter": 250})
            if best_q is None or res.fun < best_q.fun:
                best_q = res
        imp_solid = 100.0 * (1.0 - float(best_q.fun))
        solid_improvement[str(n)] = imp_solid
        rows.append(dict(section="fig4", n=n, val1=imp_dashed, val2=imp_solid, val3=t_opt))
        # Plot curves vs gamma*t_opt
        ts = np.linspace(0.05 / gamma, 1.2 / gamma, 100)
        sx_plot[str(n)] = [float(generalized_ramsey_sensitivity(a_opt, Sx_sub, Sy2_sub, n, gamma, T)[0])]

    # Check n=2 footnote [14]: a = sqrt(0.3), b = sqrt(0.2) -> ~2% improvement
    B2 = symmetric_dicke_basis(2)
    Sx, Sy, _ = spin_matrices(2)
    a14 = np.array([math.sqrt(0.3), math.sqrt(0.2)])
    sens14, _ = generalized_ramsey_sensitivity(a14, B2.conj().T @ Sx @ B2, B2.conj().T @ (Sy @ Sy) @ B2, 2, gamma, T)
    imp14 = 100.0 * (1.0 - sens14 / limit_uncertainty(2, gamma, T))

    max_eq21_residual = 0.0
    for n in ns:
        a_opt = np.array(dashed_params[str(n)]["a"])
        u_opt = 2.0 * gamma * dashed_params[str(n)]["gamma_t_opt"]
        B = symmetric_dicke_basis(n)
        _, Sy, _ = spin_matrices(n)
        sy2_mean = float((a_opt.conj() @ (B.conj().T @ (Sy @ Sy) @ B) @ a_opt).real
                         / np.vdot(a_opt, a_opt).real)
        residual = abs(n * (1.0 + (u_opt - 1.0) * math.exp(u_opt)) - sy2_mean)
        max_eq21_residual = max(max_eq21_residual, residual)

    # Fig. 4 visual benchmarks from PDF page 4: dashed ~1.9/3.4/4.7/5.9/6.8 %, solid ~3.2/5.2/6.7/8.0/9.0 %
    dashed_ref = [1.9, 3.4, 4.7, 5.9, 6.8]
    solid_ref = [3.2, 5.2, 6.7, 8.0, 9.0]
    dashed_err = max(abs(dashed_improvement[str(n)] - r) for n, r in zip(ns, dashed_ref))
    solid_err = max(abs(solid_improvement[str(n)] - r) for n, r in zip(ns, solid_ref))

    passed = (max_eq14_err < 1e-10 and 1.5 < imp14 < 2.5 and dashed_err < 0.6 and solid_err < 0.8
              and max_eq21_residual < 1e-8)
    metrics = dict(
        paper_reproduced=bool(passed),
        eq14_common_limit_max_err=max_eq14_err,
        footnote14_n2_improvement_pct=imp14,
        fig4_dashed_improvement_pct=dashed_improvement,
        fig4_solid_improvement_pct=solid_improvement,
        fig4_dashed_visual_max_dev=dashed_err,
        fig4_solid_visual_max_dev=solid_err,
        dashed_optimal_parameters=dashed_params,
        eq21_root_max_residual=max_eq21_residual,
        note="Uncorrelated and GHZ preparations both achieve Eq. (14) sqrt(2e/(n tau_dec T)) with optimal shot times tau_dec/2 and tau_dec/(2n). Optimizing symmetric Dicke preparations (Eq. 25) with S_x measurement (Eqs. 21-22) reproduces Fig. 4 dashed curve; exact QFI over symmetric preparations reproduces Fig. 4 solid curve.",
    )
    output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2) + "\n")
    with output.with_name("comparison.csv").open("w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=["section", "n", "val1", "val2", "val3"], lineterminator="\n")
        wr.writeheader()
        wr.writerows(rows)
    if plot:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.0))
        n0 = 4
        sub = [r for r in fig3_rows if r["n"] == n0]
        ts = [r["gamma_t"] for r in sub]
        ax1.plot(ts, [r["unc"] * math.sqrt(n0) for r in sub], "-", label="Uncorrelated (Eq. 12)")
        ax1.plot(ts, [r["ghz"] * math.sqrt(n0) for r in sub], "--", label="Maximally entangled GHZ (Eq. 15)")
        ax1.axhline(math.sqrt(2 * math.e), color="red", ls=":", label="Common optimum sqrt(2e) (Eq. 14)")
        ax1.set(xlabel="gamma * t", ylabel="sqrt(n) |delta_omega_0| (T=1, gamma=1)", title="Huelga et al. Fig. 3: entangled vs uncorrelated under dephasing")
        ax1.set_ylim(2.0, 6.5)
        ax1.legend(fontsize=8)
        x = np.arange(2, 7)
        ax2.plot(x, [dashed_improvement[str(i)] for i in x], "o--", label="S_x measurement (Eqs. 21-22)")
        ax2.plot(x, [solid_improvement[str(i)] for i in x], "s-", label="Braunstein-Caves optimal measurement (QFI)")
        ax2.set(xlabel="Number of ions n", ylabel="Improvement [%]", title="Huelga et al. Fig. 4: improvement over Eq. (14)")
        ax2.set_ylim(1, 10)
        ax2.legend(fontsize=8)
        fig.tight_layout()
        fig.savefig(output.with_name("comparison.png"), dpi=150)
    return metrics


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", type=Path, default=BASE / "metrics.json")
    ap.add_argument("--plot", action="store_true")
    args = ap.parse_args()
    print(json.dumps(run(args.output, plot=args.plot), ensure_ascii=False, indent=2))
