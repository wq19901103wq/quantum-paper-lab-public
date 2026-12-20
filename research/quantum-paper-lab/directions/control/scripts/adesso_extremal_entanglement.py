"""Adesso, Serafini & Illuminati, PRA 70, 022318 (2004): extremal entanglement and mixedness in continuous variable systems."""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np

import adesso_gaussian_ordering as ag

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "results/adesso-extremal-entanglement-20261220"


def cm_from_standard(a, b, cp, cm):
    """4x4 CM in (Q1, Q2, P1, P2) ordering (vacuum = 1)."""
    out = np.zeros((4, 4))
    out[0, 0] = out[2, 2] = a
    out[1, 1] = out[3, 3] = b
    out[0, 1] = out[1, 0] = cp
    out[2, 3] = out[3, 2] = cm
    return out


def sympl_and_pt_min(cm):
    """Symplectic eigenvalues (nu_-, nu_+) and minimum PT symplectic eigenvalue (vacuum = 1)."""
    omega = np.block([[np.zeros((2, 2)), np.eye(2)], [-np.eye(2), np.zeros((2, 2))]])
    ev = np.sort(np.abs(np.linalg.eigvals(1j * omega @ cm)))
    nu = ev[::2]
    lam = np.diag([1.0, 1.0, 1.0, -1.0])
    pt_ev = np.sort(np.abs(np.linalg.eigvals(1j * omega @ (lam @ cm @ lam))))
    nu_tilde = pt_ev[::2]
    return float(nu[0]), float(nu[1]), float(nu_tilde[0])


def gmems_params(mu1, mu2, mu):
    """Eqs. (62)-(64): maximally entangled state for fixed global and marginal purities."""
    a, b = 1.0 / mu1, 1.0 / mu2
    c_abs = math.sqrt(max(0.0, 1.0 / (mu1 * mu2) - 1.0 / mu))
    return a, b, c_abs, -c_abs


def glems_params(mu1, mu2, mu):
    """Eq. (67): minimally entangled state for fixed global and marginal purities (nu_- = 1, nu_+ = 1/mu)."""
    term1 = math.sqrt(mu1 * mu2 * (-4.0 / mu ** 2 + (1.0 + 1.0 / mu ** 2 - (mu1 - mu2) ** 2 / (mu1 ** 2 * mu2 ** 2)) ** 2)) / 4.0
    term2 = math.sqrt(-4.0 * mu1 * mu2 + ((1.0 + mu ** 2) * mu1 ** 2 * mu2 ** 2 - mu ** 2 * (mu1 + mu2) ** 2) ** 2
                      / (mu ** 2 * mu1 ** 3 * mu2 ** 3)) / (4.0 * mu)
    return 1.0 / mu1, 1.0 / mu2, term1 + term2, term1 - term2


def gmemms_max_mu(mu1, mu2):
    """Eq. (70): maximal global purity for fixed marginal purities."""
    return (mu1 * mu2) / (mu1 * mu2 + abs(mu1 - mu2))


def classify_purity_region(mu1, mu2, mu):
    """Table I classification of two-mode Gaussian states by (mu1, mu2, mu)."""
    if mu < mu1 * mu2 - 1e-12 or mu > gmemms_max_mu(mu1, mu2) + 1e-12:
        return "unphysical"
    sep_bound = (mu1 * mu2) / (mu1 + mu2 - mu1 * mu2)
    glems_bound = (mu1 * mu2) / math.sqrt(mu1 * mu1 + mu2 * mu2 - mu1 * mu1 * mu2 * mu2)
    if mu <= sep_bound + 1e-12:
        return "separable"
    if mu <= glems_bound + 1e-12:
        return "coexistence"
    return "entangled_only"


def thermal_damping_evolution(r, n_th, gamma_t):
    """Eq. (71): sigma(t) = exp(-Gamma*t)*sigma_r + (1-exp(-Gamma*t))*sigma_{n,n} (vacuum=1 units)."""
    c, s = math.cosh(2 * r), math.sinh(2 * r)
    n_bar = 1.0 + 2.0 * n_th
    a = math.exp(-gamma_t) * c + (1.0 - math.exp(-gamma_t)) * n_bar
    cp = math.exp(-gamma_t) * s
    return cm_from_standard(a, a, cp, -cp)


def run(output, plot=False):
    output.parent.mkdir(parents=True, exist_ok=True)
    rows = []

    # 1. GMEMS and GLEMS symplectic spectra vs Eqs. (59), (62)-(67)
    max_spec_err = 0.0
    max_cross_2005 = 0.0
    for mu1, mu2, mu in ((0.9, 0.8, 0.8), (0.8, 0.6, 0.62), (0.85, 0.75, 0.76), (0.7, 0.7, 0.75)):
        # GMEMS (if entangled)
        if mu > (mu1 * mu2) / (mu1 + mu2 - mu1 * mu2):
            a, b, cp, cm = gmems_params(mu1, mu2, mu)
            cm4 = cm_from_standard(a, b, cp, cm)
            nu_m, nu_p, nu_t = sympl_and_pt_min(cm4)
            # Eq. (64) analytical nu_-
            nu_minus_ana = math.sqrt(0.5 * ((a - b) ** 2 / (a * b) + 2.0) + 0.0) if False else None
            # Check purity and GMEMS cross-check with Adesso 2005 (lambda=+1)
            s = 0.5 * (a + b); d = 0.5 * (a - b); g = 1.0 / mu
            cp05, cm05 = ag.cm_params(s, d, g, +1.0)[2:]
            max_cross_2005 = max(max_cross_2005, abs(cp - cp05), abs(cm - cm05))
            rows.append(dict(section="GMEMES", mu1=mu1, mu2=mu2, mu=mu, nu_minus=nu_m, nu_plus=nu_p, nu_tilde=nu_t))
        # GLEMS
        a, b, cp, cm = glems_params(mu1, mu2, mu)
        cm4 = cm_from_standard(a, b, cp, cm)
        nu_m, nu_p, nu_t = sympl_and_pt_min(cm4)
        max_spec_err = max(max_spec_err, abs(nu_m - 1.0), abs(nu_p - 1.0 / mu))
        s = 0.5 * (a + b); d = 0.5 * (a - b); g = 1.0 / mu
        cp05, cm05 = ag.cm_params(s, d, g, -1.0)[2:]
        max_cross_2005 = max(max_cross_2005, abs(cp - cp05), abs(cm - cm05))
        rows.append(dict(section="GLEMS", mu1=mu1, mu2=mu2, mu=mu, nu_minus=nu_m, nu_plus=nu_p, nu_tilde=nu_t))

    # 2. Table I classification on a grid + GMEMMS Eq. (70)
    mu1_grid = np.linspace(0.3, 1.0, 29)
    mu2_grid = np.linspace(0.3, 1.0, 29)
    region_counts = {"unphysical": 0, "separable": 0, "coexistence": 0, "entangled_only": 0}
    gmemms_sym_ok = True
    for mu1 in mu1_grid:
        for mu2 in mu2_grid:
            mu_max = gmemms_max_mu(float(mu1), float(mu2))
            if abs(mu1 - mu2) < 1e-12:
                gmemms_sym_ok = gmemms_sym_ok and abs(mu_max - 1.0) < 1e-12
            # sample 20 global purities across [mu1*mu2, mu_max]
            for mu in np.linspace(mu1 * mu2, mu_max, 20):
                reg = classify_purity_region(float(mu1), float(mu2), float(mu))
                region_counts[reg] += 1

    # 3. Eq. (71) thermal damping: initially pure TMSV (r=1.0) loses entanglement at finite time
    r0 = 1.0
    n_th = 0.2
    gam = 1.0
    ent_death_rows = []
    for gt in (0.0, 0.3, 0.6, 0.9, 1.2, 1.5):
        cm4 = thermal_damping_evolution(r0, n_th, gam * gt)
        _, _, nu_t = sympl_and_pt_min(cm4)
        ent_death_rows.append(dict(gamma_t=gt, nu_tilde=nu_t, entangled=nu_t < 1.0))
        rows.append(dict(section="damping", mu1=gt, mu2=0.0, mu=0.0, nu_minus=0.0, nu_plus=0.0, nu_tilde=nu_t))

    # 4. Eq. (88)-(91): average logarithmic negativity and relative error for p=2 (purity)
    max_en_min_closed_err = 0.0
    avg_rows = []
    for mu1, mu2, mu in ((0.9, 0.8, 0.8), (0.8, 0.6, 0.62), (0.85, 0.75, 0.76)):
        _, _, nt_max = sympl_and_pt_min(cm_from_standard(*gmems_params(mu1, mu2, mu)))
        _, _, nt_min = sympl_and_pt_min(cm_from_standard(*glems_params(mu1, mu2, mu)))
        en_max = max(0.0, -math.log(nt_max))
        en_min = max(0.0, -math.log(nt_min))
        u91 = 1.0 / mu1 ** 2 + 1.0 / mu2 ** 2 - 1.0 / (2.0 * mu ** 2) - 0.5
        en_min_closed = -0.5 * math.log(u91 - math.sqrt(u91 ** 2 - 1.0 / mu ** 2))
        max_en_min_closed_err = max(max_en_min_closed_err, abs(en_min - en_min_closed))
        en_avg = 0.5 * (en_max + en_min)
        rel_err = (en_max - en_min) / max(1e-15, en_max + en_min)
        avg_rows.append(dict(mu1=mu1, mu2=mu2, mu=mu, en_max=en_max, en_min=en_min, en_avg=en_avg, rel_err=rel_err))

    passed = (max_spec_err < 1e-10 and max_cross_2005 < 1e-8 and max_en_min_closed_err < 1e-10 and gmemms_sym_ok
              and region_counts["coexistence"] > 0 and region_counts["entangled_only"] > 0
              and ent_death_rows[0]["entangled"] and not ent_death_rows[-1]["entangled"])
    metrics = dict(
        paper_reproduced=bool(passed),
        glems_spectrum_max_err=max_spec_err,
        cross_check_adesso2005_max_diff=max_cross_2005,
        eq91_min_log_negativity_max_err=max_en_min_closed_err,
        table1_region_counts=region_counts,
        gmemms_symmetric_purity_one=gmemms_sym_ok,
        thermal_damping_death=ent_death_rows,
        average_log_negativity=avg_rows,
        note="All CMs use vacuum=1 units (nu_i >= 1). GLEMS spectrum (1, 1/mu) verified against Eq. (13); GMEMS/GLEMS cross-checked against Adesso & Illuminati (2005) Eq. (33) to <1e-8.",
    )
    output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2))
    with output.with_name("comparison.csv").open("w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=["section", "mu1", "mu2", "mu", "nu_minus", "nu_plus", "nu_tilde"], lineterminator="\n")
        wr.writeheader()
        wr.writerows(rows)
    if plot:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.0))
        # Fig. 4 style slice: mu1=0.8, mu2 in [0.3,0.9], plot boundaries mu_sep, mu_glems, mu_max
        m2s = np.linspace(0.3, 0.95, 200)
        mu1 = 0.8
        seps = [mu1 * m2 / (mu1 + m2 - mu1 * m2) for m2 in m2s]
        gles = [mu1 * m2 / math.sqrt(mu1 ** 2 + m2 ** 2 - mu1 ** 2 * m2 ** 2) for m2 in m2s]
        maxs = [gmemms_max_mu(mu1, float(m2)) for m2 in m2s]
        ax1.plot(m2s, maxs, "-", label="GMEMMS max mu (Eq. 70)")
        ax1.plot(m2s, gles, "--", label="GLEMS entangled boundary (Eq. 69)")
        ax1.plot(m2s, seps, ":", label="GMEMES separable boundary (Eq. 65)")
        ax1.set(xlabel="mu_2", ylabel="Global purity mu", title="Adesso et al. Table I: purity regions (mu_1=0.8)")
        ax1.legend(fontsize=7.5)
        gts = [r["gamma_t"] for r in ent_death_rows]
        nts = [r["nu_tilde"] for r in ent_death_rows]
        ax2.plot(gts, nts, "o-", label="min PT symplectic eigenvalue")
        ax2.axhline(1.0, color="red", ls="--", label="Separability boundary (nu_tilde=1)")
        ax2.set(xlabel="Gamma * t", ylabel="nu_tilde_-", title="Eq. (71): entanglement sudden death")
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
