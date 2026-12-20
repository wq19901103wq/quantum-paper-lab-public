"""Duer, Vidal & Cirac, PRA 62, 062314 (2000): three qubits can be entangled in two inequivalent ways."""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "results/duer-vidal-cirac-ghz-w-20261220"

SX = np.array([[0, 1], [1, 0]], dtype=complex)
SY = np.array([[0, -1j], [1j, 0]], dtype=complex)


def state_vec(bits):
    v = np.zeros(8, dtype=complex)
    v[int(bits, 2)] = 1.0
    return v


GHZ = (state_vec("000") + state_vec("111")) / math.sqrt(2)
W = (state_vec("001") + state_vec("010") + state_vec("100")) / math.sqrt(3)


def three_tangle(psi):
    """Coffman-Kundu-Wootters 3-tangle tau = |sum ...| for a 3-qubit pure state."""
    a = psi.reshape(2, 2, 2)
    # tau = 4 |det(A)| where A_{ij} = sum_k a_{ik0} a_{jk1} - a_{ik1} a_{jk0}? Use standard hyperdeterminant:
    tau = (a[0, 0, 0] * a[1, 1, 1] - a[0, 0, 1] * a[1, 1, 0]
           - a[0, 1, 0] * a[1, 0, 1] + a[0, 1, 1] * a[1, 0, 0])
    # Full polynomial: tau = 4 |a000^2 a111^2 + ... - 2 ...|
    t2 = (a[0, 0, 0] ** 2 * a[1, 1, 1] ** 2 + a[0, 0, 1] ** 2 * a[1, 1, 0] ** 2
          + a[0, 1, 0] ** 2 * a[1, 0, 1] ** 2 + a[1, 0, 0] ** 2 * a[0, 1, 1] ** 2
          - 2 * a[0, 0, 0] * a[0, 0, 1] * a[1, 1, 0] * a[1, 1, 1]
          - 2 * a[0, 0, 0] * a[0, 1, 0] * a[1, 0, 1] * a[1, 1, 1]
          - 2 * a[0, 0, 0] * a[1, 0, 0] * a[0, 1, 1] * a[1, 1, 1]
          - 2 * a[0, 0, 1] * a[0, 1, 0] * a[1, 0, 1] * a[1, 1, 0]
          - 2 * a[0, 0, 1] * a[1, 0, 0] * a[0, 1, 1] * a[1, 1, 0]
          - 2 * a[0, 1, 0] * a[1, 0, 0] * a[0, 1, 1] * a[1, 0, 1]
          + 4 * a[0, 0, 1] * a[0, 1, 0] * a[1, 0, 0] * a[1, 1, 1]
          + 4 * a[0, 0, 0] * a[0, 1, 1] * a[1, 0, 1] * a[1, 1, 0])
    return float(4.0 * abs(t2))


def reduced_two_qubit(psi, keep=(0, 1)):
    rho = np.outer(psi, psi.conj()).reshape(2, 2, 2, 2, 2, 2)
    trace_out = [i for i in range(3) if i not in keep]
    # Move keep to front
    perm = list(keep) + trace_out
    rho_p = rho.transpose(perm + [p + 3 for p in perm])
    d1 = 2 ** len(keep)
    d2 = 2 ** len(trace_out)
    rho_m = rho_p.reshape(d1, d2, d1, d2)
    return np.trace(rho_m, axis1=1, axis2=3)


def concurrence_2q(rho):
    ry = np.kron(SY, SY)
    ev = np.sort(np.sqrt(np.maximum(0.0, np.real(np.linalg.eigvals(rho @ (ry @ rho.conj() @ ry))))))[::-1]
    return float(max(0.0, ev[0] - ev[1] - ev[2] - ev[3]))


def w_n_state(n_qubits):
    v = np.zeros(2 ** n_qubits, dtype=complex)
    for i in range(n_qubits):
        v[1 << i] = 1.0 / math.sqrt(n_qubits)
    return v


def apply_local_maps(psi, maps):
    return np.einsum("ai,bj,ck,ijk->abc", maps[0], maps[1], maps[2], psi.reshape(2, 2, 2)).reshape(8)


def run(output, plot=False):
    output.parent.mkdir(parents=True, exist_ok=True)
    # 1. 3-tangle & pairwise concurrence of GHZ vs W (Eqs. 1, 2, 35).
    tau_ghz, tau_w = three_tangle(GHZ), three_tangle(W)
    c_ghz = [concurrence_2q(reduced_two_qubit(GHZ, pair)) for pair in ((0, 1), (0, 2), (1, 2))]
    c_w = [concurrence_2q(reduced_two_qubit(W, pair)) for pair in ((0, 1), (0, 2), (1, 2))]

    # 2. SLOCC conversion of generic GHZ-class states (Eq. 15) and W-class states (Eq. 26).
    rng = np.random.default_rng(20261220)
    slocc_ok = True
    slocc_max_error = 0.0
    for _ in range(20):
        # Random GHZ-class state from Eq. (15)
        delta = float(rng.uniform(0.1, math.pi / 4))
        al, be, ga = rng.uniform(0.1, math.pi / 2, 3)
        ph = float(rng.uniform(0, 2 * math.pi))
        ca, sa = math.cos(al), math.sin(al)
        cb, sb = math.cos(be), math.sin(be)
        cc, sc = math.cos(ga), math.sin(ga)
        cd, sd = math.cos(delta), math.sin(delta)
        K = 1.0 / (1.0 + 2 * cd * sd * ca * cb * cc * math.cos(ph))
        psi_g = math.sqrt(K) * (cd * state_vec("000") + sd * np.exp(1j * ph)
                                * np.kron(np.kron([ca, sa], [cb, sb]), [cc, sc]))
        # Invert each local pair {|0>, cos(theta)|0>+sin(theta)|1>};
        # the image is proportional to cd|000>+sd exp(i phi)|111>.
        maps_g = [np.array([[1.0, -c / s], [0.0, 1.0 / s]], dtype=complex)
                  for c, s in ((ca, sa), (cb, sb), (cc, sc))]
        canonical_g = apply_local_maps(psi_g, maps_g)
        target_g = cd * state_vec("000") + sd * np.exp(1j * ph) * state_vec("111")
        err_g = float(np.max(np.abs(canonical_g - math.sqrt(K) * target_g)))
        slocc_max_error = max(slocc_max_error, err_g)
        if err_g > 1e-9 or abs(three_tangle(psi_g) - (2 * K * cd * sd * sa * sb * sc) ** 2) > 1e-9:
            slocc_ok = False
        # Random W-class state Eq. (26)
        abc = rng.uniform(0.05, 0.3, 3)
        d_w = 1.0 - sum(abc)
        psi_w = (math.sqrt(abc[0]) * state_vec("001") + math.sqrt(abc[1]) * state_vec("010")
                 + math.sqrt(abc[2]) * state_vec("100") + math.sqrt(d_w) * state_vec("000"))
        # A local shear removes |000>; diagonal filters then equalize W amplitudes.
        maps_w = [np.array([[1.0, -math.sqrt(d_w / abc[2])], [0.0, 1.0]], dtype=complex),
                  np.eye(2, dtype=complex), np.eye(2, dtype=complex)]
        sheared_w = apply_local_maps(psi_w, maps_w)
        scales = [1.0 / math.sqrt(x) for x in reversed(abc)]
        maps_equal = [np.diag([1.0, scales[i]]) for i in range(3)]
        canonical_w = apply_local_maps(sheared_w, maps_equal)
        # The result is sqrt(3)|W>, up to its common normalization.
        w_error = float(np.max(np.abs(canonical_w / np.linalg.norm(canonical_w) - W)))
        slocc_max_error = max(slocc_max_error, w_error)
        if w_error > 1e-9 or abs(three_tangle(psi_w)) > 1e-9:
            slocc_ok = False

    # 3. Generalized W_N states Eqs. (43)-(45): C_{kappa mu} = 2/N, average C^2 = 4/N^2.
    wn_rows = []
    for n_q in range(3, 8):
        wn = w_n_state(n_q)
        # Reduced two-qubit state by tracing out all but first two qubits
        rho_full = np.outer(wn, wn.conj()).reshape([2] * (2 * n_q))
        keep = [0, 1]
        perm = keep + list(range(2, n_q))
        rho_p = rho_full.transpose(perm + [p + n_q for p in perm]).reshape(4, 2 ** (n_q - 2), 4, 2 ** (n_q - 2))
        rho12 = np.trace(rho_p, axis1=1, axis2=3)
        c_pair = concurrence_2q(rho12)
        avg_c2 = (n_q * (n_q - 1) / 2.0) * (c_pair ** 2) / (n_q * (n_q - 1) / 2.0)
        wn_rows.append(dict(N=n_q, C_pair=c_pair, expected_2_over_N=2.0 / n_q,
                            avg_C2=avg_c2, expected_4_over_N2=4.0 / (n_q * n_q)))

    ghz_w_core_ok = (abs(tau_ghz - 1.0) < 1e-12 and abs(tau_w) < 1e-12 and max(c_ghz) < 1e-12
                     and all(abs(c - 2.0 / 3.0) < 1e-12 for c in c_w)
                     and all(abs(r["C_pair"] - r["expected_2_over_N"]) < 1e-9 for r in wn_rows))
    passed = (ghz_w_core_ok
              and slocc_ok)
    metrics = dict(
        paper_reproduced=bool(passed),
        three_tangle_GHZ=tau_ghz,
        three_tangle_W=tau_w,
        pairwise_concurrence_GHZ=c_ghz,
        pairwise_concurrence_W=c_w,
        average_C2_W=sum(c * c for c in c_w) / 3.0,
        slocc_conversions_ok=bool(slocc_ok),
        slocc_conversion_max_error=slocc_max_error,
        ghz_w_invariant_checks_ok=bool(ghz_w_core_ok),
        W_N_scaling=wn_rows,
        note="W state reduced density matrix rho_AB = (2/3)|Psi+><Psi+| + (1/3)|00><00| gives C=2/3 and C^2=4/9.",
    )
    output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2))
    with output.with_name("comparison.csv").open("w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=["N", "C_pair", "expected_2_over_N", "avg_C2", "expected_4_over_N2"], lineterminator="\n")
        wr.writeheader()
        wr.writerows(wn_rows)
    if plot:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.0))
        ax1.bar(["GHZ 3-tangle", "W 3-tangle", "GHZ pair C", "W pair C"], [tau_ghz, tau_w, c_ghz[0], c_w[0]],
                color=["#1f77b4", "#ff7f0e", "#1f77b4", "#ff7f0e"])
        ax1.set(ylabel="Entanglement measure", title="GHZ vs W entanglement (Dür-Vidal-Cirac)")
        ns = [r["N"] for r in wn_rows]
        ax2.plot(ns, [r["C_pair"] for r in wn_rows], "o-", label="Pair C(W_N) = 2/N")
        ax2.plot(ns, [r["avg_C2"] for r in wn_rows], "s--", label="Mean C^2 = 4/N^2")
        ax2.set(xlabel="N", ylabel="Entanglement", title="Robustness of W_N against particle loss")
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
