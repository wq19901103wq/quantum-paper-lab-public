"""Parker, Bose & Plenio, PRA 61, 032305 (2000): CV entanglement quantification and purification."""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "results/parker-cv-entanglement-20261220"


def gaussian_entanglement_exact(alpha, beta):
    """Eqs. (40)-(42): 2r = arcsinh(1/(alpha*beta)), binary von Neumann entropy."""
    r = 0.5 * math.asinh(1.0 / (alpha * beta))
    c2, s2 = math.cosh(r) ** 2, math.sinh(r) ** 2
    return c2 * math.log2(c2) - s2 * math.log2(s2)


def gaussian_kernel_entanglement(alpha, beta, n=140, delta=0.04):
    """Eqs. (29)-(35): rectangle-rule discretization of the integral kernel eigenvalues and trace."""
    P = 2.0 * alpha * alpha * beta * beta
    g = np.arange(-n, n + 1) * delta
    X, Y = np.meshgrid(g, g)
    K = np.exp(-(1.0 + P) * (X ** 2 + Y ** 2) + 2.0 * X * Y) * delta
    trace_num = float(np.sum(np.diag(K)))
    trace_ana = math.sqrt(math.pi) / (2.0 * alpha * beta)
    ev = np.linalg.eigvalsh(K)
    ev = ev[ev > 1e-13]
    ev = ev / np.sum(ev)
    ent = float(-np.sum(ev * np.log2(ev)))
    return ent, trace_num, trace_ana


def swap_P_gaussian(alpha, beta):
    """Eq. (44): g(a,b) = a^4 + a^2 b^2 + 1; P_swap = 2[g(a,b)g(b,a)-1], P_0 = 2 a^4."""
    ga = alpha ** 4 + alpha * alpha * beta * beta + 1.0
    gb = beta ** 4 + alpha * alpha * beta * beta + 1.0
    return 2.0 * (ga * gb - 1.0), 2.0 * alpha ** 4


def cat_entanglement(A0, d, n=260, L=6.5):
    """Von Neumann entropy of the reduced kernel for Eq. (23) with real A0, A1 = sqrt(1-A0^2)."""
    A1 = math.sqrt(max(0.0, 1.0 - A0 * A0))
    x = np.linspace(-L, L, n)
    dx = x[1] - x[0]
    psi = (A0 * np.exp(-(x[:, None] - d) ** 2 - (x[None, :] + d) ** 2)
           + A1 * np.exp(-(x[:, None] + d) ** 2 - (x[None, :] - d) ** 2))
    psi /= math.sqrt(np.sum(psi * psi) * dx * dx)
    ev = np.linalg.eigvalsh(psi @ psi.T * (dx * dx))
    ev = ev[ev > 1e-14]
    return float(-np.sum(ev * np.log2(ev)))


def swapped_cat_entanglement_a0b0(A0, d, n=260, L=7.0):
    """Eq. (47) at mu = a = b = 0 (outer-branch overlap factor exp(-2 d^2) as printed in Eq. (47))."""
    A1 = math.sqrt(max(0.0, 1.0 - A0 * A0))
    x = np.linspace(-L, L, n)
    dx = x[1] - x[0]
    psi = (A0 * A0 * math.exp(-2.0 * d * d) * np.exp(-(x[:, None] - d) ** 2 - (x[None, :] + d) ** 2)
           + A0 * A1 * np.exp(-(x[:, None] - d) ** 2 - (x[None, :] - d) ** 2)
           + A1 * A0 * np.exp(-(x[:, None] + d) ** 2 - (x[None, :] + d) ** 2)
           + A1 * A1 * math.exp(-2.0 * d * d) * np.exp(-(x[:, None] + d) ** 2 - (x[None, :] - d) ** 2))
    psi /= math.sqrt(np.sum(np.abs(psi) ** 2) * dx * dx)
    ev = np.linalg.eigvalsh(psi @ psi.conj().T * (dx * dx))
    ev = ev[ev > 1e-14]
    return float(-np.sum(ev * np.log2(ev)))


def run(output, plot=False):
    output.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    # Gaussian entanglement vs product alpha*beta
    gauss_rows = []
    for ab in (0.5, 0.6, 0.7, 0.85, 1.0):
        e_ana = gaussian_entanglement_exact(ab, ab)
        e_num, tr_num, tr_ana = gaussian_kernel_entanglement(ab, ab)
        p_swap, p0 = swap_P_gaussian(ab, ab)
        gauss_rows.append(dict(alpha=ab, beta=ab, E_analytic=e_ana, E_kernel=e_num,
                               trace_numeric=tr_num, trace_analytic=tr_ana, P_swap=p_swap, P_0=p0))
        rows.append(dict(kind="gaussian", p1=ab, p2=ab, value=e_num, reference=e_ana))

    # Cat states: max at |A0|^2 = 1/2 and monotone increase with d toward H2(|A0|^2)
    cat_rows = []
    for d in (0.5, 1.0, 1.5, 2.5):
        vals = [cat_entanglement(A0, d) for A0 in (math.sqrt(0.1), math.sqrt(0.3), math.sqrt(0.5))]
        cat_rows.append(dict(d=d, E_A0sq_0_1=vals[0], E_A0sq_0_3=vals[1], E_A0sq_0_5=vals[2]))
        rows.append(dict(kind="cat", p1=d, p2=0.5, value=vals[2], reference=vals[2]))
    h2_03 = -0.3 * math.log2(0.3) - 0.7 * math.log2(0.7)
    asym_d5 = cat_entanglement(math.sqrt(0.3), 5.0)
    exact_d1_half = cat_entanglement(math.sqrt(0.5), 1.0)

    # Purification by swapping (Eq. 47): outer branches suppressed by exp(-2 d^2), middle branches equalize
    swap_rows = []
    for d in (1.0, 1.5, 2.0, 3.0):
        e0 = cat_entanglement(math.sqrt(0.3), d)
        es = swapped_cat_entanglement_a0b0(math.sqrt(0.3), d)
        swap_rows.append(dict(d=d, E_initial=e0, E_swapped_a0b0=es, gain=es - e0))

    gauss_ok = (max(abs(r["E_analytic"] - r["E_kernel"]) for r in gauss_rows) <= 1e-3
                and max(abs(r["trace_numeric"] - r["trace_analytic"]) for r in gauss_rows) < 1e-3
                and all(r["P_swap"] >= r["P_0"] for r in gauss_rows))
    cat_ok = (all(r["E_A0sq_0_5"] > r["E_A0sq_0_1"] and r["E_A0sq_0_5"] > r["E_A0sq_0_3"] for r in cat_rows)
              and abs(asym_d5 - h2_03) < 1e-9)
    swap_ok = all(r["E_swapped_a0b0"] > r["E_initial"] for r in swap_rows)
    passed = gauss_ok and cat_ok and swap_ok
    metrics = dict(
        paper_reproduced=False,
        local_checks_passed=bool(passed),
        gaussian_checks=gauss_rows,
        cat_symmetry_checks=cat_rows,
        cat_large_d_asymptote=dict(d=5.0, E_numeric=asym_d5, H2_0_3=h2_03),
        paper_0_881_note=dict(exact_grid_A0sq_0_5_d1=exact_d1_half, paper_quoted=0.881),
        cat_swapping_purification=swap_rows,
        note=("Eq. (47) uses exp(-2 d^2) on the (0,0) and (1,1) branches as printed in the paper; "
              "the '+' sign on 2 d^2 delta_jk in Eq. (45) is inconsistent with Eq. (47) and the large-d limit."),
    )
    output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2))
    with output.with_name("comparison.csv").open("w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=["kind", "p1", "p2", "value", "reference"], lineterminator="\n")
        wr.writeheader()
        wr.writerows(rows)
    if plot:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.0))
        ds = [r["d"] for r in cat_rows]
        for key, lab in (("E_A0sq_0_1", "|A0|^2=0.1"), ("E_A0sq_0_3", "|A0|^2=0.3"), ("E_A0sq_0_5", "|A0|^2=0.5")):
            ax1.plot(ds, [r[key] for r in cat_rows], "o-", lw=1.2, label=lab)
        ax1.set(xlabel="d", ylabel="Entanglement (ebits)", title="Parker et al. Fig. 2: two-mode cat states")
        ax1.legend(fontsize=8)
        sd = [r["d"] for r in swap_rows]
        ax2.plot(sd, [r["E_initial"] for r in swap_rows], "k--", lw=1.2, label="Initial cat (|A0|^2=0.3)")
        ax2.plot(sd, [r["E_swapped_a0b0"] for r in swap_rows], "r-o", lw=1.3, label="Swapped a=b=0 (Eq. 47)")
        ax2.axhline(1.0, color="gray", ls=":", lw=0.8)
        ax2.set(xlabel="d", ylabel="Entanglement (ebits)", title="Cat-state purification by swapping")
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
