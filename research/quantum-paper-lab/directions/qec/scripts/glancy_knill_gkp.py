"""Glancy & Knill, PRA 73, 012325 (2006): error analysis for encoding a qubit in an oscillator."""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np
from numpy.polynomial.legendre import leggauss
from scipy.integrate import quad
from scipy.optimize import brentq

from gkp_codewords import codeword_raw, intrinsic_error_prob, mean_photon_number, norm_codeword

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "results/glancy-knill-gkp-20261220"


def p_no_error(Delta, kappa, n_leg=80):
    """Eq. (24): probability that both x and p shifts of |0~> lie within [-sqrt(pi)/6, sqrt(pi)/6]."""
    norm = norm_codeword(Delta, kappa)
    half = math.sqrt(math.pi) / 6.0
    xg, wg = leggauss(n_leg)
    us = xg * half
    ws = wg * half
    s = np.arange(-12, 13)
    phases = np.exp(-1j * np.outer(us, 2.0 * s * math.sqrt(math.pi)))
    total = 0.0
    for u, wu in zip(us, ws):
        psis = np.array([float(codeword_raw(2.0 * ss * math.sqrt(math.pi) + u, Delta, kappa)) / norm for ss in s])
        mat = math.pi ** (-0.5) * np.abs(phases @ psis) ** 2
        total += wu * float(np.sum(ws * mat))
    return total


def correct_x_shift(u1, u2):
    """Eqs. (14)-(17): residual shift after x-error correction and whether a logical X occurred."""
    resid = u1 - 0.5 * float(np.mod(2.0 * u1 + 2.0 * u2 + math.sqrt(math.pi), 2.0 * math.sqrt(math.pi)) - math.sqrt(math.pi))
    logical_x = bool(math.floor((u1 + u2) / math.sqrt(math.pi) + 0.5) % 2)
    return resid, logical_x


def check_circuit_rule():
    rng = np.random.default_rng(20261220)
    max_err = 0.0
    for _ in range(2000):
        u1, u2 = rng.uniform(-1.2, 1.2, size=2)
        resid, lx = correct_x_shift(u1, u2)
        # Modulo 2*sqrt(pi), residual shift is -u2 (if no X) or -u2 +/- sqrt(pi) (if X)
        diff = (resid + u2 + math.sqrt(math.pi)) % (2.0 * math.sqrt(math.pi)) - math.sqrt(math.pi)
        expected_x = abs(u1 + u2) >= math.sqrt(math.pi) / 2.0
        if lx != expected_x or abs(abs(diff) - (math.sqrt(math.pi) if lx else 0.0)) > 1e-10:
            max_err = 1.0
    # Eqs. (15), (18): interchange x and p for the next correction.
    # Use the displacement sign in the exponent. Every measured sum after
    # the first round contains at most three bounded shifts.
    from itertools import product
    edge = 0.999 * math.sqrt(math.pi) / 6
    for u, v, a, b, c, d, e, f in product((-edge, edge), repeat=8):
        for j, (x, p) in enumerate(((a, b), (c, d), (e, f))):
            if j % 2 == 0:
                u, failed = correct_x_shift(u, x)
                v -= p
            else:
                v, failed = correct_x_shift(v, p)
                u -= x
            if failed:
                return False
        if not np.allclose([u, v], [-e, -d-f], rtol=0, atol=1e-12):
            return False
    return max_err == 0.0


def integrated_window(delta):
    """Independent Eq. (24) check. Integrate v analytically before u."""
    from scipy.integrate import quad
    half = math.sqrt(math.pi) / 6
    centers = 2 * math.sqrt(math.pi) * np.arange(-12, 13)
    kernel = 2 * half * np.sinc((centers[:, None] - centers) * half / math.pi)
    def integrand(u):
        amplitudes = codeword_raw(centers + u, delta, delta)
        return amplitudes @ kernel @ amplitudes
    return quad(integrand, -half, half, epsabs=1e-13)[0] / (math.sqrt(math.pi) * norm_codeword(delta, delta)**2)


def run(output, plot=False):
    output.parent.mkdir(parents=True, exist_ok=True)
    d_05 = intrinsic_error_prob(0.5, 0.5)
    d_025 = intrinsic_error_prob(0.25, 0.25)

    # Exact roots for P_no_error = 0.9 and 0.99
    root_09 = brentq(lambda d: p_no_error(d, d, n_leg=50) - 0.9, 0.18, 0.25, xtol=1e-10)
    root_099 = brentq(lambda d: p_no_error(d, d, n_leg=50) - 0.99, 0.13, 0.18, xtol=1e-10)
    n_09, _, _ = mean_photon_number(root_09, root_09)
    n_099, _, _ = mean_photon_number(root_099, root_099)
    pn_0149 = p_no_error(0.149, 0.149, n_leg=80)
    n_0149, _, _ = mean_photon_number(0.149, 0.149)

    rows = []
    for d in (0.14, 0.149, root_099, 0.18, root_09, 0.214, 0.25, 0.30, 0.50):
        pn = p_no_error(d, d, n_leg=60)
        p01 = intrinsic_error_prob(d, d)
        n_ex, q2, p2 = mean_photon_number(d, d)
        rows.append(dict(Delta=d, P_no_error=pn, P_error=1.0 - pn, P_0_to_1=p01,
                         mean_n_exact=n_ex, mean_n_crude=1.0 / (2.0 * d * d), q2=q2, p2=p2))

    rows.sort(key=lambda row: row["Delta"])
    circuit_ok = check_circuit_rule()
    milestones = dict(
        p_01_at_0_5_about_0_01=bool(abs(d_05 - 0.01) < 0.004),
        p_01_at_0_25_about_1e_6=bool(abs(d_025 - 1e-6) < 6e-7),
        root_09_matches_0_214=bool(abs(root_09 - 0.214) <= 0.0005),
        photons_at_09_match_10_4=bool(abs(n_09 - 10.4) <= 0.05),
        root_099_matches_0_149=bool(abs(root_099 - 0.149) <= 0.0005),
        photons_at_099_match_22_1=bool(abs(n_099 - 22.1) <= 0.05),
        probability_integrals_match=all(abs(integrated_window(d) - target) < 1e-9
                                        for d, target in [(root_09, .9), (root_099, .99)]),
        correction_rule_exact=circuit_ok,
    )
    passed = all(milestones.values())
    metrics = dict(
        paper_reproduced=bool(passed),
        P_0_to_1_Delta_0_5=d_05,
        P_0_to_1_Delta_0_25=d_025,
        root_P_no_error_0_9=dict(Delta_k=root_09, mean_n_exact=n_09, paper_Delta=0.214, paper_mean_n=10.4),
        root_P_no_error_0_99=dict(Delta_k=root_099, mean_n_exact=n_099, paper_Delta=0.149, paper_mean_n=22.1),
        at_paper_Delta_0_149=dict(P_no_error_exact=pn_0149, mean_n_exact=n_0149,
                                  photons_match_if_rounded_first=bool(abs(n_0149 - 22.1) <= 0.05)),
        milestones=milestones,
        rows=rows,
    )
    output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2))
    with output.with_name("comparison.csv").open("w", newline="") as f:
        cols = ["Delta", "P_no_error", "P_error", "P_0_to_1", "mean_n_exact", "mean_n_crude", "q2", "p2"]
        wr = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
        wr.writeheader()
        for r in rows:
            wr.writerow({k: r[k] for k in cols})
    if plot:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.0))
        ds = [r["Delta"] for r in rows]
        ax1.plot(ds, [r["P_no_error"] for r in rows], "ro-", lw=1.3, label="Exact P_no_error")
        ax1.axvline(0.214, color="gray", ls="--", lw=0.8)
        ax1.axhline(0.9, color="gray", ls=":", lw=0.8)
        ax1.set(xlabel="Delta = k", ylabel="P_no_error", title="Glancy & Knill Fig. 6")
        ax1.legend(fontsize=8)
        ax2.loglog([r["P_error"] for r in rows], [r["mean_n_exact"] for r in rows], "bo-", lw=1.3, label="Exact <n>")
        ax2.loglog([r["P_error"] for r in rows], [r["mean_n_crude"] for r in rows], "k--", lw=1.0, label="Eq. (25) 1/(2 Delta^2)")
        ax2.set(xlabel="P_error = 1 - P_no_error", ylabel="Mean photon number", title="Glancy & Knill Fig. 7")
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
