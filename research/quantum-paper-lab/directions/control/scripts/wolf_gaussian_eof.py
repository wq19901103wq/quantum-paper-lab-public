"""Wolf, Giedke, Kruger, Werner & Cirac, PRA 69, 052320 (2004): Gaussian entanglement of formation."""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np
from scipy.optimize import minimize_scalar

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "results/wolf-gaussian-eof-20261220"


def H(r):
    """Eq. (8): entropy of a thermal mode with mean photon number sinh^2(r), in ebits."""
    n = math.sinh(r) ** 2
    return (math.log1p(n) + n * math.log1p(1 / n)) / math.log(2) if n else 0.0


def symplectic_eigenvalues(cm):
    """Symplectic eigenvalues in interleaved (Q1,P1,Q2,P2,...) order, vacuum=1."""
    omega = np.kron(np.eye(len(cm) // 2), [[0, 1], [-1, 0]])
    return np.sort(np.abs(np.linalg.eigvals(1j * omega @ cm)))[::2]


def pt_min_sympl(cm):
    """Smallest PT symplectic eigenvalue for a two-mode CM in (Q1,Q2,P1,P2) ordering (vacuum=1)."""
    lam = np.diag([1.0, 1.0, 1.0, -1.0])
    pt = lam @ cm @ lam
    omega = np.block([[np.zeros((2, 2)), np.eye(2)], [-np.eye(2), np.zeros((2, 2))]])
    vals = np.abs(np.linalg.eigvals(1j * omega @ pt))
    return float(np.min(vals))


def eg_symmetric(n, kq, kp):
    """Symmetric-state E_G; the PT eigenvalue of a pure TMSV is exp(-2r)."""
    prod = (n + min(kq, kp)) * (n - max(kq, kp))
    return H(-0.25 * math.log(min(prod, 1.0)))


def eg_general(na, nb, kq, kp):
    """Eqs. (26)-(30) via the 1D rim parameterization of det(Cq-X)=det(X-Cp^{-1})=0."""
    Cq = np.array([[na, kq], [kq, nb]])
    Cp = np.array([[na, kp], [kp, nb]])
    Cp_inv = np.linalg.inv(Cp)
    M = Cq - Cp_inv
    w, V = np.linalg.eigh(M)
    roundoff = 32 * np.finfo(float).eps * max(np.linalg.norm(Cq), np.linalg.norm(Cp_inv))
    if w[0] < -roundoff:
        raise ValueError("Nonphysical covariance: C_q does not dominate C_p^-1")

    def correlation(X):
        return abs(X[0, 1]) / math.sqrt(np.linalg.det(X))

    if w[1] <= roundoff:
        rho = correlation(Cq)
        return H(0.5 * math.asinh(rho)), 1 + rho * rho
    cm = np.block([[Cq, np.zeros((2, 2))], [np.zeros((2, 2)), Cp]])
    if pt_min_sympl(cm) >= 1:
        return 0.0, 1.0
    if w[0] <= roundoff:
        direction = w[1] * np.outer(V[:, 1], V[:, 1])
        res = minimize_scalar(lambda t: correlation(Cp_inv + t * direction),
                              bounds=(0, 1), method="bounded", options={"xatol": 1e-12})
        rho = min(correlation(Cp_inv), correlation(Cp_inv + direction), res.fun)
        return H(0.5 * math.asinh(rho)), 1 + rho * rho

    def m_of(theta):
        c, s = math.cos(theta), math.sin(theta)
        u = V @ np.array([c, s])
        lam = (w[0] * w[1]) / (w[0] * s * s + w[1] * c * c)
        X = Cp_inv + lam * np.outer(u, u)
        return correlation(X)

    ths = np.linspace(0.0, math.pi, 201)[:-1]
    vals = [m_of(t) for t in ths]
    rho = min(vals)
    step = ths[1]
    for i, value in enumerate(vals):
        if value <= min(vals[i - 1], vals[(i + 1) % len(vals)]):
            res = minimize_scalar(m_of, bounds=(ths[i] - step, ths[i] + step),
                                  method="bounded", options={"xatol": 1e-12})
            rho = min(rho, res.fun)
    return H(0.5 * math.asinh(rho)), 1 + rho * rho


def joint_pure_entropy(r1, r2):
    """Reduce the four-mode pure product across (A1,A2)|(B1,B2), then take its entropy."""
    local = np.diag(np.repeat([math.cosh(2 * r1), math.cosh(2 * r2)], 2))
    cross = np.kron(np.diag([math.sinh(2 * r1), math.sinh(2 * r2)]), np.diag([-1, 1]))
    joint = np.block([[local, cross], [cross, local]])  # A1,A2,B1,B2
    alice = joint[:4, :4]
    photons = np.maximum((symplectic_eigenvalues(alice) - 1) / 2, 0)
    return sum((n + 1) * math.log2(n + 1) - n * math.log2(n) for n in photons if n > 0)


def fiber_eg(r, ell, tau, mode="symmetric"):
    """Eqs. (34)-(35): E_G after fiber transmission of length ell/l_A with temperature tau."""
    n_th = 1.0 / math.expm1(1.0 / tau) if tau > 0 else 0.0
    c, s = math.cosh(2 * r), math.sinh(2 * r)
    if mode == "symmetric":
        T1 = T2 = math.exp(-0.5 * ell)
    else:
        T1, T2 = math.exp(-ell), 1.0
    c1 = c * T1 * T1 + (2 * n_th + 1) * (1 - T1 * T1)
    c2 = c * T2 * T2 + (2 * n_th + 1) * (1 - T2 * T2)
    sp = s * T1 * T2
    if abs(c1 - c2) < 1e-12:
        nu_pt = math.exp(-2 * r - ell) - (2 * n_th + 1) * math.expm1(-ell)
        return H(-0.5 * math.log(min(nu_pt, 1.0)))
    return eg_general(c1, c2, -sp, sp)[0]


def run(output, plot=False):
    output.parent.mkdir(parents=True, exist_ok=True)
    # 1. Symmetric formula vs general 2x2 X optimization (60 random physical symmetric CMs).
    rng = np.random.default_rng(20261220)
    max_diff_sym = 0.0
    for _ in range(60):
        r = float(rng.uniform(0.05, 1.5))
        c, s = math.cosh(2 * r), math.sinh(2 * r)
        # Symmetric local loss + thermal noise keeps symmetric form
        T1 = float(rng.uniform(0.4, 1.0))
        n_th = float(rng.uniform(0.0, 2.0))
        n = c * T1 * T1 + (2 * n_th + 1) * (1 - T1 * T1)
        kq = -s * T1 * T1
        kp = -kq
        e_sym = eg_symmetric(n, kq, kp)
        e_gen, _ = eg_general(n, n, kq, kp)
        max_diff_sym = max(max_diff_sym, abs(e_sym - e_gen))

    # 2. Pure-state additivity checked with the joint reduced covariance.
    add_diff = 0.0
    for r1, r2 in rng.uniform(0.05, 1.5, size=(20, 2)):
        add_diff = max(add_diff, abs(joint_pure_entropy(r1, r2) - (H(r1) + H(r2))))
    q = math.tanh(1.0) ** 2
    probabilities = (1 - q) * q ** np.arange(256)
    origin_reference = float(-probabilities @ np.log2(probabilities))

    # 3. Figs. 2 & 3: r=1 fiber transmission, symmetric vs asymmetric at tau=0 and tau=1.
    ells = np.linspace(0.0, 3.0, 31)
    curves = {}
    for tau in (0.0, 1.0):
        curves[f"tau_{tau}_sym"] = [fiber_eg(1.0, float(l), tau, "symmetric") for l in ells]
        curves[f"tau_{tau}_asym"] = [fiber_eg(1.0, float(l), tau, "asymmetric") for l in ells]
    asym_wins_zero = all(a >= s - 1e-9 for a, s in zip(curves["tau_0.0_asym"], curves["tau_0.0_sym"]))
    # At tau=1, the crossover occurs around l/l_A ~ 0.1 and symmetric wins until both become separable (~0.5)
    sym_wins_long_tau1 = all(s > a for a, s in zip(curves["tau_1.0_asym"][2:5], curves["tau_1.0_sym"][2:5]))
    cross_idx = next((i for i in range(1, len(ells))
                      if curves["tau_1.0_sym"][i] - curves["tau_1.0_asym"][i] > 1e-9), None)
    cross_ell = float(ells[cross_idx]) if cross_idx is not None else None

    # 4. Fig. 4: saturation of E_G with increasing initial squeezing r after symmetric transmission.
    sat_rows = []
    for ell in (0.2, 0.5, 1.0):
        vals = [fiber_eg(float(r), ell, 0.0, "symmetric") for r in (0.5, 1.0, 2.0, 4.0, 8.0)]
        rel_gain_last = (vals[-1] - vals[-2]) / vals[-1]
        sat_rows.append(dict(ell=ell, E_r0_5=vals[0], E_r1=vals[1], E_r2=vals[2], E_r8=vals[-1],
                             rel_gain_r4_to_r8=float(rel_gain_last)))

    metrics = dict(
        paper_reproduced=False,
        pure_joint_additivity_max_diff=float(add_diff),
        pure_joint_additivity_passed=bool(add_diff < 1e-9),
        fig2_origin_fock_entropy=origin_reference,
        fig2_origin_max_diff=max(abs(values[0] - origin_reference) for values in curves.values()),
        symmetric_closed_vs_general_max_diff=float(max_diff_sym),
        fig2_tau0_asymmetric_always_ge_symmetric=bool(asym_wins_zero),
        fig3_tau1_symmetric_wins_long_range=bool(sym_wins_long_tau1),
        fig3_crossover_ell=cross_ell,
        fig3_E_at_l3=dict(symmetric=float(curves["tau_1.0_sym"][-1]), asymmetric=float(curves["tau_1.0_asym"][-1])),
        fig4_saturation=sat_rows,
        fig4_local_saturation_check=all(0 <= row["rel_gain_r4_to_r8"] < 0.02 for row in sat_rows),
        curves=dict(ell=ells.tolist(), **curves),
        note="Vacuum CM = 1; E_G in ebits. Fig. 2 origin checked against the TMSV Fock spectrum. Figs. 2–4 curves are local calculations pending full comparison. Mixed-state additivity remains unchecked.",
    )
    output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2))
    with output.with_name("comparison.csv").open("w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=["ell", "E_r0_5", "E_r1", "E_r2", "E_r8", "rel_gain_r4_to_r8"], lineterminator="\n")
        wr.writeheader()
        wr.writerows(sat_rows)
    if plot:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.0))
        for tau, ls in ((0.0, "-"), (1.0, "--")):
            ax1.plot(ells, curves[f"tau_{tau}_asym"], color="#1f77b4", ls=ls, lw=1.3, label=f"asym tau={tau}")
            ax1.plot(ells, curves[f"tau_{tau}_sym"], color="#d62728", ls=ls, lw=1.3, label=f"sym tau={tau}")
        ax1.set(xlabel="l / l_A", ylabel="E_G (ebits)", title="Wolf et al. Figs. 2-3 (r=1)")
        ax1.legend(fontsize=8)
        for ell in (0.2, 0.5, 1.0):
            rs = np.linspace(0.1, 4.0, 40)
            ax2.plot(rs, [fiber_eg(float(r), ell, 0.0, "symmetric") for r in rs], lw=1.3, label=f"l/l_A={ell}")
        ax2.set(xlabel="Initial squeezing r", ylabel="E_G (ebits)", title="Fig. 4: saturation with squeezing")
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
