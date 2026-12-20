"""Horodecki, Horodecki & Horodecki, PRA 60, 1888 (1999): general teleportation channel, singlet fraction and quasi-distillation."""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np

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
    """Apply the channel represented by a normalized Choi state to Haar inputs."""
    blocks = rho.reshape(d, d, d, d)
    rng = np.random.default_rng(7)
    fs = []
    for _ in range(200):
        v = rng.normal(size=d) + 1j * rng.normal(size=d)
        v /= np.linalg.norm(v)
        out = d * np.einsum("ij,iajb->ab", np.outer(v, v.conj()), blocks)
        fs.append(float(np.vdot(v, out @ v).real))
    return singlet_fraction(rho, d), float(np.mean(fs)), rho.copy()


def horodecki_2qubit_fmax(rho):
    """Maximum Bell overlap under local unitaries."""
    if rho.shape != (4, 4):
        raise ValueError("Expected a two-qubit density matrix")
    T = np.array([[np.trace(rho @ np.kron(a, b)).real
                   for b in PAULIS[1:]] for a in PAULIS[1:]])
    u = np.linalg.svd(T, compute_uv=False)
    if np.linalg.det(T) > 0:
        u[-1] *= -1
    return float((np.trace(rho).real + u.sum()) / 4), T


def filter_branch(rho, operator):
    branch = operator @ rho @ operator.conj().T
    p_succ = float(np.trace(branch).real)
    return p_succ, singlet_fraction(branch / p_succ)


def quasidistillation():
    """Sec. VI: filter p|Phi+><Phi+| + (1-p)|01><01| on both sides."""
    p = 0.6
    bell = np.array([1, 0, 0, 1]) / math.sqrt(2)
    rho = p * np.outer(bell, bell) + (1 - p) * np.diag([0, 1, 0, 0])
    rows = []
    for n in (2, 4, 8, 16):
        operator = np.kron(np.diag([1/n, 1]), np.diag([1, 1/n]))
        probability, fraction = filter_branch(rho, operator)
        rows.append(dict(n=n, p=p, p_succ=probability, F_filt=fraction,
                         p_formula=p/n**2 + (1-p)/n**4,
                         F_formula=p/(p + (1-p)/n**2)))
    return rows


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

    # 1. Eqs. (29)–(30) for isotropic Choi states in d=2,3
    iso_rows = []
    max_f_diff = 0.0
    for d in (2, 3):
        for F in (0.1, 0.25, 0.5, 0.8, 1.0):
            x = (F * d * d - 1.0) / (d * d - 1.0)
            psi = np.zeros(d * d, dtype=complex)
            for i in range(d):
                psi[i * d + i] = 1.0 / math.sqrt(d)
            rho = x * np.outer(psi, psi.conj()) + (1.0 - x) / (d * d) * np.eye(d * d)
            F_choi, f_sim, _ = teleportation_fidelity_from_choi(rho, d)
            f_pred = (F_choi * d + 1.0) / (d + 1.0)
            max_f_diff = max(max_f_diff, abs(f_sim - f_pred))
            iso_rows.append(dict(d=d, F=F, f_pred=f_pred, f_sim=f_sim, diff=abs(f_sim - f_pred)))
            rows.append(dict(section="isotropic", d=d, F=F, f_pred=f_pred, f_sim=f_sim))

    # 2. Classical teleportation fidelity f_cl = 2/(d+1) and bound entangled states
    cl_f = {str(d): 2.0 / (d + 1.0) for d in (2, 3, 4)}
    be_checks = []
    bell_24 = np.zeros(8)
    bell_24[[0, 5]] = 1 / math.sqrt(2)
    witness_pt = np.outer(bell_24, bell_24).reshape(2, 4, 2, 4)
    witness_pt = witness_pt.transpose(0, 3, 2, 1).reshape(8, 8)
    bound = float(np.linalg.eigvalsh(witness_pt)[-1])
    for b in (0.2, 0.5, 0.8):
        rho_b = horodecki_ppt_bound_entangled(b)
        pt = rho_b.reshape(2, 4, 2, 4).transpose(0, 3, 2, 1).reshape(8, 8)
        min_pt = float(np.min(np.linalg.eigvalsh(pt)))
        overlap = float(np.vdot(bell_24, rho_b @ bell_24).real)
        be_checks.append(dict(b=b, min_PT_eig=min_pt, embedded_bell_overlap=overlap,
                              F_max=bound, f_max=(2 * bound + 1) / 3,
                              classical_f=cl_f["2"], values_are_upper_bounds=True))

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
        p_succ, F_filt = filter_branch(rho, W)
        f_filt = (2.0 * F_filt + 1.0) / 3.0
        conc_rows.append(dict(a=a, p_succ=p_succ, p_formula=2 * a * a * b * b, f_std=f_std, F_filt=F_filt, f_filt=f_filt))
        rows.append(dict(section="conclusive", d=a, F=p_succ, f_pred=f_std, f_sim=f_filt))

    max_p_diff = max(abs(r["p_succ"] - r["p_formula"]) for r in conc_rows)
    quasi_rows = quasidistillation()
    local_checks = dict(
        isotropic=max_f_diff < 1e-12,
        ppt=all(c["min_PT_eig"] >= -1e-12 and c["embedded_bell_overlap"] <= c["F_max"] + 1e-10
                and c["f_max"] <= c["classical_f"] + 1e-10 for c in be_checks),
        conclusive=max_p_diff < 1e-12 and all(abs(r["f_filt"] - 1) < 1e-12 for r in conc_rows),
        quasidistillation=all(abs(r["p_succ"] - r["p_formula"]) < 1e-12
                             and abs(r["F_filt"] - r["F_formula"]) < 1e-12 for r in quasi_rows),
    )
    metrics = dict(
        paper_reproduced=False,
        local_checks=local_checks,
        quasidistillation=quasi_rows,
        pending=["Full-rank and threshold mixed-state optimization (Secs. VI–VII)",
                 "General optimized teleportation identity beyond isotropic channels"],
        isotropic_channel_max_diff=max_f_diff,
        isotropic_rows=iso_rows,
        classical_teleportation_fidelity=cl_f,
        bound_entangled_checks=be_checks,
        conclusive_filter=conc_rows,
        note="PPT F_max and f_max are theoretical upper bounds for a qubit output. The embedded Bell overlap is a direct measurement.",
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
        ax2.plot(a_vals, [r["f_filt"] for r in conc_rows], "d:", label="Filtered fidelity")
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
