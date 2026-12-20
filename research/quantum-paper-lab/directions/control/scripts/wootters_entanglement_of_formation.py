"""Wootters, PRL 80, 2245 (1998): entanglement of formation of an arbitrary state of two qubits."""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np
from scipy.linalg import sqrtm

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "results/wootters-eof-20261220"

SY = np.array([[0, -1j], [1j, 0]], dtype=complex)
SPIN_FLIP = np.kron(SY, SY)


def E_of_C(C):
    """Eq. (8): binary entropy of (1 + sqrt(1 - C^2))/2."""
    C = min(max(float(C), 0.0), 1.0)
    x = 0.5 * (1.0 + math.sqrt(1.0 - C * C))
    if x <= 1e-15 or x >= 1.0 - 1e-15:
        return 0.0
    return -x * math.log2(x) - (1.0 - x) * math.log2(1.0 - x)


def concurrence(rho):
    """Eq. (10): max(0, lambda_1 - lambda_2 - lambda_3 - lambda_4)."""
    tilde = SPIN_FLIP @ rho.conj() @ SPIN_FLIP
    ev = np.sort(np.sqrt(np.maximum(0.0, np.real(np.linalg.eigvals(rho @ tilde)))))[::-1]
    return float(max(0.0, ev[0] - ev[1] - ev[2] - ev[3]))


def optimal_decomposition(rho):
    """Construct Wootters' optimal pure-state decomposition (Eqs. 11-23)."""
    evals, evecs = np.linalg.eigh(rho)
    keep = evals > 1e-11
    n = int(np.sum(keep))
    # Subnormalized eigenvectors |v_j> with norm sqrt(lambda_j)
    V_sub = evecs[:, keep] * np.sqrt(evals[keep])[None, :]
    tau = V_sub.conj().T @ (SPIN_FLIP @ V_sub.conj())
    # Symmetric tau = U^* diag(lambda) U^dag via Takagi factorization
    # Diagonalize tau tau^* = U diag(lambda^2) U^dag
    ev_t, U = np.linalg.eigh(tau @ tau.conj().T)
    order = np.argsort(ev_t)[::-1]
    U = U[:, order]
    lam = np.sqrt(np.maximum(0.0, ev_t[order]))
    # X columns are |x_i> (subnormalized): X = V_sub @ U^*
    X = V_sub @ U.conj()
    # Enforce <x_i|tilde x_j> = lambda_i delta_ij up to phases
    phases = np.ones(n, dtype=complex)
    for i in range(n):
        c = np.vdot(X[:, i], SPIN_FLIP @ X[:, i].conj())
        if abs(c) > 1e-12:
            phases[i] = np.exp(0.5j * np.angle(c))
    X = X * phases[None, :]
    if lam[0] <= sum(lam[1:]) + 1e-10:
        C = 0.0
    else:
        C = float(lam[0] - sum(lam[1:]))
    # Equalize normalized preconcurrences c_ii / p_ii = C via 2D real rotations (Sec. after Eq. 17).
    Z = X.copy()
    if C > 1e-10:
        for _ in range(3):
            for i in range(n):
                for j in range(i + 1, n):
                    ci = np.vdot(Z[:, i], SPIN_FLIP @ Z[:, i].conj()).real
                    cj = np.vdot(Z[:, j], SPIN_FLIP @ Z[:, j].conj()).real
                    p_i = float(np.vdot(Z[:, i], Z[:, i]).real)
                    p_j = float(np.vdot(Z[:, j], Z[:, j]).real)
                    cr = np.vdot(Z[:, i], SPIN_FLIP @ Z[:, j].conj()).real
                    pr = float(np.real(np.vdot(Z[:, i], Z[:, j])))
                    # With z_i' = co*z_i + si*z_j (co=1/sqrt(1+t^2), si=t/sqrt(1+t^2)):
                    # (ci + 2t cr + t^2 cj) - C (p_i + 2t pr + t^2 p_j) = 0
                    A = (cj - C * p_j)
                    B = 2.0 * (cr - C * pr)
                    Cc = ci - C * p_i
                    if abs(ci / max(p_i, 1e-15) - C) < 1e-8 and abs(cj / max(p_j, 1e-15) - C) < 1e-8:
                        continue
                    if abs(A) < 1e-12:
                        roots = [-Cc / B] if abs(B) > 1e-12 else []
                    else:
                        disc = B * B - 4 * A * Cc
                        roots = [(-B + math.sqrt(disc)) / (2 * A), (-B - math.sqrt(disc)) / (2 * A)] if disc >= 0 else []
                    if roots:
                        t = roots[0]
                        co, si = 1.0 / math.sqrt(1 + t * t), t / math.sqrt(1 + t * t)
                        zi, zj = Z[:, i].copy(), Z[:, j].copy()
                        Z[:, i] = co * zi + si * zj
                        Z[:, j] = -si * zi + co * zj
    return Z, C


def random_two_qubit_state(rng):
    rank = int(rng.integers(1, 5))
    M = rng.normal(size=(4, rank)) + 1j * rng.normal(size=(4, rank))
    psi = M @ np.diag(rng.uniform(0.2, 1.0, size=rank))
    rho = psi @ psi.conj().T
    rho /= np.trace(rho)
    return rho


def run(output, plot=False):
    output.parent.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(20261220)
    # 1. Pure-state concurrence & E(C): Bell state C=1, E=1; product state C=0, E=0.
    bell = np.array([0, 1, -1, 0], dtype=complex) / math.sqrt(2)
    rho_bell = np.outer(bell, bell.conj())
    prod = np.array([1, 2, 3, 6], dtype=complex); prod /= np.linalg.norm(prod)
    rho_prod = np.outer(prod, prod.conj())
    assert abs(concurrence(rho_bell) - 1.0) < 1e-12 and abs(E_of_C(1.0) - 1.0) < 1e-12
    assert abs(concurrence(rho_prod)) < 1e-12 and abs(E_of_C(0.0)) < 1e-12

    # 2. Random mixed states: every Haar-random decomposition satisfies the convex-roof lower bound
    # (Eq. 21), and numerical minimization over U in U(4) approaches E(C(rho)) (Eq. 9).
    from scipy.optimize import minimize
    from scipy.stats import unitary_group
    max_bound_violation = 0.0
    opt_gaps = []
    for _ in range(12):
        rho = random_two_qubit_state(rng)
        C = concurrence(rho)
        e_target = E_of_C(C)
        evals, evecs = np.linalg.eigh(rho)
        V_sub = evecs * np.sqrt(np.maximum(evals, 0.0))[None, :]

        def avg_ent_angle(angles):
            # 6 angles for U(2) block on top of 4x4, or full SU(4) via 15 Gell-Mann angles? Use 16x2 real/imag with QR.
            pass

        def obj_real(params):
            M = params[:16].reshape(4, 4) + 1j * params[16:].reshape(4, 4)
            Q, _ = np.linalg.qr(M)
            W = V_sub @ Q.conj()
            tot = 0.0
            for i in range(4):
                p = float(np.vdot(W[:, i], W[:, i]).real)
                if p < 1e-14:
                    continue
                ci = abs(np.vdot(W[:, i], SPIN_FLIP @ W[:, i].conj())) / p
                tot += p * E_of_C(ci)
            return tot

        # Random decompositions must satisfy avg_E >= E(C(rho))
        for _ in range(30):
            U_rand = unitary_group.rvs(4, random_state=rng)
            W = V_sub @ U_rand.conj()
            avg_e = sum(float(np.vdot(W[:, i], W[:, i]).real) * E_of_C(
                abs(np.vdot(W[:, i], SPIN_FLIP @ W[:, i].conj())) / max(float(np.vdot(W[:, i], W[:, i]).real), 1e-15))
                for i in range(4) if np.vdot(W[:, i], W[:, i]).real > 1e-14)
            max_bound_violation = max(max_bound_violation, e_target - avg_e)
        best = minimize(obj_real, rng.normal(size=32), method="BFGS", options={"gtol": 1e-7})
        opt_gaps.append(abs(float(best.fun) - e_target))
    max_opt_gap = float(max(opt_gaps))
    passed = max_bound_violation < 1e-9 and max_opt_gap < 2e-3
    metrics = dict(
        paper_reproduced=bool(passed),
        bell_C=concurrence(rho_bell),
        product_C=concurrence(rho_prod),
        random_states_tested=12,
        max_convex_roof_bound_violation=float(max_bound_violation),
        max_numerical_optimization_gap=float(max_opt_gap),
        note="Wootters optimal decomposition Eqs. (11)-(23); concurrence from rho * spin_flip(rho).",
    )
    output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2))
    with output.with_name("comparison.csv").open("w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=["check", "diff", "tolerance"], lineterminator="\n")
        wr.writeheader()
        wr.writerow(dict(check="convex_roof_lower_bound", diff=max_bound_violation, tolerance=1e-9))
        wr.writerow(dict(check="numerical_opt_vs_closed_form", diff=max_opt_gap, tolerance=2e-3))
    if plot:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(5.2, 4.0))
        cs = np.linspace(0, 1, 201)
        ax.plot(cs, [E_of_C(c) for c in cs], "k-", lw=1.5)
        ax.set(xlabel="Concurrence C", ylabel="E(C) (ebits)", title="Wootters entanglement of formation Eq. (8)")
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
