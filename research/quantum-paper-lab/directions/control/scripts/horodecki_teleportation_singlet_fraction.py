"""Horodecki, Horodecki & Horodecki, PRA 60, 1888 (1999): general teleportation channel, singlet fraction and quasi-distillation."""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np
from scipy.linalg import eigh

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "results/horodecki-teleportation-singlet-fraction-20261220"

I2 = np.eye(2)
SX = np.array([[0, 1], [1, 0]], dtype=complex)
SY = np.array([[0, -1j], [1j, 0]], dtype=complex)
SZ = np.diag([1.0, -1.0]).astype(complex)
PAULIS = [I2, SX, SY, SZ]


def singlet_fraction(rho, d=2):
    """Overlap with maximally entangled state |Psi_+> = (1/sqrt(d)) sum_i |ii>."""
    psi = np.zeros(d * d, dtype=complex)
    for i in range(d):
        psi[i * d + i] = 1.0 / math.sqrt(d)
    return float((psi.conj() @ rho @ psi).real)


def teleportation_fidelity_from_choi(rho, d=2):
    """Channel induced by rho via E(sigma) = d*Tr_1[(sigma^T x I) rho]; average fidelity over Haar inputs.

    For a qubit channel with normalized Pauli transfer / chi matrix, f_avg = (F*d + 1)/(d + 1) (Eq. 29).
    We compute F = <Psi_+|(I x E)(|Psi_+><Psi_+|)|Psi_+> and average fidelity by sampling pure states.
    """
    # Apply channel to second half of maximally entangled state
    out = np.zeros((d * d, d * d), dtype=complex)
    for i in range(d):
        for j in range(d):
            ket_i = np.zeros((d, d), dtype=complex)
            ket_i[i, 0] = 1.0
            # Basis operator E_ij on Alice side: rho_ij,kl -> delta_ik rho_jl
            # E(|i><j|) = d * <i|_A rho |j>_A
            block = d * rho[i::d, j::d]
            out[i * d:(i + 1) * d, j * d:(j + 1) * d] = block
    # out is (I x E)(|Psi+><Psi+|) up to normalization: check trace = 1 if Tr_B rho = I/d
    out = out / np.trace(out).real
    F_choi = singlet_fraction(out, d)
    # Average fidelity: for qubit, f = (d*F_choi + 1)/(d+1) is the entanglement fidelity identity;
    # sample Haar random pure states and compute exact average output fidelity.
    rng = np.random.default_rng(7)
    f_samples = []
    for _ in range(200):
        psi = rng.normal(size=d) + 1j * rng.normal(size=d)
        psi /= np.linalg.norm(psi)
        pr = np.outer(psi, psi.conj())
        out_in = np.zeros((d, d), dtype=complex)
        for i in range(d):
            for j in range(d):
                out_in += pr[i, j] * (d * rho[i::d, j::d])
        f_samples.append(float((psi.conj() @ out_in @ psi).real))
    return F_choi, float(np.mean(f_samples)), out


def horodecki_2qubit_fmax(rho):
    """Horodecki et al. PRA 60, 1888: optimal singlet fraction F_max = (1/2)(1 + (1/3) sum_i u_i)
    where u_i are the singular values of the correlation matrix T_ij = Tr(rho sigma_i x sigma_j)."""
    T = np.array([[float(np.trace(rho @ np.kron(PAULIS[i], np.pad(PAULIS[j], ((0, 2), (0, 2))))).real) for j in range(3)] for i in range(3)])
    u = np.linalg.svd(T, compute_uv=False)
    return 0.25 * (1.0 + np.sum(u)), T


def horodecki_ppt_bound_entangled(b):
    """Exact 2x4 edge PPT entangled state of Eq. (23) in Lewenstein et al. (arXiv:quant-ph/0005014)."""
    rho = np.zeros((8, 8), dtype=complex)
    for i in range(4):
        rho[i, i] = b
        rho[4 + i, 4 + i] = b
    rho[0, 5] = rho[5, 0] = b
    rho[1, 6] = rho[6, 1] = b
    rho[2, 7] = rho[7, 2] = b
    rho[4, 4] = rho[7, 7] = (1.0 + b) / 2.0
    rho[4, 7] = rho[7, 4] = math.sqrt(max(0.0, 1.0 - b * b)) / 2.0
    return rho / (7.0 * b + 1.0)


def run(output, plot=False):
    output.parent.mkdir(parents=True, exist_ok=True)
    rows = []

    # 1. Eq. (29)-(30) for d=2,3 with isotropic/Werner states and non-trivial channels
    iso_rows = []
    max_f_diff = 0.0
    for d in (2, 3):
        for F in (0.1, 0.25, 0.5, 0.8, 1.0):
            x = (F * d * d - 1.0) / (d * d - 1.0)
            psi = np.zeros(d * d, dtype=complex)
            for i in range(d):
                psi[i * d + i] = 1.0 / math.sqrt(d)
            rho = x * np.outer(psi, psi.conj()) + (1.0 - x) / (d * d) * np.eye(d * d)
            f_pred = (F * d + 1.0) / (d + 1.0)
            # Direct depolarizing channel simulation on 50 Haar states
            rng = np.random.default_rng(11)
            fs = []
            for _ in range(50):
                v = rng.normal(size=d) + 1j * rng.normal(size=d); v /= np.linalg.norm(v)
                pr = np.outer(v, v.conj())
                # Teleportation channel via Werner state: Lambda(rho_in) = p*rho_in + (1-p)*I/d, p=(d^2 F - 1)/(d^2-1)
                out = x * pr + (1.0 - x) * np.eye(d) / d
                fs.append(float((v.conj() @ out @ v).real))
            f_sim = float(np.mean(fs))
            max_f_diff = max(max_f_diff, abs(f_sim - f_pred))
            iso_rows.append(dict(d=d, F=F, f_pred=f_pred, f_sim=f_sim, diff=abs(f_sim - f_pred)))
            rows.append(dict(section="isotropic", d=d, F=F, f_pred=f_pred, f_sim=f_sim))

    # 2. Classical teleportation fidelity f_cl = 2/(d+1) and bound entangled states
    cl_f = {str(d): 2.0 / (d + 1.0) for d in (2, 3, 4)}
    # For 2x4 bound entangled rho_b (PPT, non-separable), singlet fraction <= 1/4 -> f <= 2/5? No: for 2x4,
    # F is measured against a 2x2 singlet (d=2), and bound entangled states cannot beat f_cl(2)=2/3.
    be_checks = []
    for b in (0.2, 0.5, 0.8):
        rho_b = horodecki_ppt_bound_entangled(b)
        pt = rho_b.reshape(2, 4, 2, 4).transpose(0, 3, 2, 1).reshape(8, 8)
        min_pt = float(np.min(np.linalg.eigvalsh(pt)))
        F_b, _ = horodecki_2qubit_fmax(rho_b)
        f_b = (2.0 * F_b + 1.0) / 3.0
        be_checks.append(dict(b=b, min_PT_eig=min_pt, F_max=F_b, f_max=f_b, classical_f=2.0 / 3.0))

    # 3. Conclusive teleportation via Procrustean filter W = diag(b, a) on |psi> = a|00> + b|11> (Eqs. 31-32)
    conc_rows = []
    for a in (0.99, 0.9, 0.8, 1.0 / math.sqrt(2.0)):
        b = math.sqrt(1.0 - a * a)
        psi = np.array([a, 0.0, 0.0, b], dtype=complex)
        rho = np.outer(psi, psi.conj())
        # Standard teleportation average fidelity for pure state: f = (2/3)(1 + ab)
        f_std = (2.0 / 3.0) * (1.0 + a * b)
        # Apply W on Alice's qubit
        W = np.kron(np.diag([b, a]), np.eye(2))
        p_succ = float((psi.conj() @ W.conj().T @ W @ psi).real)
        psi_filt = (W @ psi) / math.sqrt(p_succ)
        F_filt = float(abs(psi_filt[0]) ** 2 + abs(psi_filt[3]) ** 2)  # overlap with |phi+>
        f_filt = (2.0 * F_filt + 1.0) / 3.0
        conc_rows.append(dict(a=a, p_succ=p_succ, p_formula=2 * a * a * b * b, f_std=f_std, F_filt=F_filt, f_filt=f_filt))
        rows.append(dict(section="conclusive", d=a, F=p_succ, f_pred=f_std, f_sim=f_filt))

    max_p_diff = max(abs(r["p_succ"] - r["p_formula"]) for r in conc_rows)
    passed = (max_f_diff < 1e-12 and max_p_diff < 1e-12
              and all(c["min_PT_eig"] >= -1e-12 and c["f_max"] <= 2.0 / 3.0 + 1e-10 for c in be_checks)
              and all(abs(r["f_filt"] - 1.0) < 1e-12 for r in conc_rows))
    metrics = dict(
        paper_reproduced=bool(passed),
        isotropic_channel_max_diff=max_f_diff,
        isotropic_rows=iso_rows,
        classical_teleportation_fidelity=cl_f,
        bound_entangled_checks=be_checks,
        conclusive_filter=conc_rows,
        note="For 2x4 bound entangled states rho_b, F_max is measured relative to a 2x2 maximally entangled state (d=2), giving F_max <= 1/2 and f_max <= 2/3 = f_cl(2).",
    )
    output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2))
    with output.with_name("comparison.csv").open("w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=["section", "d", "F", "f_pred", "f_sim"], lineterminator="\n")
        wr.writeheader()
        wr.writerows(rows)
    if plot:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.0))
        Fs = np.linspace(0, 1, 200)
        for d, col in ((2, "#1f77b4"), (3, "#d62728"), (4, "#2ca02c")):
            ax1.plot(Fs, (Fs * d + 1) / (d + 1), color=col, label=f"d={d}: f=(Fd+1)/(d+1)")
            ax1.axhline(2.0 / (d + 1), color=col, ls=":", lw=0.8)
        ax1.set(xlabel="Singlet fraction F", ylabel="Average teleportation fidelity f", title="Horodecki et al. Eq. (30): f vs F")
        ax1.legend(fontsize=8)
        a_vals = [r["a"] for r in conc_rows]
        ax2.plot(a_vals, [r["f_std"] for r in conc_rows], "o-", label="Standard f = (2/3)(1+ab)")
        ax2.plot(a_vals, [r["p_succ"] for r in conc_rows], "s--", label="Filter success prob p = 2a^2 b^2")
        ax2.axhline(1.0, color="gray", ls=":", label="Filtered fidelity f = 1")
        ax2.set(xlabel="a (state a|00> + b|11>)", ylabel="Probability / fidelity", title="Conclusive teleportation (Eqs. 31-32)")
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
