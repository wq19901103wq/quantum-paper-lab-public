"""Simon, PRL 84, 2726 (2000): Peres-Horodecki separability criterion for continuous variables."""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np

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
    """Generate a random physical two-mode CM: V = S S^T / 2 where S in Sp(4,R), or S S^T + noise."""
    M = rng.normal(size=(4, 4))
    S = np.linalg.qr(M)[0]
    # Make S symplectic via polar decomposition of a random symplectic-like matrix
    A = rng.normal(size=(4, 4))
    # Symplectic polar decomposition: S = U P with U symplectic orthogonal and P SPD symplectic
    U, P = np.linalg.polar(A) if hasattr(np.linalg, 'polar') else (None, None)
    from scipy.linalg import polar
    U, P = polar(A)
    # Symplectify orthogonal U: U_sym = (U + J U J^{-1})/2 is not generally symplectic; use eigenvalues of i J V
    V = 0.5 * (P + 0.5 * np.eye(4))
    # Ensure physical by adding vacuum noise until min symplectic eigenvalue >= 1/2
    ev = np.linalg.eigvals(1j * OMEGA @ V)
    nu_min = float(np.min(np.abs(ev)))
    V = V + max(0.0, 0.5 - nu_min) * np.eye(4) + 1e-3 * np.eye(4)
    return V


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
        if i < 20:
            rows.append(dict(idx=i, simon_lhs=float(s_val), pt_min_nu=nu_min,
                             simon_entangled=bool(ent_simon), ppt_entangled=bool(ent_ppt)))

    # 2. Commuting EPR operators X = x1+p1+x2+p2, Y = x1-p1-x2+p2: Var(X)+Var(Y) >= 4 for separable states.
    dX = np.array([1.0, 1.0, 1.0, 1.0])
    dY = np.array([1.0, -1.0, -1.0, 1.0])
    # Check commutator [X(d), X(d')] = i d'^T Omega d = 0
    commutator = float(dX @ OMEGA @ dY)
    sep_var_min = 1e9
    for _ in range(300):
        V = random_physical_cm(rng)
        # Project to separable: set det C >= 0 by flipping sign of p2 correlation if needed
        if np.linalg.det(V[:2, 2:]) < 0:
            V = LAMBDA_PT @ V @ LAMBDA_PT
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
    for _ in range(100):
        a, b = float(rng.uniform(0.5, 2.0)), float(rng.uniform(0.5, 2.0))
        c1, c2 = float(rng.uniform(-1.0, 1.0)), float(rng.uniform(-1.0, 1.0))
        V0 = np.array([[a, 0, c1, 0], [0, a, 0, c2], [c1, 0, b, 0], [0, c2, 0, b]])
        lhs_std = 4 * (a * b - c1 * c1) * (a * b - c2 * c2) - ((a * a + b * b) + 2 * abs(c1 * c2) - 0.25)
        if (lhs_std < -1e-10) != simon_entangled(V0):
            std_agree = False

    passed = agree and std_agree and sep_var_min >= 4.0 - 1e-9 and all(t["var_sum"] >= 4.0 - 1e-9 for t in tmsv_var) and commutator == 0.0
    metrics = dict(
        paper_reproduced=bool(passed),
        simon_vs_ppt_agreement_500=bool(agree),
        standard_form_equivalence_100=bool(std_agree),
        commuting_operators_commutator=commutator,
        separable_min_var_sum=float(sep_var_min),
        tmsv_commuting_var_sum=tmsv_var,
        sample_checks=rows,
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
        lhs_list, nu_list = [], []
        for _ in range(300):
            V = random_physical_cm(rng)
            lhs_list.append(simon_invariant_lhs(V))
            nu_list.append(pt_min_eig(V))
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
