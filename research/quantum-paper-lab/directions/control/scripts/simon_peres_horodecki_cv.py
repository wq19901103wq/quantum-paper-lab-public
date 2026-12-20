"""Simon, PRL 84, 2726 (2000): Peres-Horodecki separability criterion for continuous variables."""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np
from scipy.linalg import expm

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "results/simon-peres-horodecki-cv-20261220"

J2 = np.array([[0.0, 1.0], [-1.0, 0.0]])
OMEGA = np.block([[J2, np.zeros((2, 2))], [np.zeros((2, 2)), J2]])
LAMBDA_PT = np.diag([1.0, 1.0, 1.0, -1.0])


def simon_invariant_lhs(V):
    """Eq. (34) LHS: det A det B + (1/4 - |det C|)^2 - tr(A J C J B J C^T J) - (det A + det B)/4."""
    A, B, C = V[:2, :2], V[2:, 2:], V[:2, 2:]
    dA, dB, dC = np.linalg.det(A), np.linalg.det(B), np.linalg.det(C)
    tr_term = np.trace(A @ J2 @ C @ J2 @ B @ J2 @ C.T @ J2)
    return dA * dB + (0.25 - abs(dC)) ** 2 - tr_term - 0.25 * (dA + dB)


def simon_entangled(V):
    return simon_invariant_lhs(V) < -1e-12


def pt_min_eig(V):
    """Smallest symplectic eigenvalue of the partially transposed CM in [x,p]=i units (vacuum=1/2)."""
    pt = LAMBDA_PT @ V @ LAMBDA_PT
    ev = np.linalg.eigvals(1j * OMEGA @ pt)
    return float(np.min(np.abs(ev)))


def random_physical_cm(rng):
    """Physical CM from a symplectic flow acting on independent thermal modes."""
    G = rng.normal(size=(4, 4))
    G = (G + G.T) / 2.0
    S = expm(OMEGA @ G * 0.45)
    thermal = np.repeat(rng.uniform(0.5, 1.5, size=2), 2)
    return S @ np.diag(thermal) @ S.T


def random_separable_cm(rng):
    """Product thermal CM plus shared classical displacement noise (separable by construction)."""
    local = []
    for _ in range(2):
        r = rng.uniform(-0.7, 0.7)
        nu = rng.uniform(0.5, 1.2)
        local.append(nu * np.diag([math.exp(2 * r), math.exp(-2 * r)]))
    V = np.block([[local[0], np.zeros((2, 2))], [np.zeros((2, 2)), local[1]]])
    u = rng.normal(size=2)
    direction = np.r_[u, u]
    return V + rng.uniform(0.0, 0.8) * np.outer(direction, direction)


def run(output, plot=False):
    output.parent.mkdir(parents=True, exist_ok=True)
    # 1. Simon invariant condition vs PT symplectic eigenvalue < 1/2 on 500 random physical CMs.
    rng = np.random.default_rng(20261220)
    agree = True
    margin = 0.0
    rows = []
    for i in range(500):
        V = random_physical_cm(rng)
        if i < 20:
            # Mix in entangled states by non-local squeezing/BS symplectic transformations
            th = float(rng.uniform(0.1, 1.2))
            r = float(rng.uniform(0.1, 1.0))
            BS = np.block([[math.cos(th) * np.eye(2), math.sin(th) * np.eye(2)],
                           [-math.sin(th) * np.eye(2), math.cos(th) * np.eye(2)]])
            SQ = np.diag([math.exp(r), math.exp(-r), math.exp(r), math.exp(-r)])
            V = BS @ SQ @ V @ SQ.T @ BS.T
        s_val = simon_invariant_lhs(V)
        nu_min = pt_min_eig(V)
        ent_simon = s_val < -1e-11
        ent_ppt = nu_min < 0.5 - 1e-11
        if ent_simon != ent_ppt:
            agree = False
        margin = max(margin, abs(s_val))
        rows.append(dict(idx=i, simon_lhs=float(s_val), pt_min_nu=nu_min,
                             simon_entangled=bool(ent_simon), ppt_entangled=bool(ent_ppt)))

    # 2. Commuting EPR operators X = x1+p1+x2+p2, Y = x1-p1-x2+p2: Var(X)+Var(Y) >= 4 for separable states.
    dX = np.array([1.0, 1.0, 1.0, 1.0])
    dY = np.array([1.0, -1.0, -1.0, 1.0])
    # Check commutator [X(d), X(d')] = i d'^T Omega d = 0
    commutator = float(dX @ OMEGA @ dY)
    sep_var_min = 1e9
    separable_checks = 0
    for _ in range(300):
        V = random_separable_cm(rng)
        if (np.linalg.eigvalsh(V + 0.5j * OMEGA)[0] >= -1e-12
                and pt_min_eig(V) >= 0.5 - 1e-12 and np.linalg.det(V[:2, 2:]) >= -1e-12):
            separable_checks += 1
        var_sum = float(dX @ V @ dX + dY @ V @ dY)
        sep_var_min = min(sep_var_min, var_sum)
    # For a TMSV with squeezing r: <x^2>=<p^2>=cosh(2r)/2, cross <x1 x2>=-sinh(2r)/2, <p1 p2>=+sinh(2r)/2
    tmsv_var = []
    for r in (0.0, 0.2, 0.5, 1.0):
        n = 0.5 * math.cosh(2 * r)
        c = -0.5 * math.sinh(2 * r)
        V = np.array([[n, 0, c, 0], [0, n, 0, -c], [c, 0, n, 0], [0, -c, 0, n]])
        tmsv_var.append(dict(r=r, var_sum=float(dX @ V @ dX + dY @ V @ dY),
                             simon_entangled=bool(simon_entangled(V))))

    # 3. Standard form V0: 4(ab-c1^2)(ab-c2^2) >= (a^2+b^2) + 2|c1 c2| - 1/4.
    # Check equivalence with invariant form on 100 diagonal-standard-form CMs.
    std_agree = True
    accepted = 0
    while accepted < 100:
        a, b = float(rng.uniform(0.5, 2.0)), float(rng.uniform(0.5, 2.0))
        c1, c2 = float(rng.uniform(-1.0, 1.0)), float(rng.uniform(-1.0, 1.0))
        V0 = np.array([[a, 0, c1, 0], [0, a, 0, c2], [c1, 0, b, 0], [0, c2, 0, b]])
        if np.linalg.eigvalsh(V0 + 0.5j * OMEGA)[0] < 0:
            continue
        accepted += 1
        lhs_std = 4 * (a * b - c1 * c1) * (a * b - c2 * c2) - ((a * a + b * b) + 2 * abs(c1 * c2) - 0.25)
        if (lhs_std < -1e-10) != simon_entangled(V0):
            std_agree = False

    passed = separable_checks == 300 and agree and std_agree and sep_var_min >= 4.0 - 1e-9 and all(t["var_sum"] >= 4.0 - 1e-9 for t in tmsv_var) and commutator == 0.0
    metrics = dict(
        paper_reproduced=bool(passed),
        simon_vs_ppt_agreement_500=bool(agree),
        standard_form_equivalence_100=bool(std_agree),
        commuting_operators_commutator=commutator,
        separable_min_var_sum=float(sep_var_min),
        tmsv_commuting_var_sum=tmsv_var,
        sample_checks=rows,
        separable_physical_checks=separable_checks,
        separable_construction="product thermal states plus shared classical displacement noise",
        note="Units [x,p]=i (vacuum variance 1/2); separable bound for commuting X,Y is 4.",
    )
    output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2))
    with output.with_name("comparison.csv").open("w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=["r", "var_sum", "simon_entangled"], lineterminator="\n")
        wr.writeheader()
        wr.writerows(tmsv_var)
    if plot:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.0))
        lhs_list = [r["simon_lhs"] for r in rows]
        nu_list = [r["pt_min_nu"] for r in rows]
        ax1.scatter(nu_list, lhs_list, s=12, alpha=0.6)
        ax1.axvline(0.5, color="r", ls="--", label="PT nu_min = 1/2")
        ax1.axhline(0.0, color="k", ls="--", label="Simon bound = 0")
        ax1.set(xlabel="Smallest PT symplectic eigenvalue", ylabel="Simon invariant LHS (Eq. 34)", title="Simon criterion vs PPT")
        ax1.legend(fontsize=8)
        rs = [t["r"] for t in tmsv_var]
        ax2.plot(rs, [t["var_sum"] for t in tmsv_var], "bo-", label="TMSV Var(X)+Var(Y)")
        ax2.axhline(4.0, color="r", ls="--", label="Separable lower bound (=4)")
        ax2.set(xlabel="Squeezing r", ylabel="Total variance", title="Commuting operators X, Y")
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
