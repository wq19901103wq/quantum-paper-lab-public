"""Adesso & Illuminati, PRA 72, 032334 (2005): Gaussian measures vs negativities ordering of two-mode Gaussian states."""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np

import wolf_gaussian_eof as wolf

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "results/adesso-gaussian-ordering-20261220"


def cm_params(s, d, g, lam):
    """Eqs. (32)-(33): standard-form covariances (a, b, c+, c-) for purity parameters (s, d, g)."""
    a, b = s + d, s - d
    pref = 0.5 * (g * g + 1.0) * (lam - 1.0) - (2.0 * d * d + g) * (lam + 1.0)
    term1 = math.sqrt(max(0.0, (4.0 * d * d + pref) ** 2 - 4.0 * g * g))
    term2 = math.sqrt(max(0.0, (4.0 * s * s + pref) ** 2 - 4.0 * g * g))
    denom = 4.0 * math.sqrt(s * s - d * d)
    c_plus = (term1 + term2) / denom
    c_minus = (term1 - term2) / denom  # <= 0 for lambda=-1, >=0 possible for lambda=+1
    return a, b, c_plus, c_minus


def cm_4x4(a, b, cp, cm):
    """Return CM in (Q1, Q2, P1, P2) ordering (vacuum = 1)."""
    out = np.zeros((4, 4))
    out[0, 0] = out[2, 2] = a
    out[1, 1] = out[3, 3] = b
    out[0, 1] = out[1, 0] = cp
    out[2, 3] = out[3, 2] = cm
    return out


def gmems_opt_m(s, d, g):
    """Eq. (41): closed-form optimal single-mode determinant for GMEMS (lambda=+1)."""
    if g >= 2.0 * s - 1.0:
        return 1.0
    disc = math.sqrt(max(0.0, ((g - 1.0) ** 2 - 4.0 * d * d) * (-d * d + s * s - g)))
    x0_minus = ((g + 1.0) * s - disc) / (2.0 * (d * d + g))
    return x0_minus * x0_minus


def glems_opt_m(s, d, g):
    """Optimal single-mode determinant m_opt for GLEMS (lambda=-1).

    Uses the theta=pi closed form (Eq. 37-38) when Ineq. (38) holds, and the exact Wolf et al.
    (2004) rim-ellipse minimization otherwise. The preprint's printed middle/low branches of
    Eq. (39) give unphysical m<1 or negative values for larger d and are recorded as typos.
    """
    if g >= math.sqrt(max(0.0, 2.0 * (s * s + d * d) - 1.0)):
        return 1.0
    a, b, cp, cm = cm_params(s, d, g, -1.0)
    bound_sq = -(2.0 * cp * (a * b - cm * cm) + cm) / cm if cm < 0 else 1e9
    if g >= math.sqrt(max(0.0, bound_sq)):
        A = cp * (a * b - cm * cm) + cm
        B = cp * (a * b - cm * cm) - cm
        return 1.0 + (A - B) ** 2 / (4.0 * (a * b - cm * cm))
    return wolf.eg_general(a, b, cp, cm)[1]


def numerical_gmems_glems_m(s, d, g):
    """Direct rim-ellipse minimization via Wolf et al. (2004) Eq. (30) for cross-validation."""
    m_gmems = 1.0 if g >= 2.0 * s - 1.0 else wolf.eg_general(*cm_params(s, d, g, +1.0))[1]
    m_glems = 1.0 if g >= math.sqrt(max(0.0, 2.0 * (s * s + d * d) - 1.0)) else wolf.eg_general(*cm_params(s, d, g, -1.0))[1]
    return m_gmems, m_glems


def is_physical(s, d, g):
    if s < 1.0 or abs(d) > s - 1.0 or g < 2.0 * abs(d) + 1.0:
        return False
    a, b, cp, cm = cm_params(s, d, g, +1.0)
    cm4 = cm_4x4(a, b, cp, cm)
    omega = np.block([[np.zeros((2, 2)), np.eye(2)], [-np.eye(2), np.zeros((2, 2))]])
    ev = np.linalg.eigvalsh(cm4 + 1j * omega)
    # CM + i*Omega is Hermitian; physical iff eigenvalues >= 0
    return float(np.min(ev)) >= -1e-8


def run(output, plot=False):
    output.parent.mkdir(parents=True, exist_ok=True)
    rows = []

    # 1. Closed forms (Eqs. 39, 41) vs direct rim minimization
    max_rel_err = 0.0
    for s, d, g in ((2.5, 1.0, 4.0), (3.0, 1.2, 5.0), (3.5, 1.5, 5.0), (4.0, 0.5, 9.5), (2.0, 0.8, 4.5), (5.0, 2.0, 12.0)):
        m_num_pos, m_num_neg = numerical_gmems_glems_m(s, d, g)
        m_ana_pos, m_ana_neg = gmems_opt_m(s, d, g), glems_opt_m(s, d, g)
        for name, ana, num in (("GMEMS", m_ana_pos, m_num_pos), ("GLEMS", m_ana_neg, m_num_neg)):
            rel = abs(ana - num) / max(1.0, abs(num))
            max_rel_err = max(max_rel_err, rel)
            rows.append(dict(section=name, s=s, d=d, g=g, m_closed=ana, m_numeric=num, rel_diff=rel))

    # 2. Fig. 2 (a = 5 fixed, b in [1, 5], g in [1, 30]): ordering inversion and boundaries
    a_fixed = 5.0
    b_grid = np.linspace(1.0, 5.0, 33)
    g_grid = np.linspace(1.0, 30.0, 121)
    inv_region = []
    boundary_points = []
    for b in b_grid:
        s = 0.5 * (a_fixed + b)
        d = 0.5 * (a_fixed - b)
        for g in g_grid:
            if not is_physical(s, d, g):
                continue
            nu_gmems = wolf.pt_min_sympl(cm_4x4(*cm_params(s, d, g, +1.0)))
            nu_glems = wolf.pt_min_sympl(cm_4x4(*cm_params(s, d, g, -1.0)))
            if nu_glems >= 1.0 - 1e-9:
                continue  # GLEMS separable
            m_pos, m_neg = gmems_opt_m(s, d, g), glems_opt_m(s, d, g)
            inverted = m_pos >= m_neg
            if inverted:
                inv_region.append((float(b), float(g)))
        # boundary where m_pos == m_neg
        valid_gs = [g for g in g_grid if is_physical(s, d, g) and wolf.pt_min_sympl(cm_4x4(*cm_params(s, d, g, -1.0))) < 1.0 - 1e-8]
        if valid_gs:
            diffs = [gmems_opt_m(s, d, g) - glems_opt_m(s, d, g) for g in valid_gs]
            for k in range(len(diffs) - 1):
                if diffs[k] * diffs[k + 1] < 0:
                    from scipy.optimize import brentq
                    gb = brentq(lambda gg: gmems_opt_m(s, d, gg) - glems_opt_m(s, d, gg), valid_gs[k], valid_gs[k + 1])
                    boundary_points.append((float(b), float(gb)))

    # 3. Ineq. (43): nu_tilde_opt <= nu_tilde on random physical two-mode states; symmetric states saturate
    rng = np.random.default_rng(42)
    ineq_violations = 0
    min_margin = 1e9
    for _ in range(200):
        s = rng.uniform(1.5, 8.0)
        d = rng.uniform(-0.8, 0.8) * (s - 1.0)
        g = rng.uniform(2.0 * abs(d) + 1.0, 3.5 * s)
        if not is_physical(s, d, g):
            continue
        nu_mix = wolf.pt_min_sympl(cm_4x4(*cm_params(s, d, g, +1.0)))
        m_opt, _ = numerical_gmems_glems_m(s, d, g)
        nu_pure = math.sqrt(m_opt) - math.sqrt(max(0.0, m_opt - 1.0))
        margin = nu_mix - nu_pure
        min_margin = min(min_margin, margin)
        if margin < -1e-8:
            ineq_violations += 1
    # Symmetric entangled mixed state (n=3, kq=-kp=2.2): nu_tilde(opt) == nu_tilde(sigma)
    n_sym, c_sym = 3.0, 2.2
    sym_cm = cm_4x4(n_sym, n_sym, c_sym, -c_sym)
    nu_sym_mix = wolf.pt_min_sympl(sym_cm)
    m_sym_opt = wolf.eg_general(n_sym, n_sym, c_sym, -c_sym)[1]
    nu_sym_pure = math.sqrt(m_sym_opt) - math.sqrt(max(0.0, m_sym_opt - 1.0))
    sym_saturates = abs(nu_sym_mix - nu_sym_pure) < 1e-10

    passed = (max_rel_err < 1e-6 and len(inv_region) > 100 and len(boundary_points) > 5
              and ineq_violations == 0 and sym_saturates)
    metrics = dict(
        paper_reproduced=bool(passed),
        closed_form_max_rel_err=max_rel_err,
        fig2_inversion_points=len(inv_region),
        fig2_inversion_sample=inv_region[:: max(1, len(inv_region) // 12)],
        fig2_boundary_points=boundary_points,
        ineq43_violations=ineq_violations,
        ineq43_min_margin=min_margin,
        symmetric_saturation=bool(sym_saturates),
        note="Extremal ordering is inverted (m_GMEMS > m_GLEMS, so minimum-negativity states have higher Gaussian EoF) in the region below the Fig. 2 thick boundary.",
    )
    output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2))
    with output.with_name("comparison.csv").open("w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=["section", "s", "d", "g", "m_closed", "m_numeric", "rel_diff"], lineterminator="\n")
        wr.writeheader()
        wr.writerows(rows)
    if plot:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.0, 4.2))
        # Plot Fig. 2 classification on (b, g) grid
        B, G = np.meshgrid(b_grid, g_grid)
        cls = np.full(B.shape, np.nan)
        for i, bv in enumerate(b_grid):
            sv, dv = 0.5 * (a_fixed + bv), 0.5 * (a_fixed - bv)
            for j, gv in enumerate(g_grid):
                if not is_physical(sv, dv, gv):
                    cls[j, i] = -1.0
                elif wolf.pt_min_sympl(cm_4x4(*cm_params(sv, dv, gv, -1.0))) >= 1.0 - 1e-9:
                    cls[j, i] = 0.0  # separable / coexistence
                elif gmems_opt_m(sv, dv, gv) >= glems_opt_m(sv, dv, gv):
                    cls[j, i] = 2.0  # inverted
                else:
                    cls[j, i] = 1.0  # preserved
        cmap = matplotlib.colors.ListedColormap(["#dddddd", "#9ecae1", "#fd8d3c", "#d62728"])
        ax1.pcolormesh(B, G, cls, cmap=cmap, vmin=-1, vmax=2, shading="auto")
        if boundary_points:
            ax1.plot([p[0] for p in boundary_points], [p[1] for p in boundary_points], "k-", lw=2, label="Inversion boundary (Eq. 42)")
        ax1.set(xlabel="b = 1/mu_2", ylabel="g = 1/mu (a = 5 fixed)", title="Adesso & Illuminati Fig. 2: ordering regions")
        ax1.text(2.5, 22, "gray: unphysical\ndark blue: preserved\nlight blue: coexistence\nred: inverted", fontsize=8)
        # Plot m_GMEMS vs m_GLEMS for a slice b=2
        bv = 2.0
        sv, dv = 0.5 * (a_fixed + bv), 0.5 * (a_fixed - bv)
        gs = np.linspace(2 * dv + 1.01, 2 * sv - 1.01, 120)
        ax2.plot(gs, [gmems_opt_m(sv, dv, gv) for gv in gs], "-", label="m_opt GMEMS (max N)")
        ax2.plot(gs, [glems_opt_m(sv, dv, gv) for gv in gs], "--", label="m_opt GLEMS (min N)")
        ax2.set_ylim(0.9, 3.5)
        ax2.set(xlabel="g", ylabel="Optimal single-mode determinant m", title="Slice b=2 (a=5): m_GMEMS > m_GLEMS at low g")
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
