"""Kitaev, Physics-Uspekhi 44, 131 (2001): unpaired Majorana fermions in quantum wires."""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np
from scipy.optimize import curve_fit

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "results/kitaev-majorana-wire-20261220"


def majorana_matrix(L, w, mu, delta):
    """Real antisymmetric 2L x 2L matrix A in H = (i/4) sum A_lm c_l c_m (Eqs. 3, 5, 6)."""
    A = np.zeros((2 * L, 2 * L))
    for j in range(L):
        # -mu/2 i c_{2j-1} c_{2j} -> A[2j, 2j+1] = -2 mu? Check: (i/4)*(A12 c1 c2 + A21 c2 c1) = (i/2) A12 c1 c2.
        # Eq. (6) has (i/2)(-mu c1 c2) -> A12 = -mu.
        A[2 * j, 2 * j + 1] = -mu
        A[2 * j + 1, 2 * j] = mu
        if j < L - 1:
            # (w+Delta) c_{2j} c_{2j+1} + (-w+Delta) c_{2j-1} c_{2j+2}
            A[2 * j + 1, 2 * j + 2] = w + delta
            A[2 * j + 2, 2 * j + 1] = -(w + delta)
            A[2 * j, 2 * j + 3] = -w + delta
            A[2 * j + 3, 2 * j] = w - delta
    return A


def single_particle_energies(L, w, mu, delta):
    A = majorana_matrix(L, w, mu, delta)
    ev = np.sort(np.abs(np.linalg.eigvals(1j * A).real))
    return ev[::2]


def x_pm(w, mu, delta):
    """Eq. (14): x_pm = (-mu +- sqrt(mu^2 - 4w^2 + 4 Delta^2)) / (2(w + Delta))."""
    disc = np.sqrt(complex(mu * mu - 4 * w * w + 4 * delta * delta))
    return (-mu + disc) / (2 * (w + delta)), (-mu - disc) / (2 * (w + delta))


def pfaffian_4x4(B):
    return B[0, 1] * B[2, 3] + B[0, 3] * B[1, 2] - B[0, 2] * B[1, 3]


def run(output, plot=False):
    output.parent.mkdir(parents=True, exist_ok=True)
    # 1. Bulk spectrum gap (Eq. 13) and Majorana number (Eq. 26) for trivial vs topological parameters.
    phase_rows = []
    for w, mu, dl in ((1.0, 3.0, 0.8), (1.0, 0.5, 0.8), (1.0, -0.5, 0.8), (1.0, 0.5, 0.0)):
        qs = np.linspace(0, 2 * math.pi, 401)
        eps = np.sqrt((2 * w * np.cos(qs) + mu) ** 2 + 4 * dl * dl * np.sin(qs) ** 2)
        gap = float(np.min(eps))
        # Eq. (26): sgn Pf B(0) * sgn Pf B(pi). For single-band wire, Pf B(q) ~ -(2w cos q + mu)
        pf0 = -(2 * w + mu)
        pfpi = -(-2 * w + mu)
        M = float(np.sign(pf0) * np.sign(pfpi)) if dl != 0 else None
        phase_rows.append(dict(w=w, mu=mu, delta=dl, bulk_gap=gap, Majorana_number=M))

    # 2. Exact zero-mode localization factors (Eq. 14) and finite-size splitting epsilon_min(L) ~ exp(-L/l0) (Eq. 15).
    w, mu, dl = 1.0, 0.5, 0.8
    xp, xm = x_pm(w, mu, dl)
    inv_l0 = min(abs(math.log(abs(xp))), abs(math.log(abs(xm))))
    l0_theory = 1.0 / inv_l0
    Ls = np.array([8, 9, 10, 11, 12, 13, 14])
    gaps = []
    for L in Ls:
        en = single_particle_energies(int(L), w, mu, dl)
        gaps.append(float(en[0]))
    gaps = np.array(gaps)
    # Fit log(gap) = a - L/l0
    slope, intercept = np.polyfit(Ls, np.log(gaps), 1)
    l0_fit = float(-1.0 / slope)

    # 3. Special point w=Delta=1, mu=0 (Eq. 7): exact zero modes for any L>=2, ground-state double degeneracy.
    en_special = single_particle_energies(20, 1.0, 0.0, 1.0)
    n_zero = int(np.sum(en_special < 1e-8))
    # Trivial phase 2w < |mu| has no zero modes
    en_trivial = single_particle_energies(20, 1.0, 3.0, 0.8)

    # Exact zero-mode eigenvector profile (Eq. 14, 1-based j=1..L): b' ~ sum_j (x_+^j - x_-^j) c_{2j-1}
    L_test = 14
    w_eig, v_eig = np.linalg.eigh(1j * majorana_matrix(L_test, w, mu, dl))
    idx_z = np.argsort(np.abs(w_eig))[:2]
    pred = xp ** np.arange(1, L_test + 1) - xm ** np.arange(1, L_test + 1)
    pred /= np.linalg.norm(pred)
    odd_mode = v_eig[0::2, idx_z[0]]
    odd_mode = odd_mode / np.linalg.norm(odd_mode)
    zero_mode_overlap = float(abs(np.vdot(odd_mode, pred)))

    passed = (1 - zero_mode_overlap <= 1e-9 and n_zero == 1
              and float(np.min(en_trivial)) > 0.1
              and phase_rows[0]["Majorana_number"] == 1.0 and phase_rows[1]["Majorana_number"] == -1.0)
    metrics = dict(
        paper_reproduced=False,
        local_checks_passed=bool(passed),
        phase_checks=phase_rows,
        topological_point=dict(w=w, mu=mu, delta=dl, x_plus=abs(xp), x_minus=abs(xm),
                               l0_analytic=l0_theory, l0_fit=l0_fit, fit_relative_error=abs(l0_fit/l0_theory-1), fit_L=[8,14],
                               relative_diff=float(abs(l0_fit - l0_theory) / l0_theory),
                               zero_mode_profile_overlap=zero_mode_overlap),
        splitting_vs_L=[dict(L=int(l), min_excitation=g) for l, g in zip(Ls, gaps)],
        special_point_zero_modes=n_zero,
        note="Majorana quadratic matrix A diagonalized directly; splitting epsilon_min(L) fit against Kitaev's Eq. (14)-(15) localization length l0.",
    )
    output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2))
    with output.with_name("comparison.csv").open("w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=["L", "min_excitation"], lineterminator="\n")
        wr.writeheader()
        wr.writerows(metrics["splitting_vs_L"])
    if plot:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.0))
        qs = np.linspace(-math.pi, math.pi, 401)
        for mu_v, col in ((3.0, "#1f77b4"), (0.5, "#d62728")):
            ax1.plot(qs, np.sqrt((2 * w * np.cos(qs) + mu_v) ** 2 + 4 * dl * dl * np.sin(qs) ** 2), color=col, label=f"mu={mu_v}")
        ax1.set(xlabel="Momentum q", ylabel="Bulk quasiparticle energy", title="Kitaev Eq. (13): bulk spectrum")
        ax1.legend(fontsize=8)
        ax2.semilogy(Ls, gaps, "o-", label="Exact min excitation")
        ax2.semilogy(Ls, np.exp(intercept - Ls / l0_theory), "k--", label=f"exp(-L/l0), l0={l0_theory:.3f}")
        ax2.set(xlabel="Chain length L", ylabel="Lowest excitation energy", title="Eq. (15): exponential splitting")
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
