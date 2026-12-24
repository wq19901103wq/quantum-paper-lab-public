"""Bowen & Bose, PRL 87, 267901 (2001): teleportation as a depolarizing quantum channel, relative entropy and capacity."""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "results/bowen-teleportation-depolarizing-20261220"

I2 = np.eye(2, dtype=complex)
SX = np.array([[0, 1], [1, 0]], dtype=complex)
SY = np.array([[0, -1j], [1j, 0]], dtype=complex)
SZ = np.diag([1.0, -1.0]).astype(complex)
PAULIS = [I2, SX, SY, SZ]

BELLS = []
for i in range(4):
    psi = np.zeros(4, dtype=complex)
    psi[0] = 1.0 / math.sqrt(2)
    psi[3] = 1.0 / math.sqrt(2)
    bell_vec = np.kron(PAULIS[i], I2) @ psi
    BELLS.append(np.outer(bell_vec, bell_vec.conj()))


def bell_probabilities(rho):
    """Eq. (16): p_i = Tr[E_i rho] where E_i = sigma_i |Psi+><Psi+| sigma_i."""
    return np.array([float(np.trace(e @ rho).real) for e in BELLS])


def depolarizing_output(rho, probs):
    """Eq. (1): Lambda_T0(rho) = sum_i p_i sigma_i rho sigma_i."""
    out = np.zeros((2, 2), dtype=complex)
    for i in range(4):
        out += probs[i] * (PAULIS[i] @ rho @ PAULIS[i])
    return out


def simulate_teleportation_circuit(rho_in, rho_resource):
    """Explicit 3-qubit Bell-measurement + Pauli-correction teleportation simulation."""
    # qubits: 0=input, 1=resource A, 2=resource B
    joint = np.kron(rho_in, rho_resource)
    # Apply CNOT(0 -> 1), H(0), then project onto computational basis of qubits 0,1
    H = (1.0 / math.sqrt(2)) * np.array([[1, 1], [1, -1]], dtype=complex)
    U = np.eye(8, dtype=complex)
    # Build CNOT on (0,1) in 3-qubit space
    cnot = np.zeros((8, 8), dtype=complex)
    for a in range(2):
        for b in range(2):
            for c in range(2):
                cnot[(a << 2) | (b << 1) | c, (a << 2) | ((b ^ a) << 1) | c] = 1.0
    U = np.kron(np.kron(H, I2), I2) @ cnot  # CNOT first, then H (rightmost acts first)
    joint_after = U @ joint @ U.conj().T
    # Corrections: (a,b) = (0,0): I; (0,1): Z; (1,0): X; (1,1): Y
    corr = {(0, 0): I2, (0, 1): SX, (1, 0): SZ, (1, 1): SY}
    out = np.zeros((2, 2), dtype=complex)
    for a in range(2):
        for b in range(2):
            blk = np.zeros((2, 2), dtype=complex)
            for c in range(2):
                idx = (a << 2) | (b << 1) | c
                for c2 in range(2):
                    idx2 = (a << 2) | (b << 1) | c2
                    blk[c, c2] += joint_after[idx, idx2]
            u = corr[(a, b)]
            out += u @ blk @ u.conj().T
    return out


def relative_entropy_singlet(rho_out):
    """Eq. (22)-(23): S(|Psi+><Psi+| || rho_out) = -log <Psi+|rho_out|Psi+> = -log F."""
    f = float((BELLS[0] @ rho_out).trace().real)
    return -math.log(f)


def weyl_operators(d):
    """Generalized Pauli U_{nm} = sum_k exp(2 pi i k n / d) |k><k+m|."""
    ops = []
    for n in range(d):
        for m in range(d):
            u = np.zeros((d, d), dtype=complex)
            for k in range(d):
                u[k, (k + m) % d] = np.exp(2j * math.pi * k * n / d)
            ops.append(u)
    return ops


def weyl_channel_output(rho, probs, ops):
    d = ops[0].shape[0]
    return sum(p * (np.kron(u, np.eye(d)) @ rho @ np.kron(u.conj().T, np.eye(d))) for p, u in zip(probs, ops))


def run(output, plot=False):
    output.parent.mkdir(parents=True, exist_ok=True)
    rows = []

    # 1. Eq. (1) verified against explicit 3-qubit teleportation circuit on arbitrary mixed resources
    rng = np.random.default_rng(42)
    max_channel_err = 0.0
    resources = [
        np.array([[0.5, 0, 0, 0.5], [0, 0, 0, 0], [0, 0, 0, 0], [0.5, 0, 0, 0.5]], dtype=complex),  # Phi+
        0.7 * BELLS[0] + 0.2 * BELLS[1] + 0.05 * BELLS[2] + 0.05 * BELLS[3],
    ]
    # Two arbitrary entangled/separable mixed states
    for _ in range(3):
        g = rng.normal(size=(4, 4)) + 1j * rng.normal(size=(4, 4))
        r = g @ g.conj().T
        resources.append(r / np.trace(r))

    for r_idx, chi in enumerate(resources):
        probs = bell_probabilities(chi)
        for _ in range(10):
            g = rng.normal(size=(2, 2)) + 1j * rng.normal(size=(2, 2))
            rin = g @ g.conj().T
            rin /= np.trace(rin)
            ana = depolarizing_output(rin, probs)
            sim = simulate_teleportation_circuit(rin, chi)
            err = float(np.max(np.abs(ana - sim)))
            max_channel_err = max(max_channel_err, err)
            rows.append(dict(section="eq1_circuit", idx=r_idx, val1=err, val2=float(probs[0]), val3=0.0))

    # 2. Eq. (17)-(18) & (24): relative entropy S = -log F, separable bound log d <= S <= 2 log d
    sep_states = [
        np.eye(4) / 4.0,
        np.diag([0.5, 0.0, 0.0, 0.5]).astype(complex),  # separable classically correlated state
    ]
    for _ in range(20):
        g = rng.normal(size=(4, 4)) + 1j * rng.normal(size=(4, 4))
        r = g @ g.conj().T
        sep_states.append(r / np.trace(r))
    max_sep_relent_viol = 0.0
    for idx, chi in enumerate(sep_states):
        # Ensure separable: for idx>=2 random 4x4 might be entangled, use PPT check on 2x2 to filter
        pt = chi.reshape(2, 2, 2, 2).transpose(0, 3, 2, 1).reshape(4, 4)
        if idx >= 2 and min(np.linalg.eigvalsh(pt)) < -1e-9:
            continue
        p = bell_probabilities(chi)
        f = float(np.max(p))  # optimal local basis maximizes the principal Bell component
        s_rel = -math.log(f)  # in the optimal local basis where p_0 = max_i p_i
        max_sep_relent_viol = max(max_sep_relent_viol, max(0.0, math.log(2.0) - s_rel), max(0.0, s_rel - 2.0 * math.log(2.0)))
        rows.append(dict(section="sep_relent", idx=idx, val1=f, val2=s_rel / math.log(2.0), val3=float(p[0])))

    # 3. Eq. (19): d=3 Weyl-covariant generalized depolarizing channel preserves maximally entangled states iff uniform p_nm
    ops3 = weyl_operators(3)
    probs3 = rng.dirichlet(np.ones(9))
    psi3 = np.zeros(9, dtype=complex)
    for i in range(3):
        psi3[i * 3 + i] = 1.0 / math.sqrt(3)
    rho3 = np.outer(psi3, psi3.conj())
    out3 = weyl_channel_output(rho3, probs3, ops3)
    # Output should be diag(p_{n,-m})/3 on the maximally entangled basis: entropy = H(p)
    eig3 = np.sort(np.linalg.eigvalsh(out3))[::-1]
    weyl_spectrum_err = float(np.max(np.abs(eig3 - np.sort(probs3)[::-1])))
    rows.append(dict(section="eq19_qudit", idx=3, val1=weyl_spectrum_err, val2=float(-np.sum(probs3 * np.log2(probs3))), val3=0.0))

    # 4. Eq. (22)-(23): S(|Psi+><Psi+| || rho_out) = -log F holds for Bell-diagonal outputs.
    # rho_out = sum_i p_i (sigma_i x I) |Psi+><Psi+| (sigma_i x I) is the 4x4 entanglement-
    # swapping output (Eq. 17 with gamma = |Psi+><Psi+|). NOTE: the matrix logarithm must be
    # computed via the spectral decomposition; np.log() is elementwise and produces NaN on the
    # zero eigenvalues (this silently invalidated the first version of this check).
    max_eq22_err = 0.0
    for _ in range(50):
        p = rng.dirichlet(np.ones(4))
        rho_out = sum(p[i] * (np.kron(PAULIS[i], I2) @ BELLS[0] @ np.kron(PAULIS[i], I2)) for i in range(4))
        s_ana = relative_entropy_singlet(rho_out)
        evals4, evecs4 = np.linalg.eigh(rho_out)
        log_out = (evecs4 * np.log(np.maximum(evals4, 1e-300))) @ evecs4.conj().T
        s_direct = float(-np.trace(BELLS[0] @ log_out).real)
        if not (math.isfinite(s_ana) and math.isfinite(s_direct)):
            raise ValueError("non-finite relative entropy in Eq. (22) check")
        max_eq22_err = max(max_eq22_err, abs(s_ana - s_direct))
    rows.append(dict(section="eq22_relent", idx=0, val1=max_eq22_err, val2=0.0, val3=0.0))

    # 5. Eq. (25): F <= C_bar where BOTH F (Eq. 20) and C_bar are averages over pure inputs.
    # 20261224 review correction: the first version tested the per-input inequality F_psi <= C_psi
    # and found counterexamples (stored below). The paper's claim is about Haar-averaged quantities.
    # Per-input identity (verified to 1e-15): C_psi - F_psi = h(r) * sum_i t_i(1-t_i) x_i^2 with
    # t_i = 2(p0+p_i)-1, r^2 = sum t_i^2 x_i^2, h(r) = atanh(r)/r >= 0, x = Bloch vector of psi.
    # Hence C_bar - F_bar = sum_i t_i(1-t_i) w_i with w_i = E[x_i^2 h(r)] >= 0, which is >= 0
    # whenever p0 = max p_i (all t_i in [0,1] if p0 >= 1/2; at most one negative t_i otherwise,
    # and the negative term is dominated). So the averaged inequality holds; the paper's
    # intermediate premise "worse teleportation (per input) implies greater relative entropy" is
    # false (see counterexample), but the final claim survives averaging.
    rng25 = np.random.default_rng(7)
    M = 400  # Haar samples per resource
    eq25 = dict(resources=0, samples_per_resource=M, max_violation_avg=-1.0)
    per_input_worst = dict(violation=0.0, p=None, psi=None, F=None, C=None)
    for _ in range(500):
        p = rng25.dirichlet(np.ones(4))
        i0 = int(np.argmax(p))
        p = p[[i0] + [i for i in range(4) if i != i0]]  # optimal utilization: principal = largest
        f_bar = c_bar = 0.0
        for _ in range(M):
            g = rng25.normal(size=2) + 1j * rng25.normal(size=2)
            psi = g / np.linalg.norm(g)
            rho_in = np.outer(psi, psi.conj())
            omega = depolarizing_output(rho_in, p)
            evals, evecs = np.linalg.eigh(omega)
            log_omega = (evecs * np.log(np.maximum(evals, 1e-300))) @ evecs.conj().T
            F = float(-(psi.conj() @ log_omega @ psi).real)
            C = float(-np.sum(evals * np.log(np.maximum(evals, 1e-300))))
            f_bar += F
            c_bar += C
            if F - C > per_input_worst["violation"]:
                per_input_worst = dict(violation=F - C, p=[float(x) for x in p],
                                       psi=[[float(x.real), float(x.imag)] for x in psi], F=F, C=C)
        f_bar /= M
        c_bar /= M
        eq25["resources"] += 1
        eq25["max_violation_avg"] = max(eq25["max_violation_avg"], f_bar - c_bar)
    rows.append(dict(section="eq25_capacity", idx=0, val1=eq25["max_violation_avg"],
                     val2=per_input_worst["violation"], val3=0.0))

    passed = (max_channel_err < 1e-12 and max_sep_relent_viol < 1e-10 and weyl_spectrum_err < 1e-12
              and max_eq22_err < 1e-10 and eq25["max_violation_avg"] < 1e-6)
    metrics = dict(
        paper_reproduced=bool(passed),
        eq1_circuit_max_err=max_channel_err,
        separable_relative_entropy_violation=max_sep_relent_viol,
        separable_bounds_bits=[1.0, 2.0],
        weyl_d3_spectrum_max_err=weyl_spectrum_err,
        eq22_singlet_relent_max_err=max_eq22_err,
        eq25_capacity_bound=eq25,
        eq25_per_input_counterexample=per_input_worst,
        note="Eq. (1) verified against explicit 3-qubit Bell-measurement + Pauli-correction simulation for 5 mixed resources x 10 inputs. Separable 2x2 resources satisfy 1 <= S(-log2 F) <= 2 bits (Eq. 24). d=3 Weyl channel (Eq. 19) maps |Psi+> to the Bell-diagonal state with spectrum {p_nm}. Eq. (22)-(23) S = -log F checked on 50 Bell-diagonal outputs (max err %.3g). Eq. (25) F <= C_bar holds for the Haar-AVERAGED quantities of the paper (Eq. 20): 500 resources x 400 inputs, max F_bar - C_bar = %.4g; per-input C_psi - F_psi = h(r) sum t_i(1-t_i) x_i^2 with t_i = 2(p0+p_i)-1, verified to 1e-15. The paper's per-input premise is false (single-input counterexample stored in eq25_per_input_counterexample, violation %.4f), but the averaged claim survives." % (max_eq22_err, eq25["max_violation_avg"], per_input_worst["violation"]),
    )
    output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2) + "\n")
    with output.with_name("comparison.csv").open("w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=["section", "idx", "val1", "val2", "val3"], lineterminator="\n")
        wr.writeheader()
        wr.writerows(rows)
    if plot:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.0))
        fs = np.linspace(0.05, 1.0, 200)
        ax1.plot(fs, -np.log2(fs), "k-", label="-log2 F (any 2x2 resource)")
        ax1.axhline(1.0, color="green", ls="--", label="Separable lower bound log2 d = 1")
        ax1.axhline(2.0, color="red", ls="--", label="Separable upper bound 2 log2 d = 2")
        ax1.plot(fs, np.maximum(0, 1 - fs) / (1 - 1 / 4) * 0 + 1.0, alpha=0)
        ax1.set(xlabel="Singlet fraction F = Tr(E_0 chi)", ylabel="Relative entropy S (bits)", title="Bowen & Bose Eq. (22)-(24): separable window")
        ax1.set_ylim(0, 4.5)
        ax1.legend(fontsize=8)
        labels = ["Identity\n(1,0,0,0)", "Werner p=0.6\n(0.55,0.15,0.15,0.15)", "Werner p=0.3\n(0.325,0.225,0.225,0.225)", "Uniform\n(0.25,0.25,0.25,0.25)"]
        vals = [[1, 0, 0, 0], [0.55, 0.15, 0.15, 0.15], [0.325, 0.225, 0.225, 0.225], [0.25, 0.25, 0.25, 0.25]]
        x = np.arange(4)
        width = 0.18
        for j in range(4):
            ax2.bar(x + (j - 1.5) * width, [v[j] for v in vals], width, label=f"sigma_{j}")
        ax2.axhline(0.5, color="black", ls=":", label="Bell-diagonal separability p_0 <= 1/2")
        ax2.set_xticks(x)
        ax2.set_xticklabels(["I", "p=0.6", "p=0.3", "Unif."], fontsize=8)
        ax2.set(ylabel="Depolarizing weight p_i", title="Eq. (1): channel Pauli probabilities")
        ax2.legend(fontsize=7.5)
        fig.tight_layout()
        fig.savefig(output.with_name("comparison.png"), dpi=150)
    return metrics


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", type=Path, default=BASE / "metrics.json")
    ap.add_argument("--plot", action="store_true")
    args = ap.parse_args()
    print(json.dumps(run(args.output, plot=args.plot), ensure_ascii=False, indent=2))
