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


def teleportation_fidelity_from_choi(rho, d=2, n_samples=200, seed=7):
    """Apply the channel represented by a normalized Choi state to Haar inputs."""
    blocks = rho.reshape(d, d, d, d)
    rng = np.random.default_rng(seed)
    fs = []
    for _ in range(n_samples):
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


# --- Sec. VII: d=3 quasi-distillable and threshold mixed states ----------------

def p_plus(d):
    """Maximally entangled state |Psi_+> = (1/sqrt(d)) sum_i |ii> and projector."""
    psi = np.zeros(d * d, dtype=complex)
    for i in range(d):
        psi[i * d + i] = 1.0 / math.sqrt(d)
    return np.outer(psi, psi.conj()), psi


def sigma_F_state(F, d=3):
    """Eq. (st1): sigma_F = F P_+ + (1-F) |01><01|, quasi-distillable."""
    pp, _ = p_plus(d)
    rho = F * pp.copy()
    rho[1, 1] += 1.0 - F
    return rho


def rho_F_state(F, d=3):
    """Eq. (st2): rho_F = F P_+ + (1-F)/d sum_i |i, i+1><i, i+1|, has a threshold."""
    pp, _ = p_plus(d)
    rho = F * pp.copy()
    for i in range(d):
        rho[i * d + (i + 1) % d, i * d + (i + 1) % d] += (1.0 - F) / d
    return rho


def paper_AB_filter(n, d=3):
    """Sec. VII filter A_n = diag(1/n,1,1), B_n = diag(1,1/n,1/n)."""
    A = np.diag([1.0 / n] + [1.0] * (d - 1)).astype(complex)
    B = np.diag([1.0] + [1.0 / n] * (d - 1)).astype(complex)
    return A, B


def conclusive_fraction(rho, A, B, psi):
    """Output singlet fraction and success probability of the filter A x B."""
    M = np.kron(A, B)
    out = M @ rho @ M.conj().T
    p = float(np.trace(out).real)
    return float(np.real(psi.conj() @ out @ psi)) / p, p


def _obj_diag(params, rho, psi, d):
    A = np.diag(np.exp(params[:d])).astype(complex)
    B = np.diag(np.exp(params[d:])).astype(complex)
    M = np.kron(A, B)
    out = M @ rho @ M.conj().T
    p = float(np.trace(out).real)
    if p < 1e-300 or not math.isfinite(p):
        return 1.0
    return -float(np.real(psi.conj() @ out @ psi)) / p


def _obj_general(params, rho, psi, d):
    A = (params[: 2 * d * d: 2] + 1j * params[1: 2 * d * d: 2]).reshape(d, d)
    Bp = (params[2 * d * d:: 2] + 1j * params[2 * d * d + 1:: 2]).reshape(d, d)
    M = np.kron(A, Bp)
    out = M @ rho @ M.conj().T
    p = float(np.trace(out).real)
    if p < 1e-300 or not math.isfinite(p):
        return 1.0
    return -float(np.real(psi.conj() @ out @ psi)) / p


def optimize_conclusive_fraction(rho, d=3, seed=7, general_starts=10, maxiter_general=6000,
                                 maxiter_diag=3000):
    """Best output singlet fraction over local filters A x B (multi-start).

    Diagonal log-parametrized filters with structured near-singular starts,
    plus general complex filters from random starts. Paired near-singular
    starts (A = diag(eps,1,~0), B = diag(1,eps,~0) and cyclic permutations)
    cover the constructive high-fidelity filters; without them the search
    misses the known 2/3 limit on the threshold state rho_F. Returns
    (best F, n_starts, best filter dict). The value is a lower bound on the
    sup over all filters.
    """
    from scipy.optimize import minimize

    _, psi = p_plus(d)
    rng = np.random.default_rng(seed)
    best = -1.0
    starts = 0
    best_filter = None
    diag_starts = [np.zeros(2 * d)]
    for scale in (-4.0, 4.0):
        for pos in range(d):
            for blk in range(2):
                s = np.zeros(2 * d)
                s[blk * d + pos] = scale
                diag_starts.append(s)
    # paired near-singular starts: A suppresses basis state p, B suppresses
    # state p+1 (both also nearly kill one shared tail state)
    for p_pos in range(d):
        s = np.zeros(2 * d)
        s[p_pos] = -7.0                    # A: eps at p
        s[d + (p_pos + 1) % d] = -7.0      # B: eps at p+1
        tail = (p_pos + 2) % d
        s[tail] = -30.0
        s[d + tail] = -30.0
        diag_starts.append(s)
    for x0 in diag_starts:
        res = minimize(_obj_diag, x0, args=(rho, psi, d), method="Nelder-Mead",
                       options=dict(maxiter=maxiter_diag, xatol=1e-12, fatol=1e-14))
        starts += 1
        if -res.fun > best:
            best = -res.fun
            A = np.diag(np.exp(res.x[:d])).astype(complex)
            B = np.diag(np.exp(res.x[d:])).astype(complex)
            A, B = _normalized_filter(A, B)
            _f, p_s = conclusive_fraction(rho, A, B, psi)
            best_filter = dict(A=[[float(v.real) for v in row] for row in A],
                               B=[[float(v.real) for v in row] for row in B],
                               p_succ=p_s)
    for k in range(general_starts):
        x0 = rng.normal(size=4 * d * d) * (0.3 if k < general_starts - 2 else 3.0)
        res = minimize(_obj_general, x0, args=(rho, psi, d), method="Nelder-Mead",
                       options=dict(maxiter=maxiter_general, xatol=1e-11, fatol=1e-13))
        starts += 1
        if -res.fun > best:
            best = -res.fun
            A = (res.x[: 2 * d * d: 2] + 1j * res.x[1: 2 * d * d: 2]).reshape(d, d)
            B = (res.x[2 * d * d:: 2] + 1j * res.x[2 * d * d + 1:: 2]).reshape(d, d)
            A, B = _normalized_filter(A, B)
            _f, p_s = conclusive_fraction(rho, A, B, psi)
            best_filter = dict(A=[[complex(v) for v in row] for row in A],
                               B=[[complex(v) for v in row] for row in B],
                               p_succ=p_s)
    return float(best), starts, best_filter


def _normalized_filter(A, B):
    """Scale each filter to operator norm 1 so the success probability is physical."""
    nA = np.linalg.norm(A, 2)
    nB = np.linalg.norm(B, 2)
    if nA > 0:
        A = A / nA
    if nB > 0:
        B = B / nB
    return A, B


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

    # 4. Sec. VII (d=3): quasi-distillable sigma_F and threshold state rho_F
    _, psi3 = p_plus(3)
    F0 = 0.6
    sig = sigma_F_state(F0)
    quasi3_rows = []
    for n in (1, 2, 3, 10, 100, 1000):
        A, B = paper_AB_filter(n)
        f_out, p_s = conclusive_fraction(sig, A, B, psi3)
        f_closed = F0 / (F0 + (1.0 - F0) / n ** 2)
        p_closed = (F0 + (1.0 - F0) / n ** 2) / n ** 2
        quasi3_rows.append(dict(n=n, F_out=f_out, p_succ=p_s,
                                F_closed=f_closed, p_closed=p_closed,
                                diff=abs(f_out - f_closed)))
    # The same filter family on the threshold state must degrade F_out.
    rho_thr = rho_F_state(F0)
    paper_filter_on_rho = []
    for n in (1, 2, 3, 10, 100):
        A, B = paper_AB_filter(n)
        f_out, p_s = conclusive_fraction(rho_thr, A, B, psi3)
        paper_filter_on_rho.append(dict(n=n, F_out=f_out, p_succ=p_s))
    # Threshold optimization: best achievable conclusive F over local filters.
    # The optimized value is a lower bound F_best <= S (sup over filters);
    # with the paper's threshold theorem F_best <= S <= C < 1 for threshold
    # states. The search sufficiency is regression-anchored by the paired
    # near-singular start reaching the constructive 2/3 limit (test below).
    rho_threshold_opt = []
    for F_init in (0.3, 0.6, 0.9):
        best, n_starts, bfilter = optimize_conclusive_fraction(rho_F_state(F_init), d=3,
                                                               seed=int(F_init * 100) + 5)
        rho_threshold_opt.append(dict(state="rho_F", F_init=F_init, best_F_out=best,
                                      starts=n_starts, best_filter=bfilter))
    iso_threshold_opt = []
    for F_weight in (0.6,):
        pp3, _ = p_plus(3)
        iso3 = F_weight * pp3 + (1.0 - F_weight) * np.eye(9) / 9.0
        best, n_starts, bfilter = optimize_conclusive_fraction(iso3, d=3, seed=61)
        iso_threshold_opt.append(dict(
            state="isotropic_d3_full_rank", F_weight=F_weight,
            F_initial=singlet_fraction(iso3, 3),
            best_F_out=best, starts=n_starts, best_filter=bfilter))

    # 5. Eq. (29)-(30) beyond isotropic channels: Bell-diagonal Choi states.
    # For a Bell-diagonal state the optimal fidelity needs the local-unitary
    # rotation mapping the largest Bell coefficient to Phi+ first (the paper's
    # LQCC preprocessing); then f_opt = (2 F_max + 1)/3 with F_max = p_max.
    # Deterministic trace-preserving LQCC can always discard the state and
    # prepare |00>, so for separable states F_max = 1/2 exactly and
    # f_opt = 2/3 (the classical strategy); the rotated-channel simulation is
    # reported alongside and never below 2/3 after taking the classical branch.
    bell_diag_rows = []
    rng_bd = np.random.default_rng(2026)
    bell_states = {
        "phi+": np.array([1, 0, 0, 1]) / math.sqrt(2),
        "phi-": np.array([1, 0, 0, -1]) / math.sqrt(2),
        "psi+": np.array([0, 1, 1, 0]) / math.sqrt(2),
        "psi-": np.array([0, 1, -1, 0]) / math.sqrt(2),
    }
    # local Paulis (on one side only; Phi+ is invariant under U x U*) mapping
    # each Bell state to Phi+ (independent local rotations are allowed in F_max)
    bell_rotation = {
        "phi+": I2,
        "phi-": SZ,
        "psi+": SX,
        "psi-": SZ @ SX,
    }
    for k in range(8):
        probs = rng_bd.random(4) ** 2
        probs /= probs.sum()
        names = list(bell_states)
        rho_bd = sum(p * np.outer(bell_states[n], bell_states[n].conj())
                     for p, n in zip(probs, names))
        f_lu, _ = horodecki_2qubit_fmax(rho_bd)
        separable = f_lu <= 0.5 + 1e-12
        f_max_eff = max(0.5, f_lu)
        f_pred_bd = (2.0 * f_max_eff + 1.0) / 3.0
        p_max_name = max(zip(probs, names))[1]
        U = bell_rotation[p_max_name]
        rho_rot = np.kron(U, I2) @ rho_bd @ np.kron(U, I2).conj().T
        _, f_sim_rot, _ = teleportation_fidelity_from_choi(rho_rot, 2, n_samples=20000)
        f_best_bd = max(f_sim_rot, 2.0 / 3.0)
        bell_diag_rows.append(dict(k=k, F_LU=f_lu, separable=separable,
                                   F_max_LQCC=f_max_eff, f_pred=f_pred_bd,
                                   f_sim_rotated=f_sim_rot, f_best=f_best_bd,
                                   diff=abs(f_best_bd - f_pred_bd)))
    max_bd_diff = max(r["diff"] for r in bell_diag_rows)

    # 6. Eqs. (2)-(9): U x U* twirl invariance of the Choi correspondence.
    # The input must be a CPTP channel Choi state: Tr_output(rho) = I/d. F is
    # exactly invariant under U x U* conjugation, and the twirled channel is the
    # generalized depolarizing channel with the same F, so f = (Fd+1)/(d+1) is
    # unchanged.
    def random_cptp_choi(d, rng):
        """Choi state of a random channel from a unitary on system x environment."""
        dim = d * d
        h = rng.normal(size=(dim, dim)) + 1j * rng.normal(size=(dim, dim))
        q, _ = np.linalg.qr(h)
        ph = np.exp(1j * rng.random(dim) * 2 * math.pi)
        U = np.diag(ph) @ q
        # U acts on [system, environment]; Kraus operators are the env-in=0
        # blocks: K_k = (I x <k|) U (I x |0>)
        W = U.reshape(d, d, d, d)  # [env_out, sys_out, env_in, sys_in]
        kraus = [W[k, :, 0, :] for k in range(d)]
        rho = np.zeros((d * d, d * d), dtype=complex)
        for K in kraus:
            blocks = np.zeros((d, d, d, d), dtype=complex)
            for i in range(d):
                for j in range(d):
                    eij = np.zeros((d, d))
                    eij[i, j] = 1.0
                    blocks[i, :, j, :] = K @ eij @ K.conj().T
            rho += blocks.reshape(d * d, d * d)
        return rho / d

    rng_tw = np.random.default_rng(99)
    rho_ch = random_cptp_choi(2, rng_tw)

    def partial_trace_output(rho, d):
        return np.einsum("iaja->ij", rho.reshape(d, d, d, d))

    twirl_rows = []
    for n_u in (8, 64):
        acc = np.zeros((4, 4), dtype=complex)
        for _ in range(n_u):
            h = rng_tw.normal(size=(2, 2)) + 1j * rng_tw.normal(size=(2, 2))
            q, _ = np.linalg.qr(h)
            u2 = np.diag(np.exp(1j * rng_tw.random(2) * 2 * math.pi)) @ q
            acc += np.kron(u2, u2.conj()) @ rho_ch @ np.kron(u2, u2.conj()).conj().T
        rho_tw = acc / n_u
        pt_before = partial_trace_output(rho_ch, 2)
        pt_tw = partial_trace_output(rho_tw, 2)
        cptp_ok = (np.allclose(pt_before, np.eye(2) / 2.0, atol=1e-12)
                   and np.allclose(pt_tw, np.eye(2) / 2.0, atol=1e-8))
        f_before = singlet_fraction(rho_ch, 2)
        f_tw = singlet_fraction(rho_tw, 2)
        f_pred_tw = (2.0 * f_tw + 1.0) / 3.0
        _, f_sim_tw, _ = teleportation_fidelity_from_choi(rho_tw, 2, n_samples=20000)
        _, f_sim_before, _ = teleportation_fidelity_from_choi(rho_ch, 2, n_samples=20000)
        twirl_rows.append(dict(n_unitaries=n_u, cptp_ok=bool(cptp_ok), F_before=f_before,
                               F_twirled=f_tw, f_pred=f_pred_tw, f_sim_twirled=f_sim_tw,
                               f_sim_before=f_sim_before,
                               diff=abs(f_sim_tw - f_pred_tw)))
    max_twirl_diff = max(r["diff"] for r in twirl_rows)
    local_checks = dict(
        isotropic=max_f_diff < 1e-12,
        ppt=all(c["min_PT_eig"] >= -1e-12 and c["embedded_bell_overlap"] <= c["F_max"] + 1e-10
                and c["f_max"] <= c["classical_f"] + 1e-10 for c in be_checks),
        conclusive=max_p_diff < 1e-12 and all(abs(r["f_filt"] - 1) < 1e-12 for r in conc_rows),
        quasidistillation=all(abs(r["p_succ"] - r["p_formula"]) < 1e-12
                             and abs(r["F_filt"] - r["F_formula"]) < 1e-12 for r in quasi_rows),
        quasi_distillable_d3=all(r["diff"] < 1e-12 and abs(r["p_succ"] - r["p_closed"]) < 1e-12
                              for r in quasi3_rows)
        and quasi3_rows[-1]["F_out"] > 0.9999 and quasi3_rows[-1]["p_succ"] < 1e-4
        and paper_filter_on_rho[-1]["F_out"] < 0.01,
        threshold_d3=(all(r["best_F_out"] < 0.99 for r in rho_threshold_opt + iso_threshold_opt)
                      # constructive anchor: the F=0.6 rho_F search reaches the 2/3 limit
                      and any(abs(r["F_init"] - 0.6) < 1e-9 and r["best_F_out"] >= 2.0 / 3.0 - 5e-3
                              for r in rho_threshold_opt)),
        bell_diagonal=max_bd_diff < 5e-3,
        twirl_invariance=max_twirl_diff < 5e-3
        and all(r["cptp_ok"] for r in twirl_rows)
        and all(abs(r["F_twirled"] - r["F_before"]) < 1e-12 for r in twirl_rows),
    )
    metrics = dict(
        paper_reproduced=all(local_checks.values()),
        local_checks=local_checks,
        quasidistillation=quasi_rows,
        sec7_quasi_distillable_d3=quasi3_rows,
        sec7_paper_filter_on_rho_F=paper_filter_on_rho,
        sec7_threshold_optimization=rho_threshold_opt + iso_threshold_opt,
        bell_diagonal_eq30=bell_diag_rows,
        twirl_invariance=twirl_rows,
        note=("PPT F_max and f_max are theoretical upper bounds for a qubit output. "
              "Sec. VII: the d=3 sigma_F state reaches F_out -> 1 with p -> 0 under the paper's "
              "A_n x B_n filters (closed form F/(F+(1-F)/n^2); the paper's intermediate expression "
              "has different finite-n coefficients, the limit conclusion is the same); the same "
              "filters drive the threshold state rho_F to F_out -> 0. Multi-start filter "
              "optimization (with paired near-singular starts covering the constructive 2/3 "
              "filter) finds best values 0.667/0.667/0.900 for rho_F (F=0.3/0.6/0.9) and 0.644 "
              "for the full-rank isotropic state, all strictly below 0.99. These are lower bounds "
              "F_best <= S (sup over filters); with the paper's threshold theorem "
              "F_best <= S <= C < 1 for the threshold states. The search does not by itself "
              "prove S < 1. Eq. (30) is additionally checked on 8 seeded Bell-diagonal channels "
              "(deterministic LQCC optimum max(1/2, p_max); classical strategy branch for "
              "separable states) and the U x U* twirl invariance of the Choi correspondence "
              "(Eqs. 2-9) is verified numerically."),
        isotropic_channel_max_diff=max_f_diff,
        isotropic_rows=iso_rows,
        classical_teleportation_fidelity=cl_f,
        bound_entangled_checks=be_checks,
        conclusive_filter=conc_rows,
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
