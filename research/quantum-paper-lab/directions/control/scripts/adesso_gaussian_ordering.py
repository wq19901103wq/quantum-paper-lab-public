"""Adesso & Illuminati, PRA 72, 032334 (2005): Gaussian measures vs negativities ordering of two-mode Gaussian states."""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np
from scipy.optimize import brentq, minimize_scalar

import wolf_gaussian_eof as wolf

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "results/adesso-gaussian-ordering-20261220"


def cm_params(s, d, g, lam):
    """Eqs. (32)-(33): standard-form covariances (a, b, c+, c-) for purity parameters (s, d, g)."""
    a, b = s + d, s - d
    ab = a * b
    # Interpolate the correlation determinant within its physical interval.
    cc_min = g - ab
    cc_max = min(ab - g, (g * g + 1 - a * a - b * b) / 2)
    cc = cc_min + (1 - lam) / 2 * (cc_max - cc_min)
    c_sum = math.sqrt(max(0.0, (ab + cc - g) * (ab + cc + g)) / ab)
    c_diff = math.sqrt(max(0.0, (ab - cc - g) * (ab - cc + g)) / ab)
    c_plus, c_minus = (c_sum + c_diff) / 2, (c_sum - c_diff) / 2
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


def rim_m(a, b, cp, cm):
    """Wolf rim minimum, with the rank-one GLEMS limit treated as a segment."""
    q = np.array([[a, cp], [cp, b]])
    p_inv = np.linalg.inv([[a, cm], [cm, b]])
    delta = q - p_inv
    if np.linalg.eigvalsh(delta)[0] > 1e-12:
        return wolf.eg_general(a, b, cp, cm)[1]

    # For rank-one delta every feasible X is p_inv + t*delta.
    def determinant(t):
        x = p_inv + t * delta
        return x[0, 0] * x[1, 1] / np.linalg.det(x)

    result = minimize_scalar(determinant, bounds=(0, 1), method="bounded",
                             options={"xatol": 1e-12})
    return max(1.0, min(result.fun, determinant(0), determinant(1)))


def glems_opt_m(s, d, g):
    """Use the rank-one segment for GLEMS, including the low-g branches."""
    return rim_m(*cm_params(s, d, g, -1.0))


def numerical_gmems_glems_m(s, d, g):
    """Wolf minimization for both extremal covariances."""
    return tuple(rim_m(*cm_params(s, d, g, lam)) for lam in (1.0, -1.0))


def ordering_region(s, d, g):
    """Figure 2 regions from Eqs. (34)–(36) and (42)."""
    if not is_physical(s, d, g):
        return "unphysical"
    if g >= 2.0 * s - 1.0:
        return "separable"
    if g >= math.sqrt(2.0 * (s * s + d * d) - 1.0):
        return "coexistence"
    if gmems_opt_m(s, d, g) < glems_opt_m(s, d, g):
        return "inverted"
    return "preserved"


def formation_bits(nu):
    """Pure-state entropy at the given PT minimum, or zero for nu >= 1."""
    nu = min(nu, 1.0)
    n = (1.0 - nu) ** 2 / (4.0 * nu)
    return ((n + 1) * math.log2(n + 1) - n * math.log2(n)) if n else 0.0


def is_physical(s, d, g):
    if s < 1.0 or abs(d) > s - 1.0 or not 2.0 * abs(d) + 1.0 <= g <= s * s - d * d:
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

    # Eq. (41) versus the independent Wolf rim optimization.
    max_rel_err = 0.0
    for s, d, g in ((2.5, 1.0, 4.0), (3.0, 1.2, 4.5), (3.5, 1.5, 5.0),
                    (4.0, 0.5, 9.5), (2.0, 0.8, 3.2), (5.0, 2.0, 12.0)):
        num = rim_m(*cm_params(s, d, g, 1.0))
        ana = gmems_opt_m(s, d, g)
        rel = abs(ana - num) / max(1.0, abs(num))
        max_rel_err = max(max_rel_err, rel)
        rows.append(dict(section="GMEMS", s=s, d=d, g=g, m_closed=ana, m_numeric=num, rel_diff=rel))

    regions = ("unphysical", "separable", "coexistence", "preserved", "inverted")
    b_grid = np.linspace(1.0, 5.0, 33)
    g_grid = np.linspace(1.0, 30.0, 121)
    counts = dict.fromkeys(regions, 0)
    cls = np.empty((len(g_grid), len(b_grid)), dtype=int)
    inv_region = []
    boundary_points = []
    for i, b in enumerate(b_grid):
        s, d = (5 + b) / 2, (5 - b) / 2

        def gap(g):
            return gmems_opt_m(s, d, g) - glems_opt_m(s, d, g)

        previous = None
        for j, g in enumerate(g_grid):
            region = ordering_region(s, d, g)
            cls[j, i] = regions.index(region)
            counts[region] += 1
            if region == "inverted":
                inv_region.append((float(b), float(g)))
            if previous is not None and {previous, region} == {"inverted", "preserved"}:
                boundary_points.append((float(b), brentq(gap, g_grid[j - 1], g)))
            previous = region

    # 3. Ineq. (43): nu_tilde_opt <= nu_tilde on random physical two-mode states; symmetric states saturate
    rng = np.random.default_rng(42)
    ineq_violations = 0
    min_margin = math.inf
    lower_bound_samples = []
    for _ in range(200):
        s = rng.uniform(1.5, 8.0)
        d = rng.uniform(-0.8, 0.8) * (s - 1.0)
        g = rng.uniform(2.0 * abs(d) + 1.0, s * s - d * d)
        lam = rng.uniform(-1.0, 1.0)
        params = cm_params(s, d, g, lam)
        nu_mix = wolf.pt_min_sympl(cm_4x4(*params))
        m_opt = rim_m(*params)
        nu_pure = 1.0 / (math.sqrt(m_opt) + math.sqrt(m_opt - 1.0))
        margin = nu_mix - nu_pure
        min_margin = min(min_margin, margin)
        if margin < -1e-10:
            ineq_violations += 1
        lower_bound_samples.append(dict(s=s, d=d, g=g, lam=lam, nu_pt=nu_mix, margin=margin,
                                        negativity=max(0.0, (1 / nu_mix - 1) / 2),
                                        log_negativity=max(0.0, -math.log(nu_mix)),
                                        lower_bound_bits=formation_bits(nu_mix),
                                        gaussian_formation_bits=formation_bits(nu_pure)))
    # Symmetric entangled mixed state (n=3, kq=-kp=2.2): nu_tilde(opt) == nu_tilde(sigma)
    n_sym, c_sym = 3.0, 2.2
    sym_cm = cm_4x4(n_sym, n_sym, c_sym, -c_sym)
    nu_sym_mix = wolf.pt_min_sympl(sym_cm)
    m_sym_opt = rim_m(n_sym, n_sym, c_sym, -c_sym)
    nu_sym_pure = math.sqrt(m_sym_opt) - math.sqrt(max(0.0, m_sym_opt - 1.0))
    sym_saturates = abs(nu_sym_mix - nu_sym_pure) < 1e-10

    bounds = []
    for log_neg in np.linspace(0, 3, 121):
        nu = math.exp(-log_neg)
        bounds.append(dict(negativity=(1 / nu - 1) / 2, log_negativity=float(log_neg),
                           lower_bound_bits=formation_bits(nu)))
    metrics = dict(
        paper_reproduced=False,
        closed_form_max_rel_err=max_rel_err,
        fig2_inversion_points=len(inv_region),
        fig2_inversion_sample=inv_region[:: max(1, len(inv_region) // 12)],
        fig2_boundary_points=boundary_points,
        fig2_region_counts=counts,
        ineq43_violations=ineq_violations,
        ineq43_min_margin=min_margin,
        symmetric_saturation=bool(sym_saturates),
        lower_bound_curve=bounds,
        lower_bound_samples=lower_bound_samples,
        pending=["Eq. (39) printed low-g closed forms",
                 "Full Figures 3–4 comparison against the paper's plotted traces"],
        note="Eq. (42) preserves ordering for m_GMEMS >= m_GLEMS. The Eq. (43) lower bound is reported in bits against negativity and natural-log logarithmic negativity.",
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
        fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(14, 4.2))
        cmap = matplotlib.colors.ListedColormap(["#dddddd", "#ffffff", "#9ecae1", "#fd8d3c", "#d62728"])
        ax1.pcolormesh(b_grid, g_grid, cls, cmap=cmap, vmin=-0.5, vmax=4.5, shading="auto")
        bs = np.linspace(1, 5, 121)
        ax1.plot(bs, 6 - bs, "k:", bs, 5 * bs, "k:")
        ax1.plot(bs, 4 + bs, "k--", bs, np.sqrt(24 + bs * bs), "k--")
        if boundary_points:
            ax1.scatter(*zip(*boundary_points), s=8, color="black")
        ax1.set(xlabel="b = 1/mu_2", ylabel="g = 1/mu", title="Fig. 2 regions (a=5)")
        from matplotlib.patches import Patch
        ax1.legend(handles=[Patch(color=cmap(i), label=region) for i, region in enumerate(regions)],
                   fontsize=7)
        for ax, key in ((ax2, "negativity"), (ax3, "log_negativity")):
            ax.plot([r[key] for r in bounds], [r["lower_bound_bits"] for r in bounds],
                    label="Eq. (43) lower bound")
            ax.scatter([r[key] for r in lower_bound_samples],
                       [r["gaussian_formation_bits"] for r in lower_bound_samples],
                       s=5, label="Sampled states")
            ax.set(xlabel=key.replace("_", " "), ylabel="Gaussian formation (bits)")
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
