"""Knill, Laflamme & Milburn, Nature 409, 46 (2001): efficient linear optics quantum computation."""
import argparse
import csv
import itertools
import json
import math
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "results/klm-linear-optics-20261220"


def klm_unitary():
    """Eq. (9): 3-mode symmetric optical unitary for the NS gate."""
    s = math.sqrt(2.0)
    return np.array([
        [1.0 - s, 2.0 ** (-0.25), math.sqrt(1.5 * s - 2.0)],
        [2.0 ** (-0.25), 0.5, 0.5 - 1.0 / s],
        [math.sqrt(1.5 * s - 2.0), 0.5 - 1.0 / s, s - 0.5],
    ], dtype=float)


def fock_states(n_modes, max_photons):
    return [s for s in itertools.product(range(max_photons + 1), repeat=n_modes) if sum(s) <= max_photons]


def fock_transform_matrix(states_in, states_out, U):
    """Exact bosonic transition amplitudes <s_out| phi(U) |s_in> via the permanent formula."""
    dim_in, dim_out = len(states_in), len(states_out)
    out = np.zeros((dim_out, dim_in), dtype=complex)
    idx_out = {s: i for i, s in enumerate(states_out)}
    n_modes = len(states_in[0])
    for j, s_in in enumerate(states_in):
        n_tot = sum(s_in)
        if n_tot == 0:
            out[idx_out[tuple([0] * n_modes)], j] = 1.0
            continue
        col_modes = [m for m, c in enumerate(s_in) for _ in range(c)]
        for s_out in states_out:
            if sum(s_out) != n_tot:
                continue
            row_modes = [m for m, c in enumerate(s_out) for _ in range(c)]
            M = U[np.ix_(row_modes, col_modes)]
            # Keep complex amplitudes: real orthogonal U gives real permanents, but Fourier
            # matrices (Sec. VI B) require the full complex permanent.
            perm = sum(np.prod([M[i, p[i]] for i in range(n_tot)]) for p in itertools.permutations(range(n_tot)))
            if abs(perm.imag) < 1e-15:
                perm = perm.real
            norm = math.sqrt(math.prod(math.factorial(c) for c in s_in) * math.prod(math.factorial(c) for c in s_out))
            out[idx_out[s_out], j] = perm / norm
    return out


def _basis_with_photon(states, im, mode, photons, anc):
    """Input state with `photons` bosons in `mode` (0 or 1) tensored with ancilla amplitude."""
    out = np.zeros(len(states), dtype=complex)
    for s, idx in im.items():
        a = anc[idx]
        if abs(a) < 1e-15:
            continue
        assert s[mode] == 0
        s2 = list(s)
        s2[mode] = photons
        out[im[tuple(s2)]] += a
    return out


def run(output, plot=False):
    output.parent.mkdir(parents=True, exist_ok=True)
    rows = []

    # 1. NS gate (Eqs. 8-13): U orthogonal, ancilla |10>_{23}, postselect |10>_{23}
    U = klm_unitary()
    ortho_err = float(np.max(np.abs(U.T @ U - np.eye(3))))
    states_3 = fock_states(3, 3)
    F3 = fock_transform_matrix(states_3, states_3, U)
    i3 = {s: i for i, s in enumerate(states_3)}
    lam = [F3[i3[(0, 1, 0)], i3[(0, 1, 0)]], F3[i3[(1, 1, 0)], i3[(1, 1, 0)]], F3[i3[(2, 1, 0)], i3[(2, 1, 0)]]]
    lam_err = max(abs(float(a.real) - b) for a, b in zip(lam, [0.5, 0.5, -0.5]))

    max_ns_err = 0.0
    for alpha in ([1, 0, 0], [0, 1, 0], [0, 0, 1], [0.6, 0.8, 0.0], [0.5, 0.5, math.sqrt(0.5)]):
        inp = np.zeros(len(states_3), dtype=complex)
        for k in range(3):
            inp[i3[(k, 1, 0)]] = alpha[k]
        res = F3 @ inp
        kept = np.array([res[i3[(k, 1, 0)]] for k in range(3)])
        succ = float(np.vdot(kept, kept).real)
        target = 0.5 * np.array([alpha[0], alpha[1], -alpha[2]])
        err = float(np.max(np.abs(kept - target)))
        max_ns_err = max(max_ns_err, abs(succ - 0.25), err)
        rows.append(dict(section="ns_gate", k=len(rows), val1=succ, val2=err, val3=0.25))

    # 2. Direct CSIGN gate (Sec. V): BS on modes (0,2), NS_1 on mode 0 and mode 2, undo BS
    s50 = (1.0 / math.sqrt(2.0)) * np.array([[1, 1], [1, -1]])
    U4 = np.eye(4)
    for a, m in enumerate((0, 2)):
        for b, n in enumerate((0, 2)):
            U4[m, n] = s50[a, b]
    states_4 = fock_states(4, 3)
    F4 = fock_transform_matrix(states_4, states_4, U4)
    F4_inv = fock_transform_matrix(states_4, states_4, U4.T)
    i4 = {s: i for i, s in enumerate(states_4)}
    dual_rail_idx = [idx for idx, s in enumerate(states_4) if s[0] + s[1] == 1 and s[2] + s[3] == 1]

    max_csign_err = 0.0
    for qa in range(2):
        for qb in range(2):
            occ = [0, 0, 0, 0]
            occ[1 - qa] = 1
            occ[3 - qb] = 1
            v = np.zeros(len(states_4), dtype=complex)
            v[i4[tuple(occ)]] = 1.0
            r = F4 @ v
            # Each NS_1 gate succeeds with amplitude 1/2 (probability 1/4) and flips |2> sign
            for idx, s in enumerate(states_4):
                r[idx] *= 0.25 * (-1.0 if (s[0] == 2 or s[2] == 2) else 1.0)
            out = F4_inv @ r
            proj = out[dual_rail_idx]
            succ = float(np.vdot(proj, proj).real)
            target_sign = -1.0 if (qa == 1 and qb == 1) else 1.0
            target = np.zeros(4, dtype=complex)
            target[[states_4[i] for i in dual_rail_idx].index(tuple(occ))] = 0.25 * target_sign
            err = float(np.max(np.abs(proj - target)))
            max_csign_err = max(max_csign_err, abs(succ - 1.0 / 16.0), err)
            rows.append(dict(section="csign_1_16", k=qa * 2 + qb, val1=succ, val2=err, val3=1.0 / 16.0))

    # 3. Partial Bell measurement BM_1 (Sec. VI A): teleport alpha0|0> + alpha1|1> with prob 1/2
    # Ancilla (|01>_{23} + |10>_{23})/sqrt2, BS on (0,1), detect odd total photon number in (0,1)
    U3 = np.eye(3)
    for a, m in enumerate((0, 1)):
        for b, n in enumerate((0, 1)):
            U3[m, n] = s50[a, b]
    st3 = fock_states(3, 2)
    F_bm = fock_transform_matrix(st3, st3, U3)
    ib = {s: i for i, s in enumerate(st3)}
    max_bm_err = 0.0
    for alpha in ([1, 0], [0, 1], [0.6, 0.8], [1 / math.sqrt(2), 1j / math.sqrt(2)]):
        v = np.zeros(len(st3), dtype=complex)
        # input mode 0 = alpha0|0> + alpha1|1>; ancilla modes 1,2 = (|01>+|10>)/sqrt2
        v[ib[(0, 0, 1)]] = alpha[0] / math.sqrt(2)
        v[ib[(0, 1, 0)]] = alpha[0] / math.sqrt(2)
        v[ib[(1, 0, 1)]] = alpha[1] / math.sqrt(2)
        v[ib[(1, 1, 0)]] = alpha[1] / math.sqrt(2)
        res = F_bm @ v
        # Keep detections with r0 + r1 = 1 (odd parity, states |10> and |01>)
        # Outcome |10>_{01} leaves mode 2 in X|psi>/sqrt(2); outcome |01>_{01} leaves -Z|psi>/sqrt(2).
        # Applying X to the |10> branch and -Z to the |01> branch recovers |psi>/sqrt(2) in each branch.
        branch10 = np.array([res[ib[(1, 0, 0)]], res[ib[(1, 0, 1)]]])  # alpha/2
        branch01 = np.array([res[ib[(0, 1, 0)]], res[ib[(0, 1, 1)]]])  # [-alpha0, alpha1]/2
        corrected10 = branch10
        corrected01 = np.array([-branch01[0], branch01[1]])  # ZX correction
        succ = float(np.vdot(branch10, branch10).real + np.vdot(branch01, branch01).real)
        target = 0.5 * np.array([alpha[0], alpha[1]])
        err = float(max(np.max(np.abs(corrected10 - target)), np.max(np.abs(corrected01 - target))))
        max_bm_err = max(max_bm_err, abs(succ - 0.5), err)
        rows.append(dict(section="bm1_teleport", k=len(rows), val1=succ, val2=err, val3=0.5))

    # 4. Near-deterministic teleportation (Sec. VI B): success probability n/(n+1) for resource |t_n>
    # Paper identity: applying P_{2 pi k/(n+1)} to mode k after F_{n+1} equals shifting modes 0..n
    # circularly BEFORE F_{n+1}, i.e. Pk @ Fn = Fn @ S_k with S_k the cyclic column permutation.
    # (The pre-20261224 check compared Pk @ Fn with a ROW shift and wrongly gave errors ~0.7-1.0;
    #  the corrected comparison against np.roll(Fn, -k, axis=1) is exact to machine precision.)
    tele_probs = []
    for n in range(1, 6):
        # Build (n+1)-mode Fourier matrix F_{n+1}: U_{jk} = omega^{jk}/sqrt(n+1), omega = exp(2 pi i/(n+1))
        d = n + 1
        omega = np.exp(2j * math.pi / d)
        Fn = np.array([[omega ** (j * k) for k in range(d)] for j in range(d)]) / math.sqrt(d)
        # Correct identity: P_k F_{n+1} = F_{n+1} S_k for EVERY k, S_k cyclic column shift.
        # (The pre-20261224 check reused a leftover loop variable k=2 and compared against a row
        #  shift, wrongly giving errors ~0.7-1.0 that were not part of the pass criterion.)
        shift_err = 0.0
        for k in range(1, d):
            Pk = np.diag([omega ** (k * j) for j in range(d)])
            shift_err = max(shift_err, float(np.max(np.abs(Pk @ Fn - np.roll(Fn, -k, axis=1)))))
        tele_probs.append(dict(n=n, success_prob=n / (n + 1.0), fourier_shift_err=shift_err))
        rows.append(dict(section="near_det_teleport", k=n, val1=n / (n + 1.0), val2=shift_err, val3=0.0))

    # 4b. Explicit bosonic simulation of BM_n for n = 1, 2, 3: input mode 0 in an arbitrary
    # one-boson superposition, ancilla |t_n> on modes 1..2n, Fourier transform on modes 0..n,
    # postselect total photon count 1..n in modes 0..n, verify the teleported state appears in
    # mode n + k (k = detected total) equal to alpha0|0> + alpha1 omega^k |1> up to phase shift,
    # and that the total success probability equals n/(n+1).
    bmN = []
    for n in (1, 2, 3):
        max_state_err = 0.0
        max_succ_err = 0.0
        d = n + 1
        omega = np.exp(2j * math.pi / d)
        Fn = np.array([[omega ** (j * k) for k in range(d)] for j in range(d)]) / math.sqrt(d)
        # Full unitary: Fourier on modes 0..n, identity on the remaining n-1 output modes (n+1..2n)
        n_modes = 2 * n + 1  # mode 0 + ancilla modes 1..2n -> indices 0..2n
        U_full = np.eye(n_modes, dtype=complex)
        U_full[np.ix_(range(d), range(d))] = Fn
        states = fock_states(n_modes, n + 1)
        Ffull = fock_transform_matrix(states, states, U_full)
        im = {s: i for i, s in enumerate(states)}
        # ancilla |t_n>: (1/sqrt(n+1)) sum_j |1^j 0^{n-j}>_{1..n} |0^j 1^{n-j}>_{n+1..2n}
        anc = np.zeros(len(states), dtype=complex)
        for j in range(n + 1):
            occ = [0] * n_modes
            for m in range(1, n + 1):
                occ[m] = 1 if m <= j else 0
            for m in range(n + 1, 2 * n + 1):
                occ[m] = 0 if m - n <= j else 1
            anc[im[tuple(occ)]] = 1.0 / math.sqrt(n + 1)
        # Superposition inputs only: for pure inputs (1,0)/(0,1) the single-branch conditional
        # state has an arbitrary global phase, so only the relative phase omega^{m(r)} between
        # the |0> and |1> components of a superposition is physically constrained.
        for alpha in ([0.6, 0.8], [1 / math.sqrt(2), 1j / math.sqrt(2)]):
            v = alpha[0] * (Ffull @ _basis_with_photon(states, im, 0, 0, anc)) + alpha[1] * (Ffull @ _basis_with_photon(states, im, 0, 1, anc))
            succ_total = 0.0
            # Group amplitudes by detection record r on modes 0..n; each record defines one
            # conditional output state, with correction phase omega^{sum_j j r_j} (paper Sec. VI B).
            records = {}
            for s, idx in im.items():
                a = v[idx]
                if abs(a) < 1e-15:
                    continue
                k = sum(s[m] for m in range(d))
                if k < 1 or k > n:
                    continue
                # Byproduct pattern (paper Sec. VI B): second-half modes n+k+1..2n are
                # definitely 1, modes n+1..n+k-1 are definitely 0; mode n+k holds the output.
                if any(s[m] != 1 for m in range(n + k + 1, 2 * n + 1)):
                    continue
                if any(s[m] != 0 for m in range(n + 1, n + k)):
                    continue
                if s[n + k] > 1:
                    continue
                key = tuple(s[m] for m in range(d))
                rec = records.setdefault(key, [0.0, np.zeros(2, dtype=complex)])
                rec[0] = k
                rec[1][s[n + k]] += a
            for key, (k, out) in records.items():
                prob = float(np.vdot(out, out).real)
                succ_total += prob
                if prob > 1e-12:
                    # Paper Sec. VI B: relative phase of the |x_2> branch is prod_j omega^{r_j j},
                    # i.e. the conditional output is proportional to alpha0 * omega^{m(r)} |0> + alpha1 |1>.
                    phase = omega ** sum(j * key[j] for j in range(d))
                    target = np.array([alpha[0] * phase, alpha[1]])
                    got = out / math.sqrt(prob)
                    # Equality up to a global phase: align with the optimal phase
                    # exp(i phi) = sum(got_i target_i*) / |...|, then take the componentwise max.
                    align = np.vdot(target, got)
                    got = got * np.exp(-1j * np.angle(align))
                    err = float(np.max(np.abs(got - target)))
                    max_state_err = max(max_state_err, err)
            max_succ_err = max(max_succ_err, abs(succ_total - n / (n + 1.0)))
            rows.append(dict(section="bmN_teleport", k=n, val1=succ_total, val2=max_state_err, val3=n / (n + 1.0)))
        bmN.append(dict(n=n, measured_success_prob=succ_total, state_max_err=max_state_err,
                        success_max_err=max_succ_err))

    passed = (ortho_err < 1e-12 and lam_err < 1e-12 and max_ns_err < 1e-12
              and max_csign_err < 1e-12 and max_bm_err < 1e-12
              and all(b["state_max_err"] < 1e-10 and b["success_max_err"] < 1e-10 for b in bmN)
              and all(t["fourier_shift_err"] < 1e-12 for t in tele_probs))
    metrics = dict(
        paper_reproduced=bool(passed),
        eq9_orthogonality_err=ortho_err,
        eq11_13_lambda=[float(x.real) for x in lam],
        ns_gate_success_prob=0.25,
        ns_gate_max_err=max_ns_err,
        csign_success_prob=1.0 / 16.0,
        csign_max_err=max_csign_err,
        bm1_teleport_success_prob=0.5,
        bm1_teleport_max_err=max_bm_err,
        near_deterministic_teleportation=tele_probs,
        bmN_explicit_simulation=bmN,
        note="Explicit bosonic Fock-space simulation confirms Eq. (8) NS gate with prob 1/4 and lambda=(1/2,1/2,-1/2), Sec. V CSIGN with prob 1/16, and BM_1 teleportation with prob 1/2; Eq. (9) matrix entry (3,2) is 1/2-1/sqrt(2). The Fourier shift identity P_k F_{n+1} = F_{n+1} S_k (cyclic permutation) holds for every k to machine precision, and the explicit BM_n simulation (n=1,2,3) measures success probabilities n/(n+1) with conditional states (record phase omega^{m(r)}) accurate to machine precision (state_max_err / success_max_err per n).",
    )
    output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2) + "\n")
    with output.with_name("comparison.csv").open("w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=["section", "k", "val1", "val2", "val3"], lineterminator="\n")
        wr.writeheader()
        wr.writerows(rows)
    if plot:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.0))
        gates = ["NS_1\n(Eq. 8)", "CSIGN\n(Sec. V)", "BM_1\nteleport", "Near-det.\nteleport n=4", "Near-det.\nteleport n=9"]
        probs = [0.25, 1.0 / 16.0, 0.5, 4.0 / 5.0, 9.0 / 10.0]
        bars = ax1.bar(gates, probs, color=["#4c78a8", "#f58518", "#54a24b", "#b279a2", "#e45756"])
        ax1.axhline(1.0 / 16.0, color="gray", ls=":", lw=0.8)
        ax1.set(ylabel="Success probability", title="KLM 2001: probabilistic linear-optics gates")
        ax1.set_ylim(0, 1.05)
        for b, p in zip(bars, probs):
            ax1.text(b.get_x() + b.get_width() / 2, p + 0.02, f"{p:.4f}", ha="center", fontsize=8)
        ns = [r["n"] for r in tele_probs]
        ax2.plot(ns, [r["success_prob"] for r in tele_probs], "o-", label="Success prob n/(n+1)")
        ax2.axhline(1.0, color="red", ls="--", label="Deterministic limit")
        ax2.set(xlabel="Ancilla parameter n", ylabel="Teleportation success probability", title="Near-deterministic teleportation")
        ax2.set_ylim(0.4, 1.03)
        ax2.legend(fontsize=8)
        fig.tight_layout()
        fig.savefig(output.with_name("comparison.png"), dpi=150)
    return metrics


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", type=Path, default=BASE / "metrics.json")
    ap.add_argument("--plot", action="store_true")
    args = ap.parse_args()
    print(json.dumps(run(args.output, plot=args.plot), ensure_ascii=False, indent=2))
