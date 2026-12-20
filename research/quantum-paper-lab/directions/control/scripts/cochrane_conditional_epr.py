"""Cochrane, Ralph & Milburn, PRA 65, 062306 (2002): conditional two-mode squeezed vacuum teleportation."""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np
from scipy.optimize import brentq, minimize_scalar

from dellanno_nongaussian_teleportation import fidelity as cf_fidelity

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "results/cochrane-conditional-epr-20261220"


def entropy_tmsv(lam):
    """Von Neumann entropy (ebits) of standard TMSV with lambda = tanh r."""
    r = math.atanh(lam)
    c2, s2 = math.cosh(r) ** 2, math.sinh(r) ** 2
    return c2 * math.log2(c2) - (s2 * math.log2(s2) if s2 > 0.0 else 0.0)


def entropy_photon_subtracted(lam, n_max=512):
    """Eq. (1): S = -sum p_n log2 p_n with p_n = (1-lam^2)^3/(1+lam^2) * (n+1)^2 lam^{2n}."""
    n = np.arange(n_max)
    p = (1.0 - lam * lam) ** 3 / (1.0 + lam * lam) * (n + 1) ** 2 * lam ** (2 * n)
    p = p[p > 1e-16]
    return float(-np.sum(p * np.log2(p)))


def phase_sum_prob(phi, lam, n_max=512):
    """Eq. (52): joint phase probability P(phi_+) for photon-subtracted EPR state."""
    n = np.arange(n_max)
    amp = np.sum((n + 1) * (lam * np.exp(1j * phi)) ** n)
    return float((1.0 - lam * lam) ** 3 / (1.0 + lam * lam) * abs(amp) ** 2)


def number_phase_fidelity(lam, alpha, k, kind="ps", n_max=60):
    """Eqs. (54)-(63): number-difference/phase-sum teleportation fidelity for coherent input alpha."""
    ns = np.arange(n_max + k + 2)
    c2 = np.exp(-abs(alpha) ** 2) * (alpha ** ns) ** 2 / np.array([math.factorial(int(v)) for v in ns], dtype=float)
    offset = 1 if kind == "pa" else 0
    c_shifted = c2[k + offset:]
    n = np.arange(len(c_shifted))
    if kind == "std":
        w = lam ** (2 * n)
        pk = (1.0 - lam * lam) * np.sum(c_shifted * w)
        num = (1.0 - lam * lam) * (np.sum(c_shifted * lam ** n)) ** 2
    else:
        w = (n + 1) ** 2 * lam ** (2 * n)
        pk = (1.0 - lam * lam) ** 3 / (1.0 + lam * lam) * np.sum(c_shifted * w)
        num = (1.0 - lam * lam) ** 3 / (1.0 + lam * lam) * (np.sum(c_shifted * (n + 1) * lam ** n)) ** 2
    return float(num / pk)


def run(output, plot=False):
    output.parent.mkdir(parents=True, exist_ok=True)
    lam08 = 0.8
    f_std_08 = (1.0 + lam08) / 2.0
    f_ps_08 = cf_fidelity("photon_subtracted", "coherent", math.atanh(lam08))
    f_pa_08 = cf_fidelity("photon_added", "coherent", math.atanh(lam08))

    # Fig. 9: maximum improvement at lambda = 0.37 (~15%) and the >2/3 quantum window.
    res = minimize_scalar(lambda l: (1.0 + l) / 2.0 - cf_fidelity("photon_subtracted", "coherent", math.atanh(l)),
                          bounds=(0.05, 0.95), method="bounded")
    lam_star = float(res.x)
    ps_star = cf_fidelity("photon_subtracted", "coherent", math.atanh(lam_star))
    std_star = (1.0 + lam_star) / 2.0
    rel_gain = (ps_star - std_star) / std_star
    relative = minimize_scalar(
        lambda x: 1 - 2 * cf_fidelity("photon_subtracted", "coherent", math.atanh(x)) / (1+x),
        bounds=(0.05, 0.95), method="bounded")
    # Standard TMSV reaches 2/3 at (1+lam)/2 = 2/3 -> lam = 1/3; photon-subtracted reaches 2/3 earlier.
    lam_ps_23 = brentq(lambda l: cf_fidelity("photon_subtracted", "coherent", math.atanh(l)) - 2.0 / 3.0, 0.05, 0.9)
    window_width = 1.0 / 3.0 - lam_ps_23

    # Fig. 3: entanglement enhancement S_ps > S_std for 0 < lam < 1.
    lams = np.linspace(0.1, 0.95, 30)
    ent_std = [entropy_tmsv(float(l)) for l in lams]
    ent_ps = [entropy_photon_subtracted(float(l)) for l in lams]
    # Fig. 6: joint phase probability at phi=0 grows with lambda, while at phi=pi/2 it decays.
    p0_low, p0_high = phase_sum_prob(0.0, 0.5), phase_sum_prob(0.0, 0.95)
    p90_low, p90_high = phase_sum_prob(math.pi / 2, 0.5), phase_sum_prob(math.pi / 2, 0.95)

    # Figs. 7-8: number-difference/phase-sum protocol at alpha=3, k=0 and k=5.
    np_rows = []
    k0_order_ok, k5_order_ok = True, True
    for lam in (0.5, 0.7, 0.85, 0.95):
        for k in (0, 5):
            fs = number_phase_fidelity(lam, 3.0, k, "std")
            fps = number_phase_fidelity(lam, 3.0, k, "ps")
            fpa = number_phase_fidelity(lam, 3.0, k, "pa")
            np_rows.append(dict(lam=lam, k=k, F_std=fs, F_ps=fps, F_pa=fpa))
            if k == 0 and lam <= 0.86 and not (fpa >= fps - 1e-6 and fps > fs):
                k0_order_ok = False
            if k == 5 and lam >= 0.69 and lam <= 0.86 and not (fps > fpa):
                k5_order_ok = False

    passed = (abs(f_std_08 - 0.9000) <= 5e-5 and abs(f_ps_08 - 0.9246) <= 5e-5
              and abs(lam_star - 0.37) < 0.005 and abs(rel_gain - 0.15) < 0.005
              and window_width > 0.0 and all(p > s for p, s in zip(ent_ps, ent_std))
              and p0_high > 5.0 * p0_low and p90_high < 0.2 * p90_low
              and k0_order_ok and k5_order_ok)
    metrics = dict(
        paper_reproduced=False,
        local_checks_passed=bool(passed),
        incomplete_targets=["Figures 4 and 5 amplitude sweeps", "Full curves in Figures 6–8"],
        coherent_alpha_1_5_lam_0_8=dict(std=f_std_08, photon_subtracted=f_ps_08, photon_added=f_pa_08,
                                        paper_std=0.9000, paper_ps=0.9246),
        fig9_relative_maximum=dict(lam=float(relative.x), rel_gain=float(-relative.fun)),
        fig9_max_improvement=dict(objective="absolute difference", lam=lam_star, ps=ps_star, std=std_star, rel_gain=rel_gain,
                                  lam_ps_at_2_3=lam_ps_23, lam_std_at_2_3=1.0 / 3.0, window_width=window_width),
        entropy_enhancement_min=float(min(p - s for p, s in zip(ent_ps, ent_std))),
        phase_sum_peaking=dict(P0_lam0_5=p0_low, P0_lam0_95=p0_high, P90_lam0_5=p90_low, P90_lam0_95=p90_high),
        number_phase_checks=np_rows,
        note="Coherent-state average fidelities evaluated via the exact characteristic-function BK integral (cross-checked against Dell'Anno et al. resource curves).",
    )
    output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2))
    with output.with_name("comparison.csv").open("w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=["lam", "k", "F_std", "F_ps", "F_pa"], lineterminator="\n")
        wr.writeheader()
        wr.writerows(np_rows)
    if plot:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.0))
        ll = np.linspace(0.05, 0.98, 150)
        ax1.plot(ll, (1 + ll) / 2, "k--", lw=1.2, label="Standard EPR")
        ax1.plot(ll, [cf_fidelity("photon_subtracted", "coherent", math.atanh(float(l))) for l in ll], "r-", lw=1.3, label="Photon-subtracted")
        ax1.axhline(2 / 3, color="gray", ls=":", lw=0.9)
        ax1.axvspan(lam_ps_23, 1 / 3, color="orange", alpha=0.25, label="PS > 2/3 > Std")
        ax1.set(xlabel="Squeezing parameter lambda", ylabel="Average fidelity", title="Cochrane et al. Fig. 9")
        ax1.legend(fontsize=8)
        for k, col in ((0, "#1f77b4"), (5, "#d62728")):
            sub = [r for r in np_rows if r["k"] == k]
            ax2.plot([r["lam"] for r in sub], [r["F_std"] for r in sub], "o--", color=col, alpha=0.6, label=f"Std k={k}")
            ax2.plot([r["lam"] for r in sub], [r["F_ps"] for r in sub], "s-", color=col, label=f"PS k={k}")
            ax2.plot([r["lam"] for r in sub], [r["F_pa"] for r in sub], "^:", color=col, label=f"PA k={k}")
        ax2.set(xlabel="lambda", ylabel="F(k)", title="Figs. 7-8: number-phase protocol (alpha=3)")
        ax2.legend(fontsize=7)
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
