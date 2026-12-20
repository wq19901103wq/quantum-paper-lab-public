"""Douglas et al., Nature Photonics 9, 326 (2015): quantum many-body models with cold atoms coupled to photonic crystals."""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np
from scipy.integrate import quad
from scipy.optimize import brentq

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "results/douglas-photonic-crystal-20261220"


def delta_cubic(delta_over_beta, delta_atom_over_beta):
    """(delta - Delta)*sqrt(delta) = 2*beta^(3/2) in units of beta."""
    return (delta_over_beta - delta_atom_over_beta) * math.sqrt(max(0.0, delta_over_beta)) - 2.0


def bound_state_delta(Delta_beta):
    """Positive root of (delta-Delta)*sqrt(delta)=2*beta^(3/2) (in units of beta)."""
    return float(brentq(lambda x: delta_cubic(x, Delta_beta), max(0.0, Delta_beta) + 1e-12, max(10.0, Delta_beta + 10.0)))


def cavity_params(Delta_beta, alpha=10.6, k0a=math.pi):
    """Effective cavity detuning, decay length L/a, atomic population P_e and photonic population P_p."""
    delta = bound_state_delta(Delta_beta)
    # Set beta/omega_b = 1 (scaled units); omega_b cancels in ratios if we track delta/omega_b.
    # L/a = sqrt(alpha / ((k0*a)^2 * (delta/omega_b))). Since beta = pi*g^2*|u|^2*k0/(4*alpha*omega_b),
    # and gbar_c^2 = g^2 * 2*pi/(L/a), we have gbar_c^2 / beta = (8*alpha) / (k0 * (L/a)) * (1/|u|^2)... use normalized units:
    L_a = math.sqrt(alpha / ((k0a * k0a) * delta))
    # Effective coupling squared in units of beta: gbar_c^2 / beta = 2*pi / (k0 * L_a) * (1/|u_k0(0)|^2) with |u|=1
    gbar2_beta = (2.0 * math.pi) / (k0a * L_a)
    Delta_c_beta = Delta_beta + delta
    # Jaynes-Cummings mixing angle: tan(2*theta) = 2*gbar_c / Delta_c; atomic population cos^2(theta)
    if abs(Delta_c_beta) < 1e-14:
        P_e = 0.5
    else:
        P_e = 0.5 * (1.0 + Delta_c_beta / math.sqrt(Delta_c_beta ** 2 + 4.0 * gbar2_beta))
    return dict(Delta_beta=Delta_beta, delta_beta=delta, L_a=L_a, gbar2_beta=gbar2_beta,
                Delta_c_beta=Delta_c_beta, P_e=P_e, P_p=1.0 - P_e)


def momentum_space_bound_state(Delta_beta, alpha=10.6, k0a=math.pi, n_k=4000):
    """Solve the pole by quadrature in the continuum quadratic band."""
    # In scaled units the dispersion is -curvature*q**2. The half-line
    # weight includes both sides of the band edge and uses beta=1.
    curvature = alpha / k0a ** 2
    weight = 4.0 * math.sqrt(curvature) / math.pi

    def pole_eq(delta):
        # Resolve narrow poles by measuring momentum in units of their width.
        width = math.sqrt(delta / curvature)
        integral, _ = quad(lambda x: weight * width / (delta + curvature * (width * x) ** 2),
                           0.0, math.inf, epsabs=1e-11, epsrel=1e-11)
        return delta - Delta_beta - integral

    return float(brentq(pole_eq, max(1e-12, Delta_beta), max(10.0, Delta_beta + 10.0)))


def run(output, plot=False):
    output.parent.mkdir(parents=True, exist_ok=True)
    rows = []

    # 1. Fig. 2(b)-(e) curves
    deltas_atom = np.linspace(-10.0, 10.0, 81)
    fig2 = [cavity_params(float(d)) for d in deltas_atom]
    # Check asymptotic limits: Delta << -beta -> delta -> 0; Delta >> beta -> delta -> Delta
    d_neg = cavity_params(-10.0)
    d_pos = cavity_params(10.0)
    # Resonance condition: Delta = -beta => Delta_c = 0, P_e = 0.5
    d_res = cavity_params(-1.0)

    # 2. Cross-check cubic root against momentum-space numerical pole solve
    max_pole_diff = 0.0
    for db in (-5.0, -1.0, 1.0, 5.0, 10.0):
        d_ana = bound_state_delta(db)
        d_num = momentum_space_bound_state(db)
        rel_diff = abs(d_ana - d_num) / abs(d_ana)
        max_pole_diff = max(max_pole_diff, rel_diff)
        rows.append(dict(section="pole_check", Delta_beta=db, delta_cubic=d_ana, delta_integral=d_num,
                         rel_diff=rel_diff))

    # 3. Long-range interaction U(z) ~ exp(-|z|/L) and cooperativity scaling C_L = (lambda/L)*C_lambda
    lam_a = 2.0 * math.pi / math.pi  # lambda/a = 2 for k0=pi/a
    c_lambda = 1e4
    coop_check = []
    for L_wavelengths in (1.0, 10.0, 100.0, 200.0):
        L_a = L_wavelengths * lam_a
        c_L = (1.0 / L_wavelengths) * c_lambda
        coop_check.append(dict(L_over_lambda=L_wavelengths, C_L=c_L))

    # 4. Exchange error pi/sqrt(C) optimization: error(Delta) ~ pi/sqrt(C) at optimal detuning
    # In units of gbar_c^2/beta, loss = gamma*P_e + kappa_p*P_p; with gamma=kappa_p=1e-4*beta,
    # exchange error = (pi*Delta_c)/(2*gbar_c^2) * (gamma*P_e + kappa_p*P_p)
    gamma_beta = kappa_beta = 1e-4
    best_err = 1e9
    best_db = None
    for db in np.linspace(0.5, 30.0, 600):
        cp = cavity_params(float(db))
        err = (math.pi * cp["Delta_c_beta"]) / (2.0 * cp["gbar2_beta"]) * (gamma_beta * cp["P_e"] + kappa_beta * cp["P_p"])
        if err < best_err:
            best_err, best_db = err, float(db)
    cooperativity_eff = (math.pi / best_err) ** 2

    metrics = dict(
        paper_reproduced=False,
        incomplete_targets=["Fig. 3(b) four-detuning single-band curves", "Fig. 3(b) FDTD comparison"],
        momentum_space_pole_passed=max_pole_diff <= 0.01,
        momentum_space_pole_checks=rows,
        fig2_asymptotics=dict(at_minus_10=d_neg, at_resonance_minus_1=d_res, at_plus_10=d_pos),
        momentum_space_pole_max_rel_diff=max_pole_diff,
        cooperativity_scaling=coop_check,
        optimal_exchange=dict(Delta_beta=best_db, exchange_error=best_err, effective_cooperativity=cooperativity_eff),
        fig2_curves=fig2,
        note="Pole quadrature uses the infinite quadratic-band continuum. Cooperativity and exchange estimates use the local cavity model.",
    )
    output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2))
    with output.with_name("comparison.csv").open("w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=["section", "Delta_beta", "delta_cubic", "delta_integral", "rel_diff"], lineterminator="\n")
        wr.writeheader()
        wr.writerows(rows)
    if plot:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.0))
        xs = [c["Delta_beta"] for c in fig2]
        ax1.plot(xs, [c["delta_beta"] for c in fig2], "-", label="delta / beta")
        ax1.plot(xs, [c["P_e"] for c in fig2], "--", label="P_e (atomic)")
        ax1.plot(xs, [c["P_p"] for c in fig2], ":", label="P_p (photonic)")
        ax1.axvline(-1.0, color="gray", ls=":", lw=0.8)
        ax1.set(xlabel="Delta / beta", title="Douglas et al. Fig. 2(b,d): dressed state")
        ax1.legend(fontsize=8)
        ax2.semilogy(xs, [c["L_a"] for c in fig2], "-", label="L / a")
        ax2.set(xlabel="Delta / beta", ylabel="Effective cavity length L / a", title="Fig. 2(e): cavity length (alpha=10.6)")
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
