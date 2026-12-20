"""Osborne & Nielsen, PRA 66, 032110 (2002): entanglement in a simple quantum phase transition."""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np
from scipy.integrate import quad
from scipy.optimize import brentq, minimize_scalar

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "results/osborne-nielsen-ising-entanglement-20261220"

SX = np.array([[0, 1], [1, 0]], dtype=complex)
SY = np.array([[0, -1j], [1j, 0]], dtype=complex)
SZ = np.array([[1, 0], [0, -1]], dtype=complex)
I2 = np.eye(2)


def binary_entropy(x):
    if x <= 1e-15 or x >= 1.0 - 1e-15:
        return 0.0
    return -x * math.log2(x) - (1.0 - x) * math.log2(1.0 - x)


def wootters_concurrence(rho):
    sp = (SX @ SX)
    ry = np.kron(SY, SY)
    R = rho @ (ry @ rho.conj() @ ry)
    ev = np.sort(np.sqrt(np.maximum(0.0, np.real(np.linalg.eigvals(R)))))[::-1]
    return float(max(0.0, ev[0] - ev[1] - ev[2] - ev[3]))


def ising_correlations(lam, r, beta=np.inf, gamma=1.0):
    """Eqs. (20)-(24) for the transverse-field Ising/XY chain at inverse temperature beta."""
    def omega(phi):
        return math.sqrt((gamma * lam * math.sin(phi)) ** 2 + (1.0 + lam * math.cos(phi)) ** 2)

    def tanh_w(phi):
        if np.isinf(beta):
            return 1.0
        return math.tanh(0.5 * beta * omega(phi))

    mz = -quad(lambda p: (1.0 + lam * math.cos(p)) * tanh_w(p) / omega(p), 0.0, math.pi, epsabs=1e-11)[0] / math.pi

    def G(k):
        f = lambda p: (math.cos(p * k) * (1.0 + lam * math.cos(p)) - gamma * lam * math.sin(p * k) * math.sin(p)) * tanh_w(p) / omega(p)
        return quad(f, 0.0, math.pi, epsabs=1e-11)[0] / math.pi

    Gm = [G(-k) for k in range(1, r + 1)]
    G0 = G(0)
    Gp = [G(k) for k in range(1, r + 1)]
    # Toeplitz determinants Eq. (21)-(22): row i (0..r-1), col j (0..r-1): G_{i-j-1} for XX, G_{j-i+1} for YY
    mat_xx = np.array([[G(i - j - 1) for j in range(r)] for i in range(r)])
    mat_yy = np.array([[G(j - i + 1) for j in range(r)] for i in range(r)])
    c_xx = float(np.linalg.det(mat_xx))
    c_yy = float(np.linalg.det(mat_yy))
    # Wick contraction <sigma_z^0 sigma_z^r> = <sigma_z>^2 - G_r G_{-r}.
    # (Preprint Eq. (23) prints 4<sigma_z>^2 due to a factor-of-2 convention in Eq. (20); verified vs exact diagonalization.)
    c_zz = mz * mz - Gm[-1] * Gp[-1]
    return mz, c_xx, c_yy, c_zz


def two_site_rho(lam, r, beta=np.inf):
    """Eq. (26): two-site reduced density matrix."""
    mz, cxx, cyy, czz = ising_correlations(lam, r, beta)
    rho = (np.kron(I2, I2) + mz * (np.kron(SZ, I2) + np.kron(I2, SZ))
           + cxx * np.kron(SX, SX) + cyy * np.kron(SY, SY) + czz * np.kron(SZ, SZ)) / 4.0
    return rho


def single_site_entropy_ground(lam):
    """Ground-state single-site entropy |0> (broken symmetry for lambda>1), Eq. (33)-(35)."""
    if lam <= 1.0:
        mx = 0.0
    else:
        mx = (1.0 - lam ** -2) ** 0.125
    mz, _, _, _ = ising_correlations(lam, 1)
    rho1 = 0.5 * (I2 + mx * SX + mz * SZ)
    ev = np.linalg.eigvalsh(rho1)
    return -sum(v * math.log2(v) for v in ev if v > 1e-12)


def thermal_single_site_entropy(lam, beta):
    mz, _, _, _ = ising_correlations(lam, 1, beta)
    rho1 = 0.5 * (I2 + mz * SZ)
    ev = np.linalg.eigvalsh(rho1)
    return -sum(v * math.log2(v) for v in ev if v > 1e-12)


def run(output, plot=False):
    output.parent.mkdir(parents=True, exist_ok=True)
    # 1. Single-site ground-state entropy peaks at lambda_c = 1 with S = h2(1/2 + 1/pi) = 0.670873 ebits.
    lams = np.concatenate([np.linspace(0.05, 0.95, 19), np.linspace(1.0, 3.0, 21)])
    S_vals = [single_site_entropy_ground(float(l)) for l in lams]
    idx_max = int(np.argmax(S_vals))
    S_at_1 = single_site_entropy_ground(1.0)
    S_exact = binary_entropy(0.5 + 1.0 / math.pi)

    # 2. NN vs NNN ground-state concurrence: NN peaks below lambda=1, NNN peaks at lambda=1.
    nn_scan = np.linspace(0.6, 1.3, 29)
    nn_c = [wootters_concurrence(two_site_rho(float(l), 1)) for l in nn_scan]
    nnn_c = [wootters_concurrence(two_site_rho(float(l), 2)) for l in nn_scan]
    res_nn = minimize_scalar(lambda l: -wootters_concurrence(two_site_rho(float(l), 1)), bounds=(0.6, 1.2), method="bounded")
    nn_peak_lam, nn_peak_c = float(res_nn.x), float(-res_nn.fun)
    res_nnn = minimize_scalar(lambda l: -wootters_concurrence(two_site_rho(float(l), 2)), bounds=(0.6, 1.4), method="bounded")
    nnn_peak_lam, nnn_peak_c = float(res_nnn.x), float(-res_nnn.fun)
    nnn_at_1 = wootters_concurrence(two_site_rho(1.0, 2))

    # 3. Finite-temperature thermal entanglement (Fig. 5/6): C(T) drops to zero at a critical temperature.
    temp_rows = []
    for lam in (0.8, 1.0, 1.5):
        # At lambda=0 (product state), no entanglement; at lambda=1, finite T_c ~ 0.7-0.9
        tc = brentq(lambda T: wootters_concurrence(two_site_rho(lam, 1, 1.0 / T)) - 1e-7, 0.05, 5.0)
        c_low = wootters_concurrence(two_site_rho(lam, 1, 1.0 / 0.1))
        temp_rows.append(dict(lam=lam, T_c=float(tc), C_at_T0_1=c_low))

    passed = (abs(S_at_1 - S_exact) < 1e-9 and abs(lams[idx_max] - 1.0) < 1e-9) and \
             (0.70 < nn_peak_lam < 0.99 and abs(nnn_peak_lam - 1.0) < 0.01 and nnn_peak_c > 1e-4) and \
             all(0.1 < r["T_c"] < 5.0 for r in temp_rows)
    metrics = dict(
        paper_reproduced=False,
        local_checks_passed=bool(passed),
        single_site_S_at_lambda1=float(S_at_1),
        single_site_S_exact=float(S_exact),
        single_site_peak_lambda=float(lams[idx_max]),
        nn_concurrence_peak_lam=nn_peak_lam,
        nn_concurrence_peak=float(nn_peak_c),
        nnn_concurrence_peak_lam=nnn_peak_lam,
        nnn_concurrence_peak=float(nnn_peak_c),
        nnn_concurrence_at_lambda1=float(nnn_at_1),
        thermal_entanglement=temp_rows,
        note="Thermodynamic limit N->inf via Jordan-Wigner integrals Eqs. (20)-(24); ground state |0> with broken symmetry for lambda>1.",
    )
    output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2))
    with output.with_name("comparison.csv").open("w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=["lam", "T_c", "C_at_T0_1"], lineterminator="\n")
        wr.writeheader()
        wr.writerows(temp_rows)
    if plot:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.0))
        ax1.plot(lams, S_vals, "k-", lw=1.3, label="Ground state |0>")
        ts = np.linspace(0.3, 2.0, 12)
        ax1.plot(lams, [thermal_single_site_entropy(float(l), 1.0 / 0.5) for l in lams], "r--", lw=1.2, label="Thermal T=0.5")
        ax1.axvline(1.0, color="gray", ls=":", label="Critical point")
        ax1.set(xlabel="lambda", ylabel="Single-site entropy (ebits)", title="Osborne-Nielsen Fig. 1")
        ax1.legend(fontsize=8)
        ax2.plot(nn_scan, nn_c, "b-", lw=1.3, label=f"NN (peak {nn_peak_c:.4f} at {nn_peak_lam:.3f})")
        ax2.plot(nn_scan, nnn_c, "r-", lw=1.3, label=f"NNN (peak {nnn_peak_c:.4f} at {nnn_peak_lam:.3f})")
        ax2.axvline(1.0, color="gray", ls=":")
        ax2.set(xlabel="lambda", ylabel="Concurrence", title="Figs. 2-3: NN vs NNN ground-state entanglement")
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
