"""Gutierrez, Smith, Lulushi, Janardan & Brown, arXiv:1605.03604 (2016): errors and pseudo-thresholds for incoherent and coherent noise."""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "results/gutierrez-pseudo-thresholds-20261220"

I2 = np.eye(2, dtype=complex)
X = np.array([[0, 1], [1, 0]], dtype=complex)
Y = np.array([[0, -1j], [1j, 0]], dtype=complex)
Z = np.diag([1.0, -1.0]).astype(complex)
H = (X + Z) / math.sqrt(2.0)
PAULIS = [np.eye(2, dtype=complex), X, Y, Z]
X_STABS = [[0, 2, 4, 6], [1, 2, 5, 6], [3, 4, 5, 6]]


def p_on(qs, ps, n=7):
    ops = [np.eye(2, dtype=complex)] * n
    for q, p in zip(qs, ps):
        ops[q] = p
    out = np.array([[1.0 + 0j]])
    for op in ops:
        out = np.kron(out, op)
    return out


def kraus_to_chi(kraus):
    """Normalized Pauli basis, trace(chi) = 2 for trace-preserving channels."""
    chi = np.zeros((4, 4), dtype=complex)
    for k in kraus:
        for i in range(4):
            for j in range(4):
                chi[i, j] += 0.5 * np.trace(PAULIS[i] @ k) * np.trace(PAULIS[j] @ k.conj().T)
    return chi


def unitary_kraus(theta, axis="z"):
    n = Z if axis == "z" else H
    return [math.cos(theta / 2.0) * I2 - 1j * math.sin(theta / 2.0) * n]


def adc_kraus(gamma):
    return [np.diag([1.0, math.sqrt(1.0 - gamma)]).astype(complex),
            np.array([[0.0, math.sqrt(gamma)], [0.0, 0.0]], dtype=complex)]


def polarization_kraus(p):
    axis = math.cos(math.pi / 8) * X + math.sin(math.pi / 8) * Y
    return [math.sqrt(1 - p) * I2, math.sqrt(p) * axis]


def avg_error_rate(chi):
    """r = 1 - <F> = (2 - chi_00) / 3 for a qubit channel (exact Bloch-sphere average)."""
    return float((2.0 - chi[0, 0].real) / 3.0)


def bloch_metrics(kraus, n_states=150):
    """Average trace distance over Fibonacci-sphere pure states."""
    idx = np.arange(n_states)
    phi = (1.0 + math.sqrt(5.0)) / 2.0
    z_vals = 1.0 - 2.0 * (idx + 0.5) / n_states
    theta_s = np.arccos(z_vals)
    phi_s = 2.0 * math.pi * idx / phi
    dists = []
    for th, ph in zip(theta_s, phi_s):
        psi = np.array([math.cos(th / 2.0), np.exp(1j * ph) * math.sin(th / 2.0)], dtype=complex)
        rho = np.outer(psi, psi.conj())
        out = sum(k @ rho @ k.conj().T for k in kraus)
        diff = out - rho
        dists.append(0.5 * float(np.sum(np.abs(np.linalg.eigvalsh(diff)))))
    return float(np.mean(dists))


def diamond_distance(kraus):
    """Exact half diamond norm for the three channel families used here."""
    if len(kraus) == 1:
        # Distance of the chord joining the two unitary eigenvalues.
        a, b = np.linalg.eigvals(kraus[0])
        return float(abs(a - b) / 2)
    k, jump = kraus
    if np.allclose(k, k[0, 0] * I2, rtol=0, atol=1e-14) and abs(np.trace(jump)) < 1e-14:
        # A traceless unitary error is perfectly distinguishable from I.
        return float(np.trace(jump.conj().T @ jump).real / 2)
    gamma = float(abs(jump[0, 1])**2)
    if 0 <= gamma <= 1 and np.allclose(kraus, adc_kraus(gamma)):
        return gamma  # attained by the excited input
    raise ValueError("Unsupported channel")


def steane_setup():
    proj = np.eye(128, dtype=complex)
    for qs in X_STABS:
        proj = proj @ (np.eye(128) + p_on(qs, [Z] * 4)) / 2.0
        proj = proj @ (np.eye(128) + p_on(qs, [X] * 4)) / 2.0
    ket0 = proj[:, 0].copy()
    ket0 /= np.linalg.norm(ket0)
    ket1 = proj[:, 127].copy()
    ket1 /= np.linalg.norm(ket1)
    log_basis = np.stack([ket0, ket1], axis=1)
    # Syndrome decode projectors for the 64 cosets
    decoders = []
    for syn in range(64):
        z_syn, x_syn = syn >> 3, syn & 7
        q_z = next((q for q in range(7) if sum((1 << i) for i, qs in enumerate(X_STABS) if q in qs) == x_syn), -1)
        q_x = next((q for q in range(7) if sum((1 << i) for i, qs in enumerate(X_STABS) if q in qs) == z_syn), -1)
        e_t = np.eye(128, dtype=complex)
        if q_z >= 0:
            e_t = e_t @ p_on([q_z], [Z])
        if q_x >= 0:
            e_t = e_t @ p_on([q_x], [X])
        decoders.append(log_basis.conj().T @ e_t.conj().T)
    return log_basis, decoders


def steane_rzc_chi(theta, log_basis, decoders, faulty=True):
    """Exact 13-qubit pure-state simulation of Steane [[7,1,3]] EC under R_Z(theta) on data + ancillas."""
    perm = np.arange(8192)
    for i, qs in enumerate(X_STABS):
        for q in qs:
            flip = ((perm >> (12 - q)) & 1) == 1
            perm[flip] ^= 1 << (12 - (7 + i))
    for i, qs in enumerate(X_STABS):
        for q in qs:
            flip = ((perm >> (12 - (10 + i))) & 1) == 1
            perm[flip] ^= 1 << (12 - q)
    idx = np.arange(8192)
    data_bits = np.array([[(j >> (12 - q)) & 1 for q in range(7)] for j in idx])
    anc_bits = np.array([[(j >> (12 - q)) & 1 for q in range(7, 13)] for j in idx])
    d_ang = theta if faulty else 0.0
    D = np.exp(-0.5j * theta * (7 - 2 * data_bits.sum(axis=1))) * np.exp(-0.5j * d_ang * (6 - 2 * anc_bits.sum(axis=1)))
    inputs = [log_basis[:, 0], log_basis[:, 1], (log_basis[:, 0] + log_basis[:, 1]) / math.sqrt(2),
              (log_basis[:, 0] + 1j * log_basis[:, 1]) / math.sqrt(2)]
    e_rhos = []
    for vin in inputs:
        full = np.zeros(8192, dtype=complex)
        full.reshape(128, 8, 8)[:, 0, :] = vin[:, None] * (np.ones(8) / math.sqrt(8))[None, :]
        full = D * full[perm]
        t = full.reshape((2,) * 13)
        for q in (10, 11, 12):
            t = np.moveaxis(np.tensordot(H, t, axes=([1], [q])), 0, q)
        full = t.reshape(8192)
        rho_log = np.zeros((2, 2), dtype=complex)
        for syn in range(64):
            z_syn, x_syn = syn >> 3, syn & 7
            mask = (((idx >> 3) & 7) == z_syn) & ((idx & 7) == x_syn)
            branch = full[mask]
            if np.vdot(branch, branch).real < 1e-18:
                continue
            q_z = next((q for q in range(7) if sum((1 << i) for i, qs in enumerate(X_STABS) if q in qs) == x_syn), -1)
            q_x = next((q for q in range(7) if sum((1 << i) for i, qs in enumerate(X_STABS) if q in qs) == z_syn), -1)
            corr = np.eye(128, dtype=complex)
            if q_z >= 0:
                corr = corr @ p_on([q_z], [Z])
            if q_x >= 0:
                corr = corr @ p_on([q_x], [X])
            psi_b = corr @ branch
            for dec_t in decoders:
                vlog = dec_t @ psi_b
                rho_log += np.outer(vlog, vlog.conj())
        e_rhos.append(rho_log)
    e_i = e_rhos[0] + e_rhos[1]
    e_z = e_rhos[0] - e_rhos[1]
    e_x = 2.0 * e_rhos[2] - e_i
    e_y = 2.0 * e_rhos[3] - e_i
    e_p = [e_i, e_x, e_y, e_z]
    a_mat = np.zeros((16, 16), dtype=complex)
    b_vec = np.zeros(16, dtype=complex)
    k16 = 0
    for k in range(4):
        for a in range(2):
            for b in range(2):
                for i in range(4):
                    for j in range(4):
                        a_mat[k16, 4 * i + j] = (PAULIS[i] @ PAULIS[k] @ PAULIS[j])[a, b]
                b_vec[k16] = e_p[k][a, b]
                k16 += 1
    return 2.0 * np.linalg.lstsq(a_mat, b_vec, rcond=None)[0].reshape(4, 4)


def run(output, plot=False):
    output.parent.mkdir(parents=True, exist_ok=True)
    rows = []

    # 1. Physical process matrices and metrics for the 4 target channels
    phys = {}
    for name, kraus, param in (
        ("RZC", unitary_kraus(0.02, "z"), 0.02),
        ("RHC", unitary_kraus(0.02, "h"), 0.02),
        ("ADC", adc_kraus(0.02), 0.02),
        ("Pol_pi8_C", polarization_kraus(0.02), 0.02),
    ):
        chi = kraus_to_chi(kraus)
        r_avg = avg_error_rate(chi)
        d_tr = bloch_metrics(kraus)
        d_dia = diamond_distance(kraus)
        phys[name] = dict(param=param, chi00=float(chi[0, 0].real), chi_offdiag=str(chi[0, 1 if name == "RHC" else 3]),
                          chi_diag=float(chi[3 if name == "RZC" else 1, 3 if name == "RZC" else 1].real),
                          chi_xy=float(chi[1, 2].real), avg_error_rate=r_avg, avg_trace_dist=d_tr, diamond_dist=d_dia)

    # Check exact physical formulas: RZC chi0z = i*theta, chi_zz = theta^2/2, r = theta^2/6, D_dia = theta/2
    th = 0.02
    c_rz = kraus_to_chi(unitary_kraus(th, "z"))
    phys_rz_ok = (abs(c_rz[0, 3] - 1j * math.sin(th)) < 1e-12 and abs(c_rz[3, 3].real - 2 * math.sin(th / 2) ** 2) < 1e-12
                  and abs(avg_error_rate(c_rz) - (2.0 / 3.0) * math.sin(th / 2.0) ** 2) < 1e-12 and abs(diamond_distance(unitary_kraus(th, "z")) - math.sin(th / 2)) < 1e-12)

    # 2. Steane [[7,1,3]] logical process matrix: perfect vs faulty syndrome extraction
    log_basis, decoders = steane_setup()
    c_perfect = steane_rzc_chi(0.02, log_basis, decoders, faulty=False)
    c_faulty1 = steane_rzc_chi(0.005, log_basis, decoders, faulty=True)
    c_faulty2 = steane_rzc_chi(0.010, log_basis, decoders, faulty=True)
    chi0z_coeff = float(((c_faulty1[0, 3] / 0.005 ** 3 + c_faulty2[0, 3] / 0.010 ** 3) / 2.0).imag)
    chizz_coeff = float(((c_faulty1[3, 3] / 0.005 ** 4 + c_faulty2[3, 3] / 0.010 ** 4) / 2.0).real)
    r_faulty = avg_error_rate(c_faulty2)
    d_dia_faulty = float(abs(c_faulty2[0, 3]) / 2.0)  # coherent off-diagonal dominates diamond distance at low theta
    rows.append(dict(section="steane_perfect", theta=0.02, chi00=float(c_perfect[0, 0].real),
                     chi0z=float(abs(c_perfect[0, 3])), chizz=float(c_perfect[3, 3].real)))
    rows.append(dict(section="steane_faulty", theta=0.01, chi00=float(c_faulty2[0, 0].real),
                     chi0z=float(c_faulty2[0, 3].imag), chizz=float(c_faulty2[3, 3].real)))

    # 3. Pseudo-thresholds from the paper's leading-order coefficients (Tables III, V, VII, IX -> Tables X-XIII)
    # Column entries in Tables III/V/VII/IX for logical level are in units of 1e-3 (i.e. coefficient * 1e3).
    pseudo = {}
    # ADC: phys r = (1/3) gamma, D_tr = 0.55 gamma, D_dia = gamma; log r = 760 gamma^2, D_tr = 780 gamma^2, D_dia = 1140 gamma^2
    pseudo["ADC"] = dict(r_th=(1.0 / 3.0) / 760.0, dtr_th=0.55 / 780.0, ddia_th=1.0 / 1140.0,
                         paper_r=4.8e-4, paper_dtr=7.7e-4, paper_ddia=9.10e-4)
    # Table V leading coefficients, not the crossings reported in Table XI.
    pseudo["Pol_pi8_C"] = dict(r_th=0.67 / 2260, dtr_th=0.79 / 2510, ddia_th=1 / 3390,
                               paper_r=3.1e-4, paper_dtr=3.4e-4, paper_ddia=3.02e-4)
    # RZC (Table VII): phys r = theta^2/6, D_tr = 0.39 theta, D_dia = theta/2; log r = 2600 theta^4, D_tr = 214 theta^3, D_dia = 273 theta^3
    pseudo["RZC"] = dict(r_th=math.sqrt((1.0 / 6.0) / 2600.0), dtr_th=math.sqrt(0.39 / 214.0), ddia_th=math.sqrt(0.5 / 273.0),
                         paper_r=7.92e-3, paper_dtr=39.8e-3, paper_ddia=39.8e-3)
    # RHC (Table IX): phys r = theta^2/6, D_tr = 0.39 theta, D_dia = theta/2; log r = 8500 theta^4, D_tr = 450 theta^3, D_dia = 589 theta^3
    pseudo["RHC"] = dict(r_th=math.sqrt((1.0 / 6.0) / 8500.0), dtr_th=math.sqrt(0.39 / 450.0), ddia_th=math.sqrt(0.5 / 589.0),
                         paper_r=4.3e-3, paper_dtr=28.5e-3, paper_ddia=27.7e-3)
    # PCa bounds for coherent channels (Table VI: log chi_zz = 206 theta^4 -> r = 206/3 theta^4 = 68.7 theta^4 = 0.0687e3 theta^4)
    pseudo["RZC_PCa_r_th"] = math.sqrt((1.0 / 6.0) / 68.67)

    errors = {"chi0z": abs(abs(chi0z_coeff) / 558 - 1),
              "chizz": abs(chizz_coeff / 7870 - 1)}
    metrics = dict(
        paper_reproduced=False,
        physical_rzc_passed=bool(phys_rz_ok),
        table_vi_relative_errors=errors,
        table_vi_passed=max(errors.values()) <= 0.05,
        physical_channels=phys,
        steane_logical=dict(perfect_ec_chi0z_max=float(abs(c_perfect[0, 3])),
                            perfect_ec_chizz_max=float(abs(c_perfect[3, 3])),
                            faulty_ec_chi0z_theta3_coeff=chi0z_coeff,
                            faulty_ec_chizz_theta4_coeff=chizz_coeff,
                            faulty_ec_r_at_0p01=r_faulty,
                            faulty_ec_ddiamond_at_0p01=d_dia_faulty,
                            ddiamond_over_r_pow_3_4=d_dia_faulty / (r_faulty ** 0.75),
                            note="Single data and ancilla rotation layer, not the paper's gate-level faulty EC."),
        estimates_from_published_coefficients=pseudo,
        independent_pseudo_thresholds=None,
    )
    output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2))
    with output.with_name("comparison.csv").open("w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=["section", "theta", "chi00", "chi0z", "chizz"], lineterminator="\n")
        wr.writeheader()
        wr.writerows(rows)
    if plot:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.0))
        ths = np.logspace(-3.2, -1.0, 60)
        ax1.loglog(ths, ths * ths / 6.0, "-", label="Physical RZC <1-F> ~ theta^2/6")
        ax1.loglog(ths, ths / 2.0, "-", label="Physical RZC D_diamond ~ theta/2")
        ax1.loglog(ths, 2600.0 * ths ** 4, "--", label="Logical RZC <1-F> ~ 2.6e3 theta^4")
        ax1.loglog(ths, 273.0 * ths ** 3, "--", label="Logical RZC D_diamond ~ 273 theta^3")
        ax1.axvline(pseudo["RZC"]["r_th"], color="gray", ls=":", label="r pseudo-threshold ~7.9e-3")
        ax1.axvline(pseudo["RZC"]["ddia_th"], color="black", ls=":", label="D_diamond pseudo-threshold ~4.0e-2")
        ax1.set(xlabel="theta (rad)", ylabel="Error magnitude", title="Published leading terms (not fitted)")
        ax1.legend(fontsize=6.5)
        names = ["ADC", "Pol_pi8_C", "RZC", "RHC"]
        xpos = np.arange(len(names))
        ax2.bar(xpos - 0.2, [pseudo[k]["r_th"] * 1e4 for k in names], width=0.4, label="<1-F> threshold (x1e4)")
        ax2.bar(xpos + 0.2, [pseudo[k]["ddia_th"] * 1e4 for k in names], width=0.4, label="D_diamond threshold (x1e4)")
        ax2.set_xticks(xpos)
        ax2.set_xticklabels(names)
        ax2.set(ylabel="Level-1 pseudo-threshold (x 1e-4)", title="Crossings estimated from published coefficients")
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
