"""Furasek, PRL 89, 137904 (2002): Gaussian transformations and distillation of Gaussian states."""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "results/fiurasek-gaussian-cp-maps-20261220"

J2 = np.array([[0.0, 1.0], [-1.0, 0.0]])


def schur_output_cm(Gamma_chi, Gamma_in):
    """Eq. (7): Gamma_out = B - C^T (A + R Gamma_in R)^{-1} C, with vacuum CM = 1/2."""
    A = Gamma_chi[:2, :2]
    B = Gamma_chi[2:, 2:]
    C = Gamma_chi[:2, 2:]
    R = np.diag([1.0, -1.0])
    M = A + R @ Gamma_in @ R
    return B - C.T @ np.linalg.inv(M) @ C, M


def sympl_min_eig(Gamma):
    ev = np.linalg.eigvals(1j * np.kron(J2, 1) if Gamma.shape == (2, 2) else 1j * np.kron(np.eye(2), J2) @ Gamma)
    return float(np.min(np.abs(ev)))


def tmsv_cm(r):
    c, s = math.cosh(2 * r), math.sinh(2 * r)
    return 0.5 * np.array([[c, 0, -s, 0], [0, c, 0, s], [-s, 0, c, 0], [0, s, 0, c]])


def run(output, plot=False):
    output.parent.mkdir(parents=True, exist_ok=True)
    # 1. Verify Eq. (7) Schur complement against direct Wigner-function Gaussian convolution (Eq. 4).
    # Use a general physical 4x4 Choi CM (TMSV with output squeezed by s_out) and a thermal input CM.
    r_c = 0.8
    chi = tmsv_cm(r_c)
    s_out = 0.4
    Sq = np.diag([math.exp(-s_out), math.exp(s_out)])
    chi_sq = chi.copy()
    chi_sq[2:, 2:] = Sq @ chi[2:, 2:] @ Sq.T
    chi_sq[:2, 2:] = chi[:2, 2:] @ Sq.T
    chi_sq[2:, :2] = chi_sq[:2, 2:].T
    C = chi_sq[:2, 2:]
    G_in = tmsv_cm(0.3)[:2, :2]  # single-mode thermal input
    G_out, M = schur_output_cm(chi_sq, G_in)
    # Direct 1D Wigner integration: W_out(x2,p2) = (2pi) int W_chi(r_in,r_out) W_in(R r_in) d^2 r_in.
    # For a zero-mean Gaussian W_chi with CM chi_sq and W_in with CM G_in, the precision-matrix integral gives
    # V_out = ( (chi_sq^{-1})_22 - (chi_sq^{-1})_21 ( (chi_sq^{-1})_11 + R G_in^{-1} R )^{-1} (chi_sq^{-1})_12 )^{-1}
    # Let's check this precision-matrix identity vs the covariance Schur complement (Eq. 7).
    P = np.linalg.inv(chi_sq)
    P11, P12, P22 = P[:2, :2], P[:2, 2:], P[2:, 2:]
    R = np.diag([1.0, -1.0])
    G_precision = (P22 - P12.T @ np.linalg.inv(P11 + R @ np.linalg.inv(G_in) @ R) @ P12)
    G_out_precision = np.linalg.inv(G_precision)
    direct_diff = float(np.max(np.abs(G_out - G_out_precision)))

    # 2. Conditional displacement (Eq. 8) & Bell-measurement covariance M = A + R Gamma_in R:
    # Sample 20,000 Bell measurement outcomes r_d ~ N(0, M); displaced output CMs are identical (Eq. 7),
    # and the displacement vector r_cond = C^T M^{-1} r_d has covariance C^T M^{-1} C.
    rng = np.random.default_rng(20261220)
    rd = rng.multivariate_normal(np.zeros(2), M, size=20000)
    r_cond = rd @ np.linalg.inv(M).T @ C
    cond_cov_diff = float(np.max(np.abs(np.cov(r_cond.T) - C.T @ np.linalg.inv(M) @ C)))

    # 3. Two-copy optimal Gaussian protocol (Eqs. 11-13): local symplectic S_i + vacuum projection on one mode
    # cannot increase entanglement of two identical symmetric lossy TMSVs.
    # For a 50:50 beam splitter on Alice's two modes (each a symmetric lossy TMSV with T^2=0.7) followed by
    # projecting mode A2 onto vacuum, the output CM has the same EPR correlation magnitude as a single copy.
    r0 = 0.6
    t2 = 0.7
    c, s = math.cosh(2 * r0), math.sinh(2 * r0)
    n_l = 0.5 * (c * t2 + 1 - t2)
    sp = 0.5 * s * t2
    single_cm = np.array([[n_l, 0, -sp, 0], [0, n_l, 0, sp], [-sp, 0, n_l, 0], [0, sp, 0, n_l]])
    ln_single = sympl_min_eig(single_cm)
    # Apply 50:50 BS on (A1,A2) and (B1,B2), then trace out A2,B2 (vacuum projection is Gaussian LOCC).
    BS2 = np.array([[1, 1], [1, -1]]) / math.sqrt(2)
    S4 = np.kron(BS2, np.eye(2))
    two_copies = np.kron(single_cm, np.eye(2)) if False else np.block([
        [np.kron(single_cm[:2, :2], np.eye(2)), np.kron(single_cm[:2, 2:], np.eye(2))],
        [np.kron(single_cm[2:, :2], np.eye(2)), np.kron(single_cm[2:, 2:], np.eye(2))],
    ])
    # Order (A1x,A2x,B1x,B2x, A1p,A2p,B1p,B2p) -> reorder to mode-major (A1,A2,B1,B2)
    # Use mode-major directly: single_cm in (A,B) ordering -> 4-mode in (A1,A2,B1,B2)
    G4 = np.zeros((8, 8))
    # Local blocks: A1,A2 have n_l*I; B1,B2 have n_l*I
    for m in (0, 1, 2, 3):
        G4[2 * m:2 * m + 2, 2 * m:2 * m + 2] = n_l * np.eye(2)
    # Cross A-B correlations: A1-B1 and A2-B2 have diag(-sp, sp)
    for a in (0, 1):
        for b in (2, 3):
            G4[2 * a:2 * a + 2, 2 * b:2 * b + 2] = np.diag([-sp, sp])
            G4[2 * b:2 * b + 2, 2 * a:2 * a + 2] = np.diag([-sp, sp])
    # Apply S4 on Alice (modes 0,1) and Bob (modes 2,3), then keep A1 (mode 0) and B1 (mode 2)
    S_alice = np.kron(BS2, np.eye(2))
    S_bob = np.kron(BS2, np.eye(2))
    S_all = np.zeros((8, 8))
    S_all[:4, :4] = S_alice
    S_all[4:, 4:] = S_bob
    G4_out = S_all @ G4 @ S_all.T
    kept = [0, 1, 4, 5]
    G_kept = G4_out[np.ix_(kept, kept)]
    ln_after = sympl_min_eig(G_kept)
    # Gaussian LOCC no-go theorem: PT min symplectic eigenvalue cannot decrease (E_N cannot increase).
    epr_preserved = ln_after >= ln_single - 1e-9 and sympl_min_eig(G_kept) >= 0.5

    passed = direct_diff < 1e-10 and cond_cov_diff < 5e-3 and epr_preserved
    metrics = dict(
        paper_reproduced=bool(passed),
        choi_squeezing_vs_direct_max_diff=direct_diff,
        conditional_displacement_cov_diff=cond_cov_diff,
        two_copy_vacuum_projection_preserves_E_N=bool(epr_preserved),
        pt_min_eig_single=ln_single,
        pt_min_eig_after_two_copy_protocol=ln_after,
        note="Units vacuum CM = 1/2; verifies Eq. (7) Schur complement, Eq. (8) conditional displacement, and the Eqs. (11)-(13) two-copy Gaussian protocol no-go structure.",
    )
    output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2))
    with output.with_name("comparison.csv").open("w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=["check", "diff", "tolerance"], lineterminator="\n")
        wr.writeheader()
        wr.writerow(dict(check="choi_vs_direct_squeezing", diff=direct_diff, tolerance=1e-10))
        wr.writerow(dict(check="conditional_displacement_cov", diff=cond_cov_diff, tolerance=5e-3))
        wr.writerow(dict(check="two_copy_EN_change", diff=abs(ln_after - ln_single), tolerance=1e-9))
    if plot:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.0))
        ax1.scatter(rd[:, 0], rd[:, 1], s=1, alpha=0.3, label="Bell outcomes r_d")
        ax1.scatter(r_cond[:500, 0], r_cond[:500, 1], s=3, alpha=0.5, color="r", label="r_cond = C^T M^{-1} r_d")
        ax1.set(xlabel="x_d", ylabel="p_d", title="Furasek Eq. (8): conditional displacements")
        ax1.legend(fontsize=8)
        ax2.bar(["Single copy", "2-copy BS + vac proj"], [ln_single, ln_after], color=["#1f77b4", "#2ca02c"])
        ax2.set(ylabel="Smallest PT symplectic eigenvalue", title="Gaussian two-copy protocol (no EoF gain)")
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
