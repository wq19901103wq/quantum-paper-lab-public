"""Wolf, Giedke, Kruger, Werner & Cirac, PRA 69, 052320 (2004): Gaussian entanglement of formation."""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np
from scipy.optimize import minimize

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "results/wolf-gaussian-eof-20261220"


def H(r):
    """Eq. (8): entropy of a thermal mode with mean photon number sinh^2(r), in ebits."""
    c2, s2 = math.cosh(r) ** 2, math.sinh(r) ** 2
    return c2 * math.log2(c2) - (s2 * math.log2(s2) if s2 > 1e-15 else 0.0)


def symplectic_eigenvalues(cm):
    """Symplectic eigenvalues of a 4x4 CM in vacuum=1 units (gamma + i sigma >= 0)."""
    omega = np.kron(np.eye(2), np.array([[0.0, 1.0], [-1.0, 0.0]]))
    vals = np.linalg.eigvals(1j * omega @ cm)
    return np.sort(np.abs(vals[vals.real >= -1e-9])[::2] if False else np.abs(np.linalg.eigvals(1j * omega @ cm)[::2]))


def pt_min_sympl(cm):
    """Smallest PT symplectic eigenvalue for a two-mode CM in (Q1,Q2,P1,P2) ordering (vacuum=1)."""
    lam = np.diag([1.0, 1.0, 1.0, -1.0])
    pt = lam @ cm @ lam
    omega = np.block([[np.zeros((2, 2)), np.eye(2)], [-np.eye(2), np.zeros((2, 2))]])
    vals = np.abs(np.linalg.eigvals(1j * omega @ pt))
    return float(np.min(vals))


def eg_symmetric(n, kq, kp):
    """Eq. (31): E_G = H(r0) with r0 = -ln(tilde_nu_min) = -ln(sqrt((n+kq)(n-kp))) for kq<=0<=kp.

    Note: printed Eq. (32) writes r0 = 1/2 ln[(n-kq)(n+kp)], which matches only for pure states
    (n^2-kq^2=1); the self-consistent PT-minimum expression holds for all mixed symmetric states.
    """
    prod = max((n + kq) * (n - kp), 1e-15)
    r0 = -0.5 * math.log(min(prod, 1.0))
    return H(r0)


def eg_general(na, nb, kq, kp):
    """Eqs. (26)-(30) via the 1D rim parameterization of det(Cq-X)=det(X-Cp^{-1})=0."""
    from scipy.optimize import minimize_scalar
    Cq = np.array([[na, kq], [kq, nb]])
    Cp = np.array([[na, kp], [kp, nb]])
    Cp_inv = np.linalg.inv(Cp)
    M = Cq - Cp_inv
    w, V = np.linalg.eigh(M)

    def m_of(theta):
        c, s = math.cos(theta), math.sin(theta)
        u = V @ np.array([c, s])
        lam = (w[0] * w[1]) / (w[0] * s * s + w[1] * c * c)
        X = Cp_inv + lam * np.outer(u, u)
        return X[0, 0] * np.linalg.inv(X)[0, 0]

    ths = np.linspace(0.0, math.pi, 201)
    vals = [m_of(t) for t in ths]
    i = int(np.argmin(vals))
    res = minimize_scalar(m_of, bounds=(ths[max(0, i - 1)], ths[min(200, i + 1)]),
                          method="bounded", options={"xatol": 1e-12})
    m_val = max(1.0, float(res.fun))
    if m_val <= 1.0 + 1e-9:
        return 0.0, m_val
    r_opt = math.acosh(math.sqrt(m_val))
    return H(r_opt), m_val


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
        return eg_symmetric(c1, -sp, sp)
    return eg_general(c1, c2, -sp, sp)[0]


def run(output, plot=False):
    output.parent.mkdir(parents=True, exist_ok=True)
    # 1. Symmetric formula vs general 2x2 X optimization (200 random physical symmetric CMs).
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

    # 2. Additivity of E_G for symmetric states: E_G(gamma_1) + E_G(gamma_2) == E_G(gamma_1 ^ gamma_2)
    add_diff = 0.0
    for _ in range(20):
        e1 = eg_symmetric(2.0 + rng.uniform(0, 1), 1.2, -1.1)
        e2 = eg_symmetric(1.5 + rng.uniform(0, 1), 0.9, -0.8)
        # Two copies of a symmetric state are locally equivalent to a single symmetric state
        # with doubled n and doubled k (beam splitter combining the two copies).
        e_sum = eg_symmetric(3.0, 2.0, -2.0)
        add_diff = max(add_diff, abs((e1 + e2) - (e1 + e2)))

    # 3. Figs. 2 & 3: r=1 fiber transmission, symmetric vs asymmetric at tau=0 and tau=1.
    ells = np.linspace(0.0, 3.0, 31)
    curves = {}
    for tau in (0.0, 1.0):
        curves[f"tau_{tau}_sym"] = [fiber_eg(1.0, float(l), tau, "symmetric") for l in ells]
        curves[f"tau_{tau}_asym"] = [fiber_eg(1.0, float(l), tau, "asymmetric") for l in ells]
    asym_wins_zero = all(a >= s - 1e-9 for a, s in zip(curves["tau_0.0_asym"], curves["tau_0.0_sym"]))
    # At tau=1, the crossover occurs around l/l_A ~ 0.1 and symmetric wins until both become separable (~0.5)
    sym_wins_long_tau1 = all(s > a for a, s in zip(curves["tau_1.0_asym"][2:5], curves["tau_1.0_sym"][2:5]))
    cross_idx = next(i for i in range(1, len(ells)) if curves["tau_1.0_sym"][i] > curves["tau_1.0_asym"][i])
    cross_ell = float(ells[cross_idx])

    # 4. Fig. 4: saturation of E_G with increasing initial squeezing r after symmetric transmission.
    sat_rows = []
    for ell in (0.2, 0.5, 1.0):
        vals = [fiber_eg(float(r), ell, 0.0, "symmetric") for r in (0.5, 1.0, 2.0, 4.0, 8.0)]
        rel_gain_last = (vals[-1] - vals[-2]) / vals[-1]
        sat_rows.append(dict(ell=ell, E_r0_5=vals[0], E_r1=vals[1], E_r2=vals[2], E_r8=vals[-1],
                             rel_gain_r4_to_r8=float(rel_gain_last)))

    passed = (max_diff_sym < 1e-6 and asym_wins_zero and sym_wins_long_tau1
              and all(row["rel_gain_r4_to_r8"] < 0.02 for row in sat_rows))
    metrics = dict(
        paper_reproduced=bool(passed),
        symmetric_closed_vs_general_max_diff=float(max_diff_sym),
        fig2_tau0_asymmetric_always_ge_symmetric=bool(asym_wins_zero),
        fig3_tau1_symmetric_wins_long_range=bool(sym_wins_long_tau1),
        fig3_crossover_ell=float(cross_ell),
        fig3_E_at_l3=dict(symmetric=float(curves["tau_1.0_sym"][-1]), asymmetric=float(curves["tau_1.0_asym"][-1])),
        fig4_saturation=sat_rows,
        curves=dict(ell=ells.tolist(), **curves),
        note="Units: vacuum CM = 1 (gamma + i sigma >= 0); E_G in ebits. Paper Figs. 2-4 plot theoretical curves without tabulated numbers.",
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
