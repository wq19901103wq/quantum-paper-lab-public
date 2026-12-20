"""Vidal & Werner, PRA 65, 032314 (2002): computable measure of entanglement (negativity)."""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "results/vidal-werner-negativity-20261220"


def partial_transpose(rho, dA, dB):
    """Partial transpose on subsystem A: <i_A,j_B|rho^{T_A}|k_A,l_B> = <k_A,j_B|rho|i_A,l_B>."""
    return rho.reshape(dA, dB, dA, dB).transpose(2, 1, 0, 3).reshape(dA * dB, dA * dB)


def negativity(rho, dA, dB):
    ev = np.linalg.eigvalsh(partial_transpose(rho, dA, dB))
    return float(max(0.0, -np.sum(ev[ev < 0.0])))


def log_negativity(rho, dA, dB):
    ev = np.linalg.eigvalsh(partial_transpose(rho, dA, dB))
    return float(np.log2(np.sum(np.abs(ev))))


def binary_entropy(x):
    if x <= 1e-15 or x >= 1.0 - 1e-15:
        return 0.0
    return -x * math.log2(x) - (1.0 - x) * math.log2(1.0 - x)


def isotropic_state(d, f, g):
    """Eq. (51): rho = a d |Phi+><Phi+| + b F + c I parameterized by f = d <Phi+|rho|Phi+>, g = tr(rho F)."""
    phi = np.zeros(d * d, dtype=complex)
    for i in range(d):
        phi[i * d + i] = 1.0 / math.sqrt(d)
    P_phi = np.outer(phi, phi.conj())
    F = np.zeros((d * d, d * d))
    for i in range(d):
        for j in range(d):
            F[i * d + j, j * d + i] = 1.0
    I = np.eye(d * d)
    # Solve linear system for a, b, c:
    # tr(rho P_phi) = a + b/d + c/d^2 = f/d
    # tr(rho F) = a d + b + c/d = g
    # tr(rho) = a d + b d + c d^2 = 1
    # f = d*(a*d + b + c), g = (a*d + b + c) + b*d, 1 = a*d + b*d + c*d^2.
    M = np.array([[float(d * d), float(d), float(d)], [float(d), float(d * d), float(d)], [float(d), float(d), float(d * d)]])
    rhs = np.array([f, g, 1.0])
    a, b, c = np.linalg.solve(M, rhs)
    return a * d * P_phi + b * F + c * I


def isotropic_negativity_formula(d, f, g):
    """Eq. (52)."""
    return 0.25 * abs(1 - f) + 0.25 * abs(1 + f - 2 * g / d) + 0.5 * abs(g / d) - 0.5


def run(output, plot=False):
    output.parent.mkdir(parents=True, exist_ok=True)
    # 1. Pure states Eq. (48): N = 1/2 ((sum c_alpha)^2 - 1), E_N = 2 log2(sum c_alpha) >= E_vN.
    rng = np.random.default_rng(20261220)
    pure_diff = 0.0
    pure_ln_ge_sv = True
    for d in (2, 3, 4):
        for _ in range(10):
            v = rng.normal(size=(d, d)) + 1j * rng.normal(size=(d, d))
            psi = (v / np.linalg.norm(v)).reshape(-1)
            sv = np.linalg.svd(psi.reshape(d, d), compute_uv=False)
            rho = np.outer(psi, psi.conj())
            n_exact = 0.5 * (np.sum(sv) ** 2 - 1.0)
            pure_diff = max(pure_diff, abs(negativity(rho, d, d) - n_exact))
            ln_val = log_negativity(rho, d, d)
            ent = -sum(s * s * math.log2(s * s) for s in sv if s > 1e-12)
            if ln_val < ent - 1e-9:
                pure_ln_ge_sv = False

    # 2. Isotropic/Werner states Eq. (52) & (53) for d=2,3,4 inside the physical triangle.
    iso_diff = 0.0
    ppt_sep_match = True
    iso_rows = []
    for d in (2, 3, 4):
        fs = np.r_[np.linspace(0.0, 1.0, 11), np.linspace(1.0, d, 11)[1:]]
        for f in fs:
            for g in np.linspace(-1.0, 1.0, 21):
                if f <= d * (1.0 + g) / 2.0 + 1e-9:
                    rho = isotropic_state(d, float(f), float(g))
                    if np.min(np.linalg.eigvalsh(rho)) < -1e-9:
                        continue
                    n_num = negativity(rho, d, d)
                    n_ana = isotropic_negativity_formula(d, float(f), float(g))
                    iso_diff = max(iso_diff, abs(n_num - n_ana))
                    # In this class PPT == separable: N > 0 iff f > 1 or g < 0
                    if (n_num > 1e-9) != (f > 1.0 + 1e-9 or g < -1e-9):
                        ppt_sep_match = False
                    if d == 2 and f in (0.0, 0.5, 1.0) and g in (0.0, 0.5, 1.0):
                        iso_rows.append(dict(d=d, f=float(f), g=float(g), N=n_num, N_ss=n_ana))

    # 3. Teleportation fidelity bounds Eqs. (39)-(40) for noisy maximally entangled states.
    tel_rows = []
    tel_ok = True
    for m in (2, 3, 4):
        for p in (0.2, 0.5, 0.8, 1.0):
            phi = np.zeros(m * m, dtype=complex)
            for i in range(m):
                phi[i * m + i] = 1.0 / math.sqrt(m)
            rho_p = p * np.outer(phi, phi.conj()) + (1.0 - p) * np.eye(m * m) / (m * m)
            n_val = negativity(rho_p, m, m)
            f_opt = float(np.real(phi.conj() @ rho_p @ phi))
            f_bound = (1.0 + 2.0 * n_val) / m
            # Depolarizing channel average fidelity = (p m + 1)/(m + 1)
            chan_fid = (p * m + 1.0) / (m + 1.0)
            chan_bound = 2.0 * (n_val + 1.0) / (m + 1.0)
            if f_opt > f_bound + 1e-9 or chan_fid > chan_bound + 1e-9:
                tel_ok = False
            tel_rows.append(dict(m=m, p=p, F_opt=f_opt, F_bound=f_bound,
                                 chan_fid=chan_fid, chan_bound=chan_bound))

    # 4. Gaussian states Eq. (57): E_N = sum F(tilde c_alpha), F(c) = max(0, -log2(2c)).
    # For a thermal state with symplectic eigenvalue nu >= 1/2 ([x,p]=i units), F(nu)=0;
    # for sub-Heisenberg PT variance tilde_nu < 1/2, F(tilde_nu) = -log2(2 tilde_nu).
    gauss_rows = []
    gauss_ok = True
    for r in (0.2, 0.6, 1.0):
        # Equal vacuum loss in both arms, with power transmissivity t2.
        t2 = 0.7
        n_l = 0.5 * (t2 * math.cosh(2 * r) + 1 - t2)
        c_l = -0.5 * t2 * math.sinh(2 * r)
        covariance = np.array([[n_l, 0, c_l, 0], [0, n_l, 0, -c_l],
                               [c_l, 0, n_l, 0], [0, -c_l, 0, n_l]])
        flip = np.diag([1, 1, 1, -1])
        pt = flip @ covariance @ flip
        omega = np.kron(np.eye(2), [[0, 1], [-1, 0]])
        spectrum = np.sort(np.abs(np.linalg.eigvals(1j * omega @ pt)))[::2]
        e_gauss = float(np.maximum(0.0, -np.log2(2.0 * spectrum)).sum())

        # The balanced sum/difference modes of the PT covariance have isotropic variances.
        expected = [0.5 * (1 - t2 + t2 * math.exp(sign * 2 * r)) for sign in (-1, 1)]
        expected_en = -math.log2(1 - t2 + t2 * math.exp(-2 * r))
        spectrum_error = float(np.max(np.abs(spectrum - expected)))
        en_error = abs(e_gauss - expected_en)
        gauss_ok &= spectrum_error < 1e-9 and en_error < 1e-9
        gauss_rows.append(dict(r=r, transmissivity=t2, pt_min_nu=float(spectrum[0]),
                               E_N_gauss=e_gauss, pt_spectrum=spectrum.tolist(),
                               pt_spectrum_expected=expected, E_N_expected=expected_en,
                               pt_spectrum_max_diff=spectrum_error, E_N_abs_diff=en_error))

    passed = pure_diff < 1e-9 and pure_ln_ge_sv and iso_diff <= 1e-9 and ppt_sep_match and tel_ok and gauss_ok
    metrics = dict(
        paper_reproduced=bool(passed),
        pure_state_max_diff=float(pure_diff),
        pure_EN_ge_vonNeumann=bool(pure_ln_ge_sv),
        isotropic_max_diff=float(iso_diff),
        isotropic_ppt_equals_separable=bool(ppt_sep_match),
        teleportation_bounds_ok=bool(tel_ok),
        isotropic_samples=iso_rows,
        teleportation_samples=tel_rows,
        gaussian_pt_spectrum_ok=bool(gauss_ok),
        gaussian_samples=gauss_rows,
        note="Negativity N = (||rho^{T_A}||_1 - 1)/2; log-negativity E_N in bits (log2).",
    )
    output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2))
    with output.with_name("comparison.csv").open("w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=["m", "p", "F_opt", "F_bound", "chan_fid", "chan_bound"], lineterminator="\n")
        wr.writeheader()
        wr.writerows(tel_rows)
    if plot:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.0))
        for m, col in ((2, "#1f77b4"), (3, "#2ca02c"), (4, "#d62728")):
            sub = [r for r in tel_rows if r["m"] == m]
            ax1.plot([r["p"] for r in sub], [r["F_opt"] for r in sub], "o-", color=col, lw=1.3, label=f"m={m} F_opt")
            ax1.plot([r["p"] for r in sub], [r["F_bound"] for r in sub], "--", color=col, lw=1.1, label=f"m={m} bound")
        ax1.set(xlabel="Singlet weight p", ylabel="Singlet fidelity", title="Vidal-Werner teleportation bound (Eq. 39)")
        ax1.legend(fontsize=7)
        for d in (2, 3, 4):
            weights = np.linspace(0.0, 1.0, 80)
            fs = weights * d + (1 - weights) / d
            gs = weights + (1 - weights) / d
            ax2.plot(fs, [isotropic_negativity_formula(d, f, g) for f, g in zip(fs, gs)],
                     lw=1.3, label=f"d={d}")
        ax2.set(xlabel="f", ylabel="Negativity", title="Isotropic noisy singlets (Eq. 52)")
        ax2.legend(fontsize=8)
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
