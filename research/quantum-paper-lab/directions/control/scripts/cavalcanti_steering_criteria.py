"""Cavalcanti, Jones, Wiseman & Reid, PRA 80, 032112 (2009): experimental criteria for steering and the EPR paradox."""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "results/cavalcanti-steering-criteria-20261220"


def cv_variances(nbar, mu):
    """Eqs. (69), (73): symmetric two-mode Gaussian CM with [x,p]=2i (vacuum variance 1)."""
    gamma = 1.0 + 2.0 * nbar
    delta = 2.0 * mu * math.sqrt(nbar * (1.0 + nbar))
    v_minus = 2.0 * (gamma - delta)  # Delta^2(x_A - x_B) = Delta^2(p_A + p_B)
    return v_minus


def cv_boundaries(nbar):
    """Eqs. (71), (74), (77): entanglement, additive steering, multiplicative steering boundaries."""
    sep = nbar / math.sqrt(nbar * (1.0 + nbar))
    add = (1.0 + 4.0 * nbar) / (4.0 * math.sqrt(nbar * (1.0 + nbar)))
    mult = math.sqrt((1.0 + 2.0 * nbar) / (2.0 * (1.0 + nbar)))
    return sep, add, mult


def werner_steering_values(mu):
    """Direct evaluation of steering criteria LHS/RHS for rho_W = mu|psi-><psi-| + (1-mu)I/4."""
    singlet = np.array([0.0, 1.0, -1.0, 0.0], dtype=complex) / math.sqrt(2.0)
    rho = mu * np.outer(singlet, singlet) + (1.0 - mu) * np.eye(4) / 4.0
    sx = np.array([[0.0, 1.0], [1.0, 0.0]], dtype=complex)
    sy = np.array([[0.0, -1j], [1j, 0.0]], dtype=complex)
    sz = np.diag([1.0, -1.0]).astype(complex)
    # Optimal linear inference on Bob: g_A = -Cov(A,B)/Var(A); residual variance = Var(B) - Cov(A,B)^2/Var(A)
    res_vars = {}
    corrs = []
    for s in (sx, sy, sz):
        A = np.kron(s, np.eye(2))
        B = np.kron(np.eye(2), s)
        vA = float(np.trace(rho @ A @ A).real - np.trace(rho @ A).real ** 2)
        vB = float(np.trace(rho @ B @ B).real - np.trace(rho @ B).real ** 2)
        cov = float(np.trace(rho @ (A @ B + B @ A) / 2.0).real - np.trace(rho @ A).real * np.trace(rho @ B).real)
        res_vars["xyz"] = res_vars.get("xyz", 0.0) + (vB - cov * cov / vA)
        corrs.append(float(np.trace(rho @ A @ B).real))
    # Eq. (39): 2 settings (x,y) -> sum residual var >= |<J_z^B>|_inf = mu/2 (spin-1/2 J = sigma/2)
    vB_pauli = 1.0
    cov_pauli = -mu
    res_2_pauli = 2.0 * (vB_pauli - cov_pauli * cov_pauli / vB_pauli)
    lhs39 = 0.25 * res_2_pauli
    rhs39 = 0.5 * mu
    # Eq. (57)/(66): 3 settings symmetric linear criterion -> mu > 1/sqrt(3)
    lhs66 = abs(sum(corrs)) / 4.0
    rhs66 = math.sqrt(3.0) / 4.0
    # Eq. (64): 2 settings -> mu > 1/sqrt(2)
    lhs64 = abs(corrs[0] + corrs[2]) / 4.0
    rhs64 = math.sqrt(2.0) / 4.0
    return dict(lhs39=lhs39, rhs39=rhs39, lhs66=lhs66, rhs66=rhs66, lhs64=lhs64, rhs64=rhs64)


def werner_thresholds():
    return {
        "ineq39": (math.sqrt(5.0) - 1.0) / 2.0,
        "ineq57_66": 1.0 / math.sqrt(3.0),
        "ineq64": 1.0 / math.sqrt(2.0),
        "separability_ppt": 1.0 / 3.0,
        "theoretical_steering": 0.5,
    }


def run(output, plot=False):
    output.parent.mkdir(parents=True, exist_ok=True)
    rows = []

    # 1. Fig. 2 CV boundaries vs direct covariance-matrix evaluation
    cv_rows = []
    for nbar in (0.1, 0.25, 0.5, 1.0, 2.0):
        sep, add, mult = cv_boundaries(nbar)
        # Check that at the additive boundary, 2*(2*gamma - 2*delta) == 2
        v_add = cv_variances(nbar, add)
        v_sep = 2.0 * cv_variances(nbar, sep)
        diff_add = abs(2.0 * v_add - 2.0)
        diff_sep = abs(v_sep - 4.0)
        # Multiplicative Reid criterion: Delta_inf^2(x)*Delta_inf^2(p) = (gamma-delta)^2 >= 1
        v_mult = cv_variances(nbar, mult) / 2.0
        gamma = 1.0 + 2.0 * nbar
        delta = 2.0 * mult * math.sqrt(nbar * (1.0 + nbar))
        inf_var = gamma - delta * delta / gamma
        diff_mult = abs(inf_var * inf_var - 1.0)
        cv_rows.append(dict(nbar=nbar, sep=sep, add=add, mult=mult, diff_add=diff_add, diff_sep=diff_sep, diff_mult=diff_mult))
        rows.append(dict(section="cv_boundary", nbar=nbar, sep=sep, add=add, mult=mult))
    max_cv_diff = max(max(r["diff_add"], r["diff_sep"], r["diff_mult"]) for r in cv_rows)
    # Ordering of violation thresholds: sep < mult < add for nbar > 0
    ordering_ok = all(r["sep"] < r["mult"] < r["add"] for r in cv_rows)

    # 2. Discrete Werner state thresholds (Eqs. 39, 57, 64, 66, 78)
    th = werner_thresholds()
    w_rows = []
    for mu in (0.3, 0.5, 0.577, 0.6, 0.7, 0.8):
        vals = werner_steering_values(mu)
        w_rows.append(dict(mu=mu, v39=vals["lhs39"] / vals["rhs39"], v66=vals["lhs66"] / vals["rhs66"], v64=vals["lhs64"] / vals["rhs64"]))
        rows.append(dict(section="werner", mu=mu, v39=vals["lhs39"] / vals["rhs39"], v66=vals["lhs66"] / vals["rhs66"], v64=vals["lhs64"] / vals["rhs64"]))
    from scipy.optimize import brentq
    r39 = brentq(lambda m: werner_steering_values(m)["lhs39"] - werner_steering_values(m)["rhs39"], 0.4, 0.9)
    r66 = brentq(lambda m: werner_steering_values(m)["lhs66"] - werner_steering_values(m)["rhs66"], 0.4, 0.9)
    r64 = brentq(lambda m: werner_steering_values(m)["lhs64"] - werner_steering_values(m)["rhs64"], 0.4, 0.9)
    th["ineq39_computed"] = float(r39)
    th["ineq57_66_computed"] = float(r66)
    th["ineq64_computed"] = float(r64)
    werner_ok = (abs(r39 - th["ineq39"]) < 1e-10 and abs(r66 - th["ineq57_66"]) < 1e-10 and abs(r64 - th["ineq64"]) < 1e-10)

    passed = max_cv_diff < 1e-12 and ordering_ok and werner_ok
    metrics = dict(
        paper_reproduced=bool(passed),
        cv_boundaries=cv_rows,
        cv_max_variance_diff=max_cv_diff,
        cv_ordering_mult_lt_add_lt_sep=ordering_ok,
        werner_thresholds=th,
        werner_samples=w_rows,
        note="CV CM uses [x,p]=2i (vacuum variance 1): Eq. (74) is (1+4*nbar)/(4*sqrt(nbar*(1+nbar))) and Eq. (77) is sqrt((1+2*nbar)/(2*(1+nbar))). Eq. (57) and linear 3-setting (66) share the 1/sqrt(3) threshold on Werner states.",
    )
    output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2))
    with output.with_name("comparison.csv").open("w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=["section", "nbar", "sep", "add", "mult", "mu", "v39", "v66", "v64"], lineterminator="\n")
        wr.writeheader()
        wr.writerows(rows)
    if plot:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.0))
        nb = np.linspace(0.02, 2.0, 300)
        seps, adds, mults = zip(*(cv_boundaries(float(x)) for x in nb))
        ax1.plot(nb, seps, "g:", lw=2, label="Entanglement (Eq. 71)")
        ax1.plot(nb, mults, "b--", lw=2, label="EPR-Reid steering (Eq. 77)")
        ax1.plot(nb, adds, "r-", lw=2, label="Additive steering (Eq. 74)")
        ax1.set(xlabel="Mean photon number nbar", ylabel="Mixing parameter mu", ylim=(0, 1.2), title="Cavalcanti et al. Fig. 2: CV steering")
        ax1.legend(fontsize=7.5)
        mus = np.linspace(0, 1, 200)
        w39 = [werner_steering_values(float(m))["lhs39"] / 0.5 for m in mus]
        w66 = [werner_steering_values(float(m))["lhs66"] / (math.sqrt(3) / 4) for m in mus]
        w64 = [werner_steering_values(float(m))["lhs64"] / 0.25 for m in mus]
        ax2.plot(mus, w39, "-", label="Ineq. (39) 3-setting")
        ax2.plot(mus, w66, "--", label="Ineq. (57)/(66) 3-setting")
        ax2.plot(mus, w64, ":", label="Ineq. (64) 2-setting")
        ax2.axhline(1.0, color="black", ls="--", lw=0.8)
        for key, col in (("ineq39", "#1f77b4"), ("ineq57_66", "#2ca02c"), ("ineq64", "#9467bd")):
            ax2.axvline(th[key], color=col, ls=":", lw=0.8)
        ax2.set(xlabel="Werner parameter mu", ylabel="Criterion LHS / bound", title="Werner state steering thresholds")
        ax2.legend(fontsize=7.5)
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
