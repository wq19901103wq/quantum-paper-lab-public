"""Fiurášek, PRL 89, 137904 (2002): Gaussian transformations and distillation of Gaussian states."""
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
    return B - C.T @ np.linalg.solve(M, C), M


def sympl_min_eig(Gamma):
    omega = np.kron(np.eye(len(Gamma) // 2), J2)
    return float(np.min(np.abs(np.linalg.eigvals(1j * omega @ Gamma))))


def pt_min_eig(cm):
    signs = np.array([1, 1, 1, -1])
    return sympl_min_eig(cm * np.outer(signs, signs))


def independent_copies(cm):
    """Two independent inputs in mode order A1,A2,B1,B2."""
    pair_order = np.kron(np.eye(2), cm)
    indices = [0, 1, 4, 5, 2, 3, 6, 7]
    return pair_order[np.ix_(indices, indices)]


def vacuum_project(cm):
    """Project A2 and B2 onto vacuum and retain A1 and B1."""
    kept, measured = [0, 1, 4, 5], [2, 3, 6, 7]
    cross = cm[np.ix_(kept, measured)]
    measured_cm = cm[np.ix_(measured, measured)] + 0.5 * np.eye(4)
    return cm[np.ix_(kept, kept)] - cross @ np.linalg.solve(measured_cm, cross.T)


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
    # The displacement covariance is the marginal covariance minus the integrated conditional covariance.
    rng = np.random.default_rng(20261220)
    rd = rng.multivariate_normal(np.zeros(2), M, size=20000)
    r_cond = rd @ np.linalg.solve(M, C)
    displacement_reference = chi_sq[2:, 2:] - G_out_precision
    cond_cov_diff = float(np.max(np.abs(np.cov(r_cond.T) - displacement_reference)))

    # Fig. 2: a particular pair of local symplectic maps followed by vacuum projections.
    single_cm = 0.7 * tmsv_cm(0.6) + 0.3 * 0.5 * np.eye(4)
    G4 = independent_copies(single_cm)
    bs = np.array([[1, 1], [1, -1]]) / math.sqrt(2)
    local_bs = np.kron(np.eye(2), np.kron(bs, np.eye(2)))
    G_kept = vacuum_project(local_bs @ G4 @ local_bs.T)
    ln_single = pt_min_eig(single_cm)
    ln_after = pt_min_eig(G_kept)
    input_sympl = sympl_min_eig(G4)
    output_sympl = sympl_min_eig(G_kept)
    epr_preserved = (input_sympl >= 0.5 - 1e-9 and output_sympl >= 0.5 - 1e-9
                     and ln_single < 0.5 and abs(ln_after - ln_single) <= 1e-9)

    metrics = dict(
        paper_reproduced=False,
        two_copy_input_min_eig=float(np.linalg.eigvalsh(G4)[0]),
        two_copy_input_sympl_min_eig=input_sympl,
        two_copy_output_sympl_min_eig=output_sympl,
        two_copy_output_vs_single_max_diff=float(np.max(np.abs(G_kept - single_cm))),
        choi_squeezing_vs_direct_max_diff=direct_diff,
        conditional_displacement_cov_diff=cond_cov_diff,
        choi_squeezing_vs_direct_passed=direct_diff < 1e-10,
        conditional_displacement_cov_passed=cond_cov_diff < 5e-3,
        two_copy_vacuum_projection_preserves_E_N=bool(epr_preserved),
        pt_min_eig_single=ln_single,
        pt_min_eig_after_two_copy_protocol=ln_after,
        note="Vacuum CM = 1/2. Eq. (7) checked by precision-matrix integration; Eq. (8) by 20,000 samples. Fig. 2 checks identical lossy TMSVs with local 50:50 beam splitters and vacuum projections. The general single- and two-copy no-distillation claims remain outside this calculation.",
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
        ax1.set(xlabel="x_d", ylabel="p_d", title="Fiurášek Eq. (8): conditional displacements")
        ax1.legend(fontsize=8)
        ax2.bar(["Single copy", "2-copy BS + vac proj"], [ln_single, ln_after], color=["#1f77b4", "#2ca02c"])
        ax2.set(ylabel="Smallest PT symplectic eigenvalue", title="Gaussian two-copy protocol (log-negativity preserved)")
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
