"""Olivares, Paris & Bonifacio, PRA 67, 032314 (2003): inconclusive photon subtraction teleportation."""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np
from scipy.optimize import brentq, minimize_scalar

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "results/olivares-ips-teleportation-20261220"


def tau_eff(tau, eta):
    """Eq. (13): effective transmissivity."""
    return 1.0 - eta * (1.0 - tau)


def click_prob(x, te):
    """Eq. (14): p_11(x, tau_eff)."""
    return x * x * (1.0 - te) ** 2 * (1.0 + x * x * te) / ((1.0 - x * x * te) * (1.0 - x * x * te * te))


def fidelity_ips(x, te):
    """Eq. (22): average coherent-state teleportation fidelity with IPS resource."""
    return (0.5 * (1.0 + x) * (1.0 + x * te) * (1.0 - x * x * te) / ((1.0 + x * x * te) * (1.0 + (1.0 - te) * x))
            * (2.0 - 2.0 * x * te + x * x * te) / (2.0 - (2.0 + (1.0 - te) * x) * x * te))


def fidelity_twb(x):
    """Eq. (23): standard twin-beam average fidelity."""
    return 0.5 * (1.0 + x)


def fidelity_ips_series(x, te, n_max=48):
    """Direct evaluation of the Fock-basis double sum in Eq. (21) (with eta=1, tau=tau_eff)."""
    pref = (1.0 - x * x) / (2.0 * click_prob(x, te))
    total = 0.0
    for n in range(n_max):
        for m in range(n_max):
            inner = 0.0
            for h in range(1, min(n, m) + 1):
                for k in range(1, min(n, m) + 1):
                    c = math.sqrt(math.comb(n, h) * math.comb(n, k) * math.comb(m, h) * math.comb(m, k))
                    fac = math.factorial(n + m - h - k) / math.sqrt(
                        math.factorial(n - h) * math.factorial(n - k) * math.factorial(m - h) * math.factorial(m - k))
                    inner += (2.0 * (1.0 - te) / te) ** (h + k) * c * fac
            total += (x * te / 2.0) ** (n + m) * inner
    return pref * total


def diff_number_squeezing(x, te):
    """Eq. (15): normalized variance of n_a - n_b."""
    return ((1.0 - te) * (1.0 - x * x * te * te) ** 2 * (2.0 - x * x - x ** 4 * te)
            / ((1.0 + te) * (1.0 - x * x * te) * (2.0 - x * x * (1.0 + te + te * te) + x ** 6 * te ** 3)))


def thresholds(te):
    x_th = brentq(lambda x: fidelity_ips(x, te) - fidelity_twb(x), 0.01, 0.9999)
    x_23 = brentq(lambda x: fidelity_ips(x, te) - 2.0 / 3.0, 1e-4, 0.9999)
    return float(x_th), float(x_23)


def run(output, plot=False):
    output.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    series_checks = []
    for te in (0.5, 0.8, 0.9):
        for x in (0.2, 0.5):
            fc = fidelity_ips(x, te)
            truncations = [fidelity_ips_series(x, te, n_max=n) for n in (22, 32, 48)]
            series_checks.append(dict(
                te=te, x=x, closed=fc, series=truncations[-1],
                truncations=truncations,
                truncation_diff=abs(truncations[-1] - truncations[-2]),
                diff=abs(fc - truncations[-1]),
            ))
        if te > 0.5:
            xth, x23 = thresholds(te)
            rows.append(dict(tau_eff=te, x_th=xth, x_2_3=x23, always_below_twb=False))
        else:
            gap = lambda x: fidelity_ips(x, te) - fidelity_twb(x)
            peak = minimize_scalar(lambda x: -gap(x), bounds=(1e-10, 1.0 - 1e-10), method="bounded")
            max_gap = -float(peak.fun)
            below = max_gap < 0.0
            rows.append(dict(tau_eff=te, x_th=None, x_2_3=None,
                             max_fidelity_gap=max_gap, always_below_twb=below))
    # x_th curve for Fig. 5
    curve_rows = []
    for te in np.linspace(0.55, 0.99, 45):
        xth, x23 = thresholds(float(te))
        curve_rows.append(dict(tau_eff=float(te), x_th=xth, x_2_3=x23))
    # Asymptotic photon-number variance for tau_eff -> 1: Delta_{a,b} ~ (1 - tau_eff)/2 (below Eq. 15)
    asym_ratio = [diff_number_squeezing(x, 0.999) / (0.5 * 0.001) for x in (0.2, 0.5, 0.8)]

    checks = dict(
        eq21_truncation_and_closed_form=all(c["diff"] < 1e-9 and c["truncation_diff"] < 1e-9 for c in series_checks),
        tau_eff_0_5_below_twb=rows[0]["always_below_twb"],
        fig4_digitized_curve_agreement=False,
        fig5_threshold_order=(all(r["x_th"] > r["x_2_3"] > 0 for r in rows[1:])
                              and abs(rows[1]["x_th"] - 0.56699) < 1e-5
                              and abs(rows[2]["x_th"] - 0.70805) < 1e-5),
        tau_to_1_asymptote=all(abs(v - 1.0) < 0.02 for v in asym_ratio),
    )
    passed = all(checks.values())
    metrics = dict(
        paper_reproduced=bool(passed),
        checks=checks,
        incomplete_main_targets=[name for name, ok in (("Fig. 4 digitized curve comparison", checks["fig4_digitized_curve_agreement"]),
                                                       ("Fig. 5 threshold values/curves", checks["fig5_threshold_order"])) if not ok],
        series_vs_closed_checks=series_checks,
        threshold_checks=rows,
        diff_number_squeezing_tau_to_1_ratio=asym_ratio,
        paper_claims=dict(tau_eff_0_5_always_below_twb=True, tau_eff_0_8_x_th=0.56699, tau_eff_0_9_x_th=0.70805),
        note="Eq. (21) is compared at cutoffs 22, 32, and 48 against Eq. (22); full reproduction requires both closed-form agreement and cutoff convergence below 1e-9.",
    )
    output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2, allow_nan=False))
    with output.with_name("comparison.csv").open("w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=["tau_eff", "x_th", "x_2_3"], lineterminator="\n")
        wr.writeheader()
        for r in curve_rows:
            wr.writerow({k: r[k] for k in ("tau_eff", "x_th", "x_2_3")})
    if plot:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.0))
        xs = np.linspace(0.0, 0.999, 300)
        ax1.plot(xs, fidelity_twb(xs), "k--", lw=1.2, label="TWB (Eq. 23)")
        for te, col in ((0.5, "#777777"), (0.8, "#2ca02c"), (0.9, "#1f77b4"), (0.999, "#d62728")):
            ax1.plot(xs, [fidelity_ips(float(x), te) for x in xs], color=col, lw=1.2, label=f"IPS tau_eff={te}")
        ax1.set(xlabel="TWB parameter x", ylabel="Average fidelity", title="Olivares et al. Fig. 4")
        ax1.legend(fontsize=8)
        tes = [r["tau_eff"] for r in curve_rows]
        ax2.plot(tes, [r["x_th"] for r in curve_rows], "k-", lw=1.3, label="x_th")
        ax2.plot(tes, [r["x_2_3"] for r in curve_rows], "k--", lw=1.2, label="x_{2/3}")
        ax2.axhline(1.0 / 3.0, color="gray", ls="-.", lw=0.9, label="x=1/3")
        ax2.set(xlabel="tau_eff", ylabel="Threshold x", title="Fig. 5: improvement & >2/3 window")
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
