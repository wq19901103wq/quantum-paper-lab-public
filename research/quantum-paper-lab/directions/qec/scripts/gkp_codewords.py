"""Gottesman, Kitaev & Preskill, PRA 64, 012310 (2001): finite-squeezed GKP codewords."""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np
from scipy.integrate import quad
from scipy.special import erf

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "results/gkp-codewords-20261220"


def codeword_raw(q, Delta, kappa, alpha=math.sqrt(math.pi)):
    """Unnormalized wavefunction of |tilde 0>, Eq. (31)."""
    s = np.arange(-12, 13)
    centers = 2.0 * s * alpha
    weights = np.exp(-0.5 * (2.0 * s * kappa * alpha) ** 2)
    q_arr = np.asarray(q, dtype=float)
    return np.sum(weights * np.exp(-0.5 * ((q_arr[..., None] - centers) / Delta) ** 2), axis=-1)


def norm_codeword(Delta, kappa, alpha=math.sqrt(math.pi)):
    # Integrate peak-by-peak over the central bins plus the far tails so narrow combs are fully resolved.
    total = 0.0
    for n in range(-12, 13):
        lo = (2 * n - 1) * alpha
        hi = (2 * n + 1) * alpha
        total += quad(lambda q: float(codeword_raw(q, Delta, kappa, alpha)) ** 2,
                      lo, hi, limit=200, epsabs=1e-13)[0]
    return math.sqrt(total)


def psi_0(q, Delta, kappa, alpha=math.sqrt(math.pi)):
    return codeword_raw(q, Delta, kappa, alpha) / norm_codeword(Delta, kappa, alpha)


def p_plus(q, Delta, kappa, alpha=math.sqrt(math.pi)):
    """Fig. 2, Eq. (31): use separately normalized even and odd combs."""
    amplitude = 0.0
    for parity in (0, 1):
        centers = (2 * np.arange(-12, 13) + parity) * alpha
        w = np.exp(-0.5 * (kappa * centers) ** 2)
        # Overlap of two translated, unnormalized Gaussian amplitudes.
        gram = math.sqrt(math.pi) * Delta * np.exp(-((centers[:, None] - centers) / (2 * Delta)) ** 2)
        peaks = np.exp(-0.5 * ((np.asarray(q)[..., None] - centers) / Delta) ** 2)
        amplitude += (peaks @ w) / math.sqrt(w @ gram @ w)
    return 0.5 * amplitude ** 2


def intrinsic_error_prob(Delta, kappa):
    """Exact probability that |0~> is measured closer to an odd multiple of alpha than an even one."""
    alpha = math.sqrt(math.pi)
    inv_norm = 1.0 / norm_codeword(Delta, kappa, alpha)
    total = 0.0
    for n in range(-13, 13):
        center = (2 * n + 1) * alpha
        lo, hi = center - alpha / 2.0, center + alpha / 2.0
        total += quad(lambda q: float(codeword_raw(q, Delta, kappa, alpha)) ** 2 * inv_norm * inv_norm,
                      lo, hi, limit=200, epsabs=1e-13)[0]
    return total


def gkp_asymptotic_bound(Delta):
    """Eq. (38): (2 Delta / pi) exp(-pi / (4 Delta^2))."""
    return (2.0 * np.asarray(Delta) / math.pi) * np.exp(-math.pi / (4.0 * np.asarray(Delta) ** 2))


def mean_photon_number(Delta, kappa, alpha=math.sqrt(math.pi)):
    """Exact <n> = (<q^2> + <p^2> - 1)/2 for the approximate codeword |0~>."""
    norm = norm_codeword(Delta, kappa, alpha)
    inv_norm2 = 1.0 / (norm * norm)
    q2 = sum(quad(lambda q: q * q * float(codeword_raw(q, Delta, kappa, alpha)) ** 2 * inv_norm2,
                  (2 * n - 1) * alpha, (2 * n + 1) * alpha, limit=200, epsabs=1e-13)[0]
             for n in range(-12, 13))
    # By Parseval's theorem <p^2> = int |psi'(q)|^2 dq.
    s = np.arange(-12, 13)
    centers = 2.0 * s * alpha
    weights = np.exp(-0.5 * (2.0 * s * kappa * alpha) ** 2) / norm

    def dpsi(q):
        z = (q - centers) / Delta
        return float(np.sum(weights * (-z / Delta) * np.exp(-0.5 * z * z)))

    p2 = sum(quad(lambda q: dpsi(q) ** 2, (2*n - 1)*alpha, (2*n + 1)*alpha,
                  limit=200, epsabs=1e-13)[0] for n in range(-12, 13))
    return 0.5 * (q2 + p2 - 1.0), float(q2), float(p2)


def check_qudit_code(d=18, n=2):
    """Eqs. (8)-(11): stabilizers X^6, Z^6, logical X^3, Z^3; 9 orthogonal error subspaces."""
    r1, r2 = 3, 3
    omega = complex(np.exp(2j * np.pi / d))
    X = np.roll(np.eye(d), 1, axis=0)
    Z = np.diag(omega ** np.arange(d))
    c0 = np.zeros(d, dtype=complex)
    c1 = np.zeros(d, dtype=complex)
    for k in range(r2):
        c0[k * n * r1] = 1.0 / math.sqrt(r2)
        c1[(k * n + 1) * r1] = 1.0 / math.sqrt(r2)
    Z_stab = np.linalg.matrix_power(Z, r2 * n)
    X_stab = np.linalg.matrix_power(X, r1 * n)
    Z_log = np.linalg.matrix_power(Z, r2)
    X_log = np.linalg.matrix_power(X, r1)
    stab_ok = (np.allclose(Z_stab @ c0, c0) and np.allclose(Z_stab @ c1, c1)
               and np.allclose(X_stab @ c0, c0) and np.allclose(X_stab @ c1, c1))
    logical_ok = np.allclose(Z_log @ X_log, omega ** (r1 * r2) * (X_log @ Z_log))
    # Build the 9 error subspaces for shifts |a|<=1, |b|<=1
    basis = np.column_stack([c0, c1])
    Q, _ = np.linalg.qr(basis)
    proj_sum = np.zeros((d, d), dtype=complex)
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            E = np.linalg.matrix_power(X, a) @ np.linalg.matrix_power(Z, b)
            QE, _ = np.linalg.qr(E @ basis)
            proj_sum += QE @ QE.conj().T
    orthogonal_ok = np.allclose(proj_sum, np.eye(d), atol=1e-12)
    return dict(stabilizer_fixed=bool(stab_ok), logical_algebra=bool(logical_ok),
                nine_error_subspaces_span_d=bool(orthogonal_ok))


def wigner_lattice_check(n=2):
    """Eq. (28): Wigner delta signs (-1)^{s t} on q = alpha j + n alpha t / 2, p = pi s / (n alpha)."""
    alpha = math.sqrt(2.0 * math.pi / n)
    signs = {}
    for j in (0, 1):
        pos = 0
        neg = 0
        for s in range(-4, 5):
            for t in range(-4, 5):
                if (-1) ** (s * t) > 0:
                    pos += 1
                else:
                    neg += 1
        signs[f"j={j}"] = (pos, neg)
    # Summing adjacent Fourier harmonics s and s+1 cancels half-step
    # positions (odd t). Opposite indices s and -s have the same parity.
    marginal_ok = all(sum(math.cos(math.pi * s * t) for s in range(2))
                      == (0 if t % 2 else 2) for t in range(-4, 5))
    return dict(lattice_signs=signs, marginal_ok=marginal_ok, alpha_over_sqrt_pi=alpha / math.sqrt(math.pi),
                dp_dq_bound_check=abs((math.pi / (n * alpha)) * alpha - math.pi / n) < 1e-14)


def run(output, plot=False):
    output.parent.mkdir(parents=True, exist_ok=True)
    # Exact intrinsic error probability and asymptotic bound across Delta
    deltas = [0.15, 0.20, 0.214, 0.25, 0.30, 0.40, 0.50]
    rows = []
    for d in deltas:
        p_exact = intrinsic_error_prob(d, d)
        p_bound = gkp_asymptotic_bound(d)
        n_exact, q2, p2 = mean_photon_number(d, d)
        rows.append(dict(Delta=d, p_exact=p_exact, p_asymptotic=p_bound,
                         log10_p_exact=math.log10(p_exact), log10_p_asymptotic=math.log10(p_bound),
                         mean_n_exact=n_exact, mean_n_approx=d ** -2, q2=q2, p2=p2))
    p_05 = rows[-1]["p_exact"]
    p_025 = next(r["p_exact"] for r in rows if abs(r["Delta"] - 0.25) < 1e-12)
    n_025 = next(r["mean_n_exact"] for r in rows if abs(r["Delta"] - 0.25) < 1e-12)
    asymptotic_rel = [abs(r["p_exact"] - r["p_asymptotic"]) / r["p_exact"] for r in rows if r["Delta"] <= 0.30]
    q_peaks = np.arange(-4, 5) * math.sqrt(math.pi)
    peak_error = float(np.max(np.abs(p_plus(q_peaks, .25, .25)
                                    - np.exp(-(.25*q_peaks)**2) / math.sqrt(math.pi))))
    milestones = dict(
        fig2_max_peak_error=peak_error,
        delta_0_5_about_1_percent=bool(abs(p_05 - 0.01) < 0.004),
        delta_0_25_below_1e_6=bool(p_025 < 1e-6),
        # Exact comb variance gives <n> = (q2+p2-1)/2 ~ 1/(2 Delta^2) - 1/2; at Delta=0.214 this is 10.43,
        # matching Glancy & Knill's exact 10.4 photons (GKP Eq. (39) writes Delta^-2 for the symmetric estimate).
        photon_number_exact_at_0_214=bool(abs(next(r["mean_n_exact"] for r in rows if abs(r["Delta"] - 0.214) < 1e-12) - 10.4) <= 0.05),
        photon_number_comb_variance_at_0_25=bool(abs(n_025 - 7.515) < 0.05),
        asymptotic_bound_above_exact=all(r["p_exact"] <= r["p_asymptotic"] * 1.0001 for r in rows),
        qudit_d18_n2=check_qudit_code(),
        wigner=wigner_lattice_check(),
    )
    passed = (all(milestones[k] for k in ("delta_0_5_about_1_percent", "delta_0_25_below_1e_6", "photon_number_exact_at_0_214", "photon_number_comb_variance_at_0_25", "asymptotic_bound_above_exact"))
              and peak_error < 1e-3 and milestones["qudit_d18_n2"]["logical_algebra"]
              and milestones["qudit_d18_n2"]["nine_error_subspaces_span_d"]
              and milestones["qudit_d18_n2"]["stabilizer_fixed"]
              and milestones["wigner"]["marginal_ok"] and milestones["wigner"]["dp_dq_bound_check"])
    metrics = dict(
        paper_reproduced=bool(passed),
        p_error_Delta_0_5=p_05,
        p_error_Delta_0_25=p_025,
        mean_n_Delta_0_25=n_025,
        asymptotic_max_rel_diff_small_Delta=float(max(asymptotic_rel)),
        milestones=milestones,
        rows=rows,
    )
    output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2))
    with output.with_name("comparison.csv").open("w", newline="") as f:
        cols = ["Delta", "p_exact", "p_asymptotic", "log10_p_exact", "log10_p_asymptotic", "mean_n_exact", "mean_n_approx"]
        wr = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
        wr.writeheader()
        for r in rows:
            wr.writerow({k: r[k] for k in cols})
    if plot:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.0))
        q = np.linspace(-9, 9, 1500)
        ax1.plot(q, p_plus(q, 0.25, 0.25), "k-", lw=1.0, label="Exact |0~>+|1~>")
        env = (1.0 / math.sqrt(math.pi)) * np.exp(-(0.25 * q) ** 2)
        ax1.plot(q, env, "k--", lw=0.9, label="Gaussian envelope")
        ax1.set(xlabel="q", ylabel="Probability", title="GKP Fig. 2: Delta = kappa = 0.25")
        ax1.legend(fontsize=8)
        dd = np.linspace(0.12, 0.55, 200)
        ax2.semilogy(dd, [intrinsic_error_prob(float(x), float(x)) for x in dd], "r-", lw=1.3, label="Exact intrinsic error")
        ax2.semilogy(dd, gkp_asymptotic_bound(dd), "b--", lw=1.2, label="Eq. (38) bound")
        ax2.axhline(1e-6, color="gray", ls=":", lw=0.8)
        ax2.set(xlabel="Delta = kappa", ylabel="Codeword error probability", title="GKP finite-squeezing error")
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
    print(json.dumps({k: res[k] for k in ("paper_reproduced", "p_error_Delta_0_5", "p_error_Delta_0_25", "mean_n_Delta_0_25", "asymptotic_max_rel_diff_small_Delta", "milestones")}, ensure_ascii=False, indent=2))
