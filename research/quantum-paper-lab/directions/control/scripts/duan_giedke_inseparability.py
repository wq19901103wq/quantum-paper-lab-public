"""Duan, Giedke, Cirac & Zoller, PRL 84, 2722 (2000): inseparability criterion for CV systems."""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "results/duan-giedke-inseparability-20261220"


def dgcz_variance(n, c, cp, a=1.0):
    """Total variance of u = |a| x1 + x2/a, v = |a| p1 - p2/a (with c, cp correlations in standard form I).

    In [x,p]=i units, single-mode vacuum variance is 1/2. For symmetric standard form n=m,
    <x1^2>=<x2^2>=<p1^2>=<p2^2>=n/2, <x1 x2>=c/2, <p1 p2>=cp/2.
    """
    vu = a * a * n / 2.0 + n / (2.0 * a * a) + (2.0 * a / abs(a)) * (c / 2.0)
    vv = a * a * n / 2.0 + n / (2.0 * a * a) - (2.0 * a / abs(a)) * (cp / 2.0)
    return float(vu + vv)


def dgcz_bound(a=1.0):
    """Eq. (3): separable bound a^2 + 1/a^2 in [x,p]=i units."""
    return a * a + 1.0 / (a * a)


def simon_symplectic_eigenvalue(n, c, cp):
    """Smallest PT symplectic eigenvalue in [x,p]=i units (vacuum = 1/2)."""
    # V = 1/2 [[n,0,c,0],[0,n,0,cp],[c,0,n,0],[0,cp,0,n]]
    V = 0.5 * np.array([[n, 0, c, 0], [0, n, 0, cp], [c, 0, n, 0], [0, cp, 0, n]])
    a, b, g = V[:2, :2], V[2:, 2:], V[:2, 2:]
    detA, detB, detG, detV = np.linalg.det(a), np.linalg.det(b), np.linalg.det(g), np.linalg.det(V)
    Delta = detA + detB - 2.0 * detG
    nu2 = 0.5 * (Delta - math.sqrt(max(0.0, Delta * Delta - 4.0 * detV)))
    return math.sqrt(max(0.0, nu2))


def thermal_loss_crit_time(r, eta, n_bar):
    """Eq. (20): critical transmission time t_crit = 1/(2 eta) ln(1 + (1 - e^{-2r})/(2 n_bar))."""
    return math.log(1.0 + (1.0 - math.exp(-2.0 * r)) / (2.0 * n_bar)) / (2.0 * eta)


def run(output, plot=False):
    output.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    # 1. Lossy TMSV under thermal noise: n = cosh(2r) T^2 + (2 n_bar + 1)(1 - T^2), c = -c' = sinh(2r) T^2,
    # where T^2 = exp(-2 eta t). Compare DGCZ violation with PPT criterion nu_tilde < 1/2.
    r_plot = 1.0
    eta = 0.05
    for n_bar in (0.0, 0.1, 1.0, 5.0):
        tc = thermal_loss_crit_time(r_plot, eta, n_bar) if n_bar > 0 else None
        for t in (0.0, 0.5, 1.0, 2.0, 4.0, 8.0):
            T2 = math.exp(-2.0 * eta * t)
            n = math.cosh(2 * r_plot) * T2 + (2 * n_bar + 1.0) * (1.0 - T2)
            c = -math.sinh(2 * r_plot) * T2
            var_a1 = dgcz_variance(n, c, -c, a=1.0)
            nu_pt = simon_symplectic_eigenvalue(n, c, -c)
            dgcz_ent = var_a1 < dgcz_bound(1.0)
            ppt_ent = nu_pt < 0.5
            rows.append(dict(n_bar=n_bar, t=t, t_crit=tc, dgcz_var=var_a1, nu_pt=nu_pt,
                             dgcz_entangled=bool(dgcz_ent), ppt_entangled=bool(ppt_ent)))

    # Asymmetric lossy TMSV subset of standard form II. The partial
    # transpose makes q and p blocks identical. Test the smaller eigenvalue.
    asymmetric = []
    for r_sq in (0.3, 0.8, 1.2):
        for t in np.linspace(0.0, 10.0, 41):
            u, v = math.exp(-0.1*t), math.exp(-0.2*t)
            n = math.cosh(2*r_sq)*u + 3*(1-u)
            m = math.cosh(2*r_sq)*v + 3*(1-v)
            c = -math.sinh(2*r_sq)*math.sqrt(u*v)
            a2 = math.sqrt((m-1) / (n-1))
            gap = a2*n + m/a2 + 2*c - dgcz_bound(math.sqrt(a2))
            nu = np.linalg.eigvalsh([[n, c], [c, m]])[0] / 2
            asymmetric.append(dict(t=float(t), r=r_sq, a=math.sqrt(a2),
                                   gap=gap, pt_min=float(nu)))
    asym_ok = all((r["gap"] < 0) == (r["pt_min"] < 0.5) for r in asymmetric)

    # 3. Separable Gaussian states always satisfy the DGCZ bound (300 random mixtures of product squeezed states).
    rng = np.random.default_rng(20261220)
    sep_margins = []
    for _ in range(300):
        a = float(rng.uniform(0.3, 3.0))
        # Independent squeezed thermal modes plus correlated classical displacements.
        r1, r2 = rng.uniform(-1.5, 1.5, size=2)
        scale = np.repeat(rng.uniform(0.5, 3.5, size=2), 2)
        local = np.diag(scale * np.exp([2*r1, -2*r1, 2*r2, -2*r2]))
        shifts = rng.normal(size=(4, 2))
        cov = local + shifts @ shifts.T
        u, v = np.array([a, 0, 1/a, 0]), np.array([0, a, 0, -1/a])
        sep_margins.append(float(u @ cov @ u + v @ cov @ v - dgcz_bound(a)))
    sep_ok = min(sep_margins) >= -1e-12
    critical_errors = []
    for nb in (0.1, 1.0, 5.0):
        tc = thermal_loss_crit_time(r_plot, eta, nb)
        t2 = math.exp(-2*eta*tc)
        n = math.cosh(2*r_plot)*t2 + (2*nb+1)*(1-t2)
        c = -math.sinh(2*r_plot)*t2
        critical_errors.append(abs(simon_symplectic_eigenvalue(n, c, -c) - .5))

    agree = all(r["dgcz_entangled"] == r["ppt_entangled"] for r in rows)
    large_nbar_ratio = thermal_loss_crit_time(1.0, eta, 100.0) / ((1.0 - math.exp(-2.0)) / (4.0 * eta * 100.0))
    higher_ratio = thermal_loss_crit_time(1.0, eta, 1000.0) / ((1.0 - math.exp(-2.0)) / (4.0 * eta * 1000.0))
    passed = 0.99 < large_nbar_ratio < higher_ratio < 1.0 and agree and asym_ok and sep_ok and max(critical_errors) < 1e-9
    metrics = dict(
        paper_reproduced=bool(passed),
        dgcz_vs_ppt_agreement=bool(agree and asym_ok),
        separable_states_satisfy_bound=bool(sep_ok),
        higher_nbar_ratio=float(higher_ratio),
        critical_pt_max_error=max(critical_errors),
        separable_min_margin=min(sep_margins), separable_count=len(sep_margins),
        large_nbar_asymptotic_ratio=float(large_nbar_ratio),
        rows=rows, asymmetric_loss=asymmetric,
        note="Units [x,p]=i (vacuum variance 1/2); separable bound at a=1 is 2. Thermal-loss TMSV matches Eq. (20) and PPT necessity/sufficiency.",
    )
    output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2))
    with output.with_name("comparison.csv").open("w", newline="") as f:
        cols = ["n_bar", "t", "t_crit", "dgcz_var", "nu_pt", "dgcz_entangled", "ppt_entangled"]
        wr = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
        wr.writeheader()
        for r in rows:
            wr.writerow({k: r[k] for k in cols})
    if plot:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.0))
        eta_ts = np.linspace(0, 0.3, 200)
        for nb, col in ((0.0, "#1f77b4"), (0.1, "#2ca02c"), (1.0, "#ff7f0e"), (5.0, "#d62728")):
            vs = []
            for eta_t in eta_ts:
                T2 = math.exp(-2 * eta_t)
                n = math.cosh(2 * r_plot) * T2 + (2 * nb + 1) * (1 - T2)
                vs.append(dgcz_variance(n, -math.sinh(2 * r_plot) * T2, math.sinh(2 * r_plot) * T2, 1.0))
            ax1.plot(eta_ts, vs, color=col, lw=1.3, label=f"n_bar={nb}")
        ax1.axhline(2.0, color="k", ls="--", label="Separable bound (=2)")
        ax1.set(xlabel="Transmission time eta*t", ylabel="Total EPR variance", title="DGCZ criterion on lossy TMSV")
        ax1.legend(fontsize=8)
        nbs = np.logspace(-2, 2, 100)
        tcrit = [thermal_loss_crit_time(1.0, eta, float(nb)) * eta for nb in nbs]
        ax2.loglog(nbs, tcrit, "b-", lw=1.3, label="Exact eta*t_crit (Eq. 20)")
        ax2.loglog(nbs, (1 - math.exp(-2.0)) / (4.0 * nbs), "r--", lw=1.1, label="Large n_bar approx")
        ax2.set(xlabel="Mean thermal photon number n_bar", ylabel="eta * t_crit", title="Thermal decoherence time")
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
