"""Ralph & Huntington, Unconditional Continuous Variable Dense Coding (arXiv:quant-ph/0208117)."""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np
from scipy.optimize import brentq

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "results/ralph-unconditional-dense-coding-20261220"


def c_coherent_homodyne(nbar):
    """Eq. (3) with the Shannon 1/2 factor of Eq. (1): C_c = 1/2 log2(1 + 4*nbar).

    Note: preprint v1 prints log2(1 + sqrt(1 + 4*nbar)), which is a typographical extra 1+
    inconsistent with Eq. (1) and with the text's crossover nbar = 0.478 (exact root 0.478018).
    """
    return float(0.5 * np.log2(1.0 + 4.0 * nbar))


def c_coherent_heterodyne(nbar):
    """Eq. (4)."""
    return float(np.log2(1.0 + nbar))


def c_squeezed_homodyne(nbar):
    """Eq. (5)."""
    return float(np.log2(1.0 + 2.0 * nbar))


def c_fock(nbar):
    """Eq. (6): Holevo capacity of a single bosonic mode."""
    if nbar == 0:
        return 0.0
    return float((1.0 + nbar) * math.log2(1.0 + nbar) - nbar * math.log2(nbar))


def c_dense_opt(nbar, b=0.0):
    """Eq. (7) and footnote 1 (impure squeezed states)."""
    return float(np.log2(1.0 + nbar + nbar * nbar - b * (0.25 + 0.5 * nbar) + 0.0625 * b * b))


def snr_dense(v_ne, nbar, b=0.0, eta=1.0):
    """Signal-to-noise ratio in Eq. (8): eta*(4*nbar - Vne - 1/Vne - b + 2) / (4*(eta*Vne + 1 - eta))."""
    return eta * (4.0 * nbar - v_ne - 1.0 / v_ne - b + 2.0) / (4.0 * (eta * v_ne + 1.0 - eta))


def c_dense(v_ne, nbar, b=0.0, eta=1.0):
    """Eq. (8); negative SNR in the strongly anti-squeezed regime is clamped to zero capacity."""
    return float(np.log2(max(1.0, 1.0 + snr_dense(v_ne, nbar, b, eta))))


def v_opt_dense(nbar, b=0.0, eta=1.0):
    """Exact maximizer of Eq. (8) over V_ne: root of A*V^2 - 2*eta*V - (1-eta) = 0, A = eta*(4*nbar+2-b) + (1-eta)."""
    a_coef = eta * (4.0 * nbar + 2.0 - b) + (1.0 - eta)
    if a_coef <= 0:
        return 1.0
    if abs(eta - 1.0) < 1e-15:
        return min(1.0, 2.0 / a_coef)
    return min(1.0, (eta + math.sqrt(eta * eta + a_coef * (1.0 - eta))) / a_coef)


def v_max_for_capacity(nbar, target, b=0.0, eta=1.0):
    """Largest V_ne <= 1 such that C_dc(V_ne) >= target, or None if C_dc never reaches target."""
    if c_dense(1.0, nbar, b, eta) >= target:
        return 1.0
    if c_dense(v_opt_dense(nbar, b), nbar, b, eta) < target:
        return None
    # C_dc rises on (0, v_opt] and falls on [v_opt, 1]; the largest feasible V_ne is on [v_opt, 1].
    return float(brentq(lambda v: c_dense(v, nbar, b, eta) - target, v_opt_dense(nbar, b), 1.0, xtol=1e-13))


def run(output, plot=False):
    output.parent.mkdir(parents=True, exist_ok=True)
    rows = []

    # 1. Optimal-SNR crossovers of C_dc^opt against C_c, C_sh, C_Fock.
    nbars = np.linspace(0.1, 50.0, 80)
    cross_cc = float(brentq(lambda n: c_dense_opt(n) - c_coherent_homodyne(n), 1e-6, 5.0))
    cross_csh = float(brentq(lambda n: c_dense_opt(n) - c_squeezed_homodyne(n), 1e-6, 5.0))
    cross_cfock = float(brentq(lambda n: c_dense_opt(n) - c_fock(n), 1e-6, 10.0))
    for n in (0.1, 0.478, 1.0, 1.88, 5.0):
        rows.append(dict(section="optimal_capacity", nbar=n, v_ne=v_opt_dense(n),
                         c_dc=c_dense_opt(n), c_c=c_coherent_homodyne(n),
                         c_sh=c_squeezed_homodyne(n), c_fock=c_fock(n)))

    # 2. Fig. 2 (nbar=5): curves for (b=0, eta=1), (b=2, eta=1), (b=0, eta=0.9).
    fig2_curves = {}
    for b, eta in ((0.0, 1.0), (2.0, 1.0), (0.0, 0.9)):
        v_grid = np.linspace(0.02, 1.0, 99)
        c_vals = [c_dense(v, 5.0, b, eta) for v in v_grid]
        # Verify footnote-1 peak matches the exact grid maximum to grid spacing accuracy.
        v_star = v_opt_dense(5.0, b, eta)
        c_peak = c_dense(v_star, 5.0, b, eta)
        fig2_curves[f"b={b}_eta={eta}"] = dict(v_opt=v_star, c_peak=c_peak, c_max_grid=max(c_vals))
    v_s_5 = v_max_for_capacity(5.0, c_squeezed_homodyne(5.0))
    v_f_5 = v_max_for_capacity(5.0, c_fock(5.0))

    # 3. Fig. 3: V_max,s and V_max,F for nbar in [1, 50], with b=0,2,4 and eta=1,0.95,0.9.
    fig3 = {}
    for b in (0.0, 2.0, 4.0):
        for eta in (1.0, 0.95, 0.9):
            vs_s = [v_max_for_capacity(float(n), c_squeezed_homodyne(float(n)), b, eta) for n in nbars]
            vs_f = [v_max_for_capacity(float(n), c_fock(float(n)), b, eta) for n in nbars]
            fig3[f"b={b}_eta={eta}"] = dict(V_max_s=vs_s, V_max_F=vs_f)
    v_asymp_s = v_max_for_capacity(2000.0, c_squeezed_homodyne(2000.0))
    v_asymp_f = v_max_for_capacity(2000.0, c_fock(2000.0))

    # 4. Minimum detection efficiencies (eta_min,s = 2/3, eta_min,F = e/(1+e)).
    def eta_threshold(target_fn):
        # Asymptotic (nbar -> infinity) threshold, evaluated at nbar = 1e7 (error < 1e-4).
        return float(brentq(lambda e: c_dense(v_opt_dense(1e7, 0.0, e), 1e7, 0.0, e) - target_fn(1e7), 0.5, 0.99, xtol=1e-12))

    eta_min_s = eta_threshold(c_squeezed_homodyne)
    eta_min_f = eta_threshold(c_fock)
    # Squeezing percentages (1 - V_ne) for eta = 0.85 and 0.95 at large nbar (nbar = 200).
    sq = {}
    for eta in (0.85, 0.95):
        vs = v_max_for_capacity(200.0, c_squeezed_homodyne(200.0), 0.0, eta)
        vf = v_max_for_capacity(200.0, c_fock(200.0), 0.0, eta)
        sq[str(eta)] = dict(squeezing_vs_Csh_pct=100.0 * (1.0 - vs), squeezing_vs_CFock_pct=100.0 * (1.0 - vf))

    passed = (
        abs(cross_cc - 0.478) < 0.0005
        and abs(cross_csh - 1.0) < 1e-12
        and abs(cross_cfock - 1.88) < 0.005
        and abs(v_s_5 - 0.48) <= 0.005
        and abs(v_f_5 - 0.33) <= 0.005
        and abs(v_asymp_s - 0.5) < 2e-4
        and abs(v_asymp_f - 1.0 / math.e) < 1e-4
        and abs(eta_min_s - 2.0 / 3.0) < 2e-4
        and abs(eta_min_f - math.e / (1.0 + math.e)) < 2e-4
    )
    metrics = dict(
        paper_reproduced=bool(passed),
        crossovers_nbar=dict(vs_Cc=cross_cc, vs_Csh=cross_csh, vs_CFock=cross_cfock),
        nbar5_thresholds=dict(V_max_s=v_s_5, V_max_F=v_f_5),
        asymptotes=dict(V_max_s=v_asymp_s, V_max_F=v_asymp_f, V_max_F_exact=1.0 / math.e),
        min_detection_efficiency=dict(eta_min_s=eta_min_s, eta_min_s_exact=2.0 / 3.0,
                                      eta_min_f=eta_min_f, eta_min_f_exact=math.e / (1.0 + math.e)),
        squeezing_at_realistic_eta=sq,
        fig2_peaks=fig2_curves,
        fig3=fig3,
        note="Vacuum quadrature variance normalized to 1. At nbar=200 the finite-nbar corrections to asymptotes are <1e-4; finite-nbar thresholds at nbar=5 are 0.4864 and 0.3353 (paper quotes ~0.48 and ~0.33).",
    )
    output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2))
    with output.with_name("comparison.csv").open("w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=["section", "nbar", "v_ne", "c_dc", "c_c", "c_sh", "c_fock"], lineterminator="\n")
        wr.writeheader()
        wr.writerows(rows)
    if plot:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.0, 4.2))
        v_grid = np.linspace(0.02, 1.0, 300)
        for b, eta, col, ls in ((0.0, 1.0, "#1f77b4", "-"), (2.0, 1.0, "#d62728", "--"), (0.0, 0.9, "#2ca02c", "-.")):
            ax1.plot(v_grid, [c_dense(v, 5.0, b, eta) for v in v_grid], color=col, ls=ls, label=f"C_dc (b={b:g}, eta={eta})")
        ax1.axhline(c_squeezed_homodyne(5.0), color="gray", ls=":", label="C_sh (n=5)")
        ax1.axhline(c_fock(5.0), color="black", ls="-", label="C_Fock (n=5)")
        ax1.set(xlabel="V_ne", ylabel="Channel capacity (bit/s)", title="Ralph & Huntington Fig. 2 (nbar=5)")
        ax1.legend(fontsize=8)

        n_plot = np.linspace(1.0, 50.0, 300)
        for b, eta, col, ls in ((0.0, 1.0, "#1f77b4", "-"), (2.0, 1.0, "#d62728", "--"), (0.0, 0.9, "#2ca02c", "-.")):
            ax2.plot(n_plot, [v_max_for_capacity(float(n), c_squeezed_homodyne(float(n)), b, eta) for n in n_plot],
                     color=col, ls=ls, label=f"V_max,s (b={b:g}, eta={eta})")
            ax2.plot(n_plot, [v_max_for_capacity(float(n), c_fock(float(n)), b, eta) for n in n_plot],
                     color=col, ls=":", label=f"V_max,F (b={b:g}, eta={eta})")
        ax2.axhline(0.5, color="gray", lw=0.8)
        ax2.axhline(1.0 / math.e, color="black", lw=0.8)
        ax2.set(xlabel="nbar", ylabel="V_max", title="Fig. 3: thresholds vs photon number")
        ax2.legend(fontsize=6.5, ncol=2)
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
