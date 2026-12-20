"""Dell'Anno et al., PRA 76, 022301 (2007): CV teleportation with non-Gaussian resources."""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np
from numpy.polynomial.hermite import hermgauss
from scipy.optimize import minimize_scalar

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "results/dellanno-nongaussian-teleportation-20261220"
GH_X, GH_W = hermgauss(64)
GX, GY = np.meshgrid(GH_X, GH_X)
GW = np.outer(GH_W, GH_W) / math.pi


def xi_transform(alpha1, alpha2, r):
    """Eq. (13) with phi = pi; in the BK map we evaluate chi_12(-lam, -lam*) for EPR correlations."""
    xi1 = alpha1 * math.cosh(r) - alpha2.conj() * math.sinh(r)
    xi2 = alpha2 * math.cosh(r) - alpha1.conj() * math.sinh(r)
    return xi1, xi2


def chi_resource(kind, lam, r, delta=math.pi / 4.0):
    """Characteristic functions Eqs. (12), (11), (14), (15), (23) evaluated at (-lam, -lam*)."""
    xi1, xi2 = xi_transform(-lam, -lam.conj(), r)
    chi_s = np.exp(-0.5 * (np.abs(xi1) ** 2 + np.abs(xi2) ** 2))
    if kind == "gaussian":
        return chi_s
    if kind == "squeezed_number":
        return chi_s * (1.0 - np.abs(xi1) ** 2) * (1.0 - np.abs(xi2) ** 2)
    t = math.tanh(r)
    if kind == "photon_added":
        # phi = pi contributes e^{-i phi} = -1 in Eqs. (14)-(15).
        return chi_s * (t * t + 2.0 * t * np.real(xi1 * xi2) + (1.0 - np.abs(xi1) ** 2) * (1.0 - np.abs(xi2) ** 2)) / (1.0 + t * t)
    if kind == "photon_subtracted":
        return chi_s * (1.0 + 2.0 * t * np.real(xi1 * xi2) + t * t * (1.0 - np.abs(xi1) ** 2) * (1.0 - np.abs(xi2) ** 2)) / (1.0 + t * t)
    if kind == "squeezed_bell":
        c1, c2 = math.cos(delta), math.sin(delta)
        return chi_s * (c1 * c1 + 2.0 * c1 * c2 * np.real(xi1 * xi2) + c2 * c2 * (1.0 - np.abs(xi1) ** 2) * (1.0 - np.abs(xi2) ** 2)) / (c1 * c1 + c2 * c2)
    raise ValueError(kind)


def chi_in_product(input_kind, lam, s=0.8, beta=0.3):
    """chi_in(lam) * chi_in(-lam) divided by the vacuum weight exp(-|lam|^2) already in GW."""
    a2 = np.abs(lam) ** 2
    if input_kind == "coherent":
        return np.ones_like(lam)
    if input_kind == "squeezed":
        xi = lam * math.cosh(s) - lam.conj() * math.sinh(s)
        xi_neg = (-lam) * math.cosh(s) - (-lam.conj()) * math.sinh(s)
        return np.exp(-0.5 * (np.abs(xi) ** 2 + np.abs(xi_neg) ** 2) + a2)
    if input_kind == "fock1":
        return (1.0 - a2) ** 2
    if input_kind == "photon_added_coherent":
        im_pos = np.imag(lam * beta)
        im_neg = np.imag((-lam) * beta)
        f_pos = (1.0 + beta * beta - a2 + 2j * im_pos) / (1.0 + beta * beta)
        f_neg = (1.0 + beta * beta - a2 + 2j * im_neg) / (1.0 + beta * beta)
        return f_pos * f_neg
    if input_kind == "squeezed_fock":
        xi = lam * math.cosh(s) - lam.conj() * math.sinh(s)
        xi_neg = (-lam) * math.cosh(s) - (-lam.conj()) * math.sinh(s)
        return np.exp(-0.5 * (np.abs(xi) ** 2 + np.abs(xi_neg) ** 2) + a2) * (1.0 - np.abs(xi) ** 2) * (1.0 - np.abs(xi_neg) ** 2)
    raise ValueError(input_kind)


def fidelity(kind, input_kind, r, delta=math.pi / 4.0):
    lam = GX + 1j * GY
    integrand = chi_in_product(input_kind, lam) * chi_resource(kind, lam, r, delta)
    return float(np.real(np.sum(GW * integrand)))


def fidelity_coherent_analytic(r, delta):
    """Closed-form Gaussian integral of Eq. (9) for coherent input and squeezed Bell-like resource."""
    q = math.exp(-2.0 * r)
    a = 1.0 + q
    c1, c2 = math.cos(delta), math.sin(delta)
    return (c1 * c1 / a + 2.0 * c1 * c2 * q / (a * a)
            + c2 * c2 * (1.0 / a - 2.0 * q / (a * a) + 2.0 * q * q / (a * a * a))) / (c1 * c1 + c2 * c2)


def delta_opt_coherent(r):
    """Eq. (25)."""
    return 0.5 * math.atan(1.0 + math.exp(-2.0 * r))


def delta_opt_fock(r):
    """Eq. (26)."""
    if r < 1e-9:
        return math.pi / 4.0
    e2 = math.exp(2.0 * r)
    return 0.5 * math.atan(q_safe(e2) / (3.0 * (e2 - 1.0) ** 2))


def q_safe(e2):
    return (1.0 / e2) * (1.0 - e2 + e2 * e2 + 3.0 * e2 ** 3)


def check_optimal_angles():
    rows = []
    for r in (0.1, 0.4, 0.8, 1.3):
        num_c = minimize_scalar(lambda d: -fidelity_coherent_analytic(r, d), bounds=(0.01, 1.5), method="bounded").x
        ana_c = delta_opt_coherent(r)
        num_f = minimize_scalar(lambda d: -fidelity("squeezed_bell", "fock1", r, d), bounds=(0.01, 1.5), method="bounded").x
        ana_f = delta_opt_fock(r)
        rows.append(dict(r=r, delta_c_num=float(num_c), delta_c_paper=ana_c, diff_c=float(num_c - ana_c),
                         delta_f_num=float(num_f), delta_f_paper=ana_f, diff_f=float(num_f - ana_f)))
    return rows


def run(output, plot=False):
    output.parent.mkdir(parents=True, exist_ok=True)
    kinds = ("gaussian", "squeezed_number", "photon_added", "photon_subtracted")
    inputs = (("coherent", "fig3_I"), ("squeezed", "fig3_II"), ("fock1", "fig4_I"), ("photon_added_coherent", "fig4_II"))
    curve_rows = []
    summary = []
    for inp, panel in inputs:
        for kind in kinds:
            vals = [fidelity(kind, inp, r) for r in np.linspace(0.0, 3.0, 31)]
            for r, val in zip(np.linspace(0.0, 3.0, 31), vals):
                curve_rows.append(dict(panel=panel, input=inp, resource=kind, r=float(r), F=val))
            summary.append(dict(panel=panel, input=inp, resource=kind, F_at_0=vals[0], F_at_0_5=vals[5], F_at_1=vals[10], F_at_2=vals[20]))

    # Ordering checks from the text: photon-subtracted best at r in [0,1]; squeezed-number worst;
    # photon-added only modestly above Gaussian around r ~ 1.
    ordering = {}
    for inp, _ in inputs:
        rs = np.linspace(0.0, 1.0, 21)
        f_sub = np.array([fidelity("photon_subtracted", inp, r) for r in rs])
        f_num = np.array([fidelity("squeezed_number", inp, r) for r in rs])
        f_gau = np.array([fidelity("gaussian", inp, r) for r in rs])
        f_add = np.array([fidelity("photon_added", inp, r) for r in rs])
        ordering[inp] = dict(sub_best=bool(np.all(f_sub >= np.maximum.reduce([f_num, f_gau, f_add]) - 1e-9)),
                             num_worst=bool(np.all(f_num <= np.minimum.reduce([f_sub, f_gau, f_add]) + 1e-9)))

    # Optimized squeezed Bell-like resource: Eq. (25), Eq. (26), and >50% relative gain at small r (Fig. 8).
    ang_rows = check_optimal_angles()
    rel_gain_coh = []
    for r in np.linspace(0.02, 1.0, 25):
        f_opt = fidelity_coherent_analytic(r, delta_opt_coherent(r))
        f_ref = fidelity("gaussian", "coherent", r)
        rel_gain_coh.append((float(r), float((f_opt - f_ref) / f_ref)))
    max_gain_low_r = max(g for r, g in rel_gain_coh if r <= 0.5)
    f_opt_fock_0 = fidelity("squeezed_bell", "fock1", 0.0, delta_opt_fock(0.0))
    f_ref_fock_0 = fidelity("gaussian", "fock1", 0.0)
    rel_gain_fock_0 = (f_opt_fock_0 - f_ref_fock_0) / f_ref_fock_0
    rel_gain_fock_max = max(
        (fidelity("squeezed_bell", "fock1", r, delta_opt_fock(r)) - fidelity("gaussian", "fock1", r)) / fidelity("gaussian", "fock1", r)
        for r in np.linspace(0.02, 0.5, 20)
    )

    passed = (all(v["sub_best"] and v["num_worst"] for v in ordering.values())
              and max(abs(x["diff_c"]) for x in ang_rows) < 2e-5
              and max(abs(x["diff_f"]) for x in ang_rows) < 2e-4
              and max(rel_gain_fock_max, max_gain_low_r) > 0.5)
    metrics = dict(
        paper_reproduced=False,
        local_checks_passed=bool(passed),
        ordering_checks=ordering,
        optimal_angle_checks=ang_rows,
        max_relative_gain_coherent_r_le_0_5=max_gain_low_r,
        relative_gain_fock1_at_r0=rel_gain_fock_0,
        max_relative_gain_fock1_r_le_0_5=float(rel_gain_fock_max),
        curve_summary=summary,
        note="Characteristic-function integrals Eqs. (8)-(23) evaluated by 64x64 Gauss-Hermite quadrature; coherent input also in closed form.",
    )
    output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2))
    with output.with_name("comparison.csv").open("w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=["panel", "input", "resource", "r", "F"], lineterminator="\n")
        wr.writeheader()
        wr.writerows(curve_rows)
    if plot:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, axes = plt.subplots(1, 3, figsize=(13.0, 3.8))
        rs = np.linspace(0.0, 3.0, 121)
        styles = [("gaussian", "k-", "Squeezed vac."), ("squeezed_number", "b--", "Squeezed |1,1>"),
                  ("photon_added", "g-.", "Photon-added"), ("photon_subtracted", "m:", "Photon-subtracted")]
        for ax, (inp, title) in zip(axes, (("coherent", "Fig. 3 I: coherent input"), ("squeezed", "Fig. 3 II: squeezed s=0.8"), ("fock1", "Fig. 4 I: Fock |1> input"))):
            for kind, st, lab in styles:
                ax.plot(rs, [fidelity(kind, inp, r) for r in rs], st, lw=1.2, label=lab)
            if inp == "coherent":
                ax.plot(rs, [fidelity_coherent_analytic(r, delta_opt_coherent(r)) for r in rs], "r-", lw=1.4, label="Opt. Bell-like")
            ax.set(xlabel="r", ylabel="Fidelity", title=title, ylim=(0.2, 1.02))
            ax.legend(fontsize=7)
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
