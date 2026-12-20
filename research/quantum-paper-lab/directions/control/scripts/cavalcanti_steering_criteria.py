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
    residual_variances = []
    corrs = []
    for s in (sx, sy, sz):
        A = np.kron(s, np.eye(2))
        B = np.kron(np.eye(2), s)
        vA = float(np.trace(rho @ A @ A).real - np.trace(rho @ A).real ** 2)
        vB = float(np.trace(rho @ B @ B).real - np.trace(rho @ B).real ** 2)
        cov = float(np.trace(rho @ (A @ B + B @ A) / 2.0).real - np.trace(rho @ A).real * np.trace(rho @ B).real)
        residual_variances.append((vB - cov * cov / vA) / 4.0)
        corrs.append(float(np.trace(rho @ A @ B).real))
    # Eq. (39): inference of x and y, with the conditional z spin setting the bound.
    lhs39 = sum(residual_variances[:2])
    rhs39 = abs(corrs[2]) / 2.0
    # Eq. (57): sum of three inferred spin variances, with spin-1/2 bound 1/2.
    lhs57 = sum(residual_variances)
    rhs57 = 0.5
    # Eq. (66): three-setting linear criterion.
    lhs66 = abs(sum(corrs)) / 4.0
    rhs66 = math.sqrt(3.0) / 4.0
    # Eq. (64): 2 settings -> mu > 1/sqrt(2)
    lhs64 = abs(corrs[0] + corrs[2]) / 4.0
    rhs64 = math.sqrt(2.0) / 4.0
    ppt_min = float(np.linalg.eigvalsh(rho.reshape(2, 2, 2, 2).transpose(0, 3, 2, 1).reshape(4, 4))[0])
    return dict(ppt_min=ppt_min, lhs39=lhs39, rhs39=rhs39, lhs57=lhs57, rhs57=rhs57, lhs66=lhs66, rhs66=rhs66, lhs64=lhs64, rhs64=rhs64)


def werner_ratios(mu):
    values = werner_steering_values(mu)
    return {
        f"v{eq}": values[f"lhs{eq}"] / values[f"rhs{eq}"] if values[f"rhs{eq}"] else math.inf
        for eq in (39, 57, 66, 64)
    }


def werner_thresholds():
    return {
        "ineq39": (math.sqrt(5.0) - 1.0) / 2.0,
        "ineq57_66": 1.0 / math.sqrt(3.0),
        "ineq64": 1.0 / math.sqrt(2.0),
        "separability_ppt": 1.0 / 3.0,
        "theoretical_steering": 0.5,
    }


def threshold_from_gap(gap):
    """Locate a sign change on the physical Werner interval by bisection."""
    lo, hi = 0.0, 1.0
    initial = gap(lo)
    if initial * gap(hi) >= 0.0:
        return None
    for _ in range(48):
        mid = (lo + hi) / 2
        if gap(mid) * initial > 0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def run(output, plot=False):
    output.parent.mkdir(parents=True, exist_ok=True)
    rows = []

    # 1. Fig. 2 CV boundaries vs direct covariance-matrix evaluation
    cv_rows = []
    for nbar in (0.1, 0.25, 0.5, 1.0, 2.0):
        sep, add, mult = cv_boundaries(nbar)
        # Eq. (74): (1 + 4*nbar) / (4*sqrt(nbar*(1+nbar))).
        v_add = cv_variances(nbar, add)
        v_sep = 2.0 * cv_variances(nbar, sep)
        diff_add = abs(2.0 * v_add - 2.0)
        diff_sep = abs(v_sep - 4.0)
        # Multiplicative Reid criterion: Delta_inf^2(x)*Delta_inf^2(p) = (gamma - delta**2/gamma)**2 >= 1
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
    for mu in (0.3, 0.5, 0.577, 0.6, 0.65, 0.7, 0.8):
        ratios = werner_ratios(mu)
        w_rows.append(dict(mu=mu, **ratios))
        rows.append(dict(section="werner", mu=mu, v39=ratios["v39"], v66=ratios["v66"], v64=ratios["v64"]))
    for eq, reference in ((39, "ineq39"), (57, "ineq57_66"), (66, "ineq57_66"), (64, "ineq64")):
        def gap(mu):
            values = werner_steering_values(mu)
            return values[f"lhs{eq}"] - values[f"rhs{eq}"]

        th[f"ineq{eq}_computed"] = threshold_from_gap(gap)
    th["ineq57_66_computed"] = th["ineq66_computed"]
    th["separability_ppt_computed"] = threshold_from_gap(
        lambda mu: werner_steering_values(mu)["ppt_min"]
    )
    werner_ok = all(
        th[computed] is not None and abs(th[computed] - th[reference]) < 1e-12
        for computed, reference in (
            ("ineq39_computed", "ineq39"), ("ineq57_computed", "ineq57_66"),
            ("ineq66_computed", "ineq57_66"), ("ineq64_computed", "ineq64"),
            ("separability_ppt_computed", "separability_ppt"),
        )
    )
    endpoints = {str(mu): werner_steering_values(mu) for mu in (0.0, 1.0)}
    endpoints_ok = all(
        (endpoints["0.0"][f"lhs{eq}"] - endpoints["0.0"][f"rhs{eq}"]) * sign < 0
        and (endpoints["1.0"][f"lhs{eq}"] - endpoints["1.0"][f"rhs{eq}"]) * sign > 0
        for eq, sign in ((39, -1), (57, -1), (66, 1), (64, 1))
    )

    metrics = dict(
        paper_reproduced=False,
        local_checks_passed=bool(max_cv_diff < 1e-12 and ordering_ok and werner_ok and endpoints_ok),
        werner_endpoints=endpoints,
        unchecked=["Werner theoretical steering threshold (mu=1/2), reported as a reference"],
        cv_boundaries=cv_rows,
        cv_max_variance_diff=max_cv_diff,
        cv_ordering_sep_lt_mult_lt_add=ordering_ok,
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
        ratios = [werner_ratios(float(mu)) for mu in mus]
        for eq, style, label in (
            (39, "-", "Eq. (39), 2 settings"),
            (57, "-.", "Eq. (57), 3 settings"),
            (66, "--", "Eq. (66), 3 settings"),
            (64, ":", "Eq. (64), 2 settings"),
        ):
            # Eq. (39) has a vanishing bound at mu=0.
            ax2.plot(mus, [r[f"v{eq}"] for r in ratios], style, label=label)
        ax2.axhline(1.0, color="black", ls="--", lw=0.8)
        for key, col in (("ineq39", "#1f77b4"), ("ineq57_66", "#2ca02c"), ("ineq64", "#9467bd")):
            ax2.axvline(th[key], color=col, ls=":", lw=0.8)
        ax2.set(xlabel="Werner parameter mu", ylabel="Criterion LHS / bound", title="Werner state steering thresholds")
        ax2.set_ylim(0, 2)
        ax2.legend(fontsize=7.5)
        fig.tight_layout()
        fig.savefig(output.with_name("comparison.png"), dpi=150)
        plt.close(fig)
    return metrics


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", type=Path, default=BASE / "metrics.json")
    ap.add_argument("--plot", action="store_true")
    args = ap.parse_args()
    res = run(args.output, plot=args.plot)
    print(json.dumps(res, ensure_ascii=False, indent=2))
