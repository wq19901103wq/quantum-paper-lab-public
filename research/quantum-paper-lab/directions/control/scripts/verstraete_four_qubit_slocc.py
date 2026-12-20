"""Verstraete, Dehaene, De Moor & Verschelde, PRA 65, 052112 (2002): four qubits can be entangled in nine different ways."""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "results/verstraete-four-qubit-slocc-20261220"

# Eq. (1): unitary change to the magic basis.
T_MAT = np.array([[1, 0, 0, 1],
                  [0, 1j, 1j, 0],
                  [0, -1, 1, 0],
                  [1j, 0, 0, -1j]]) / math.sqrt(2)
I2 = np.eye(2)
SX = np.array([[0, 1], [1, 0]], dtype=complex)
SY = np.array([[0, -1j], [1j, 0]], dtype=complex)
SZ = np.diag([1.0, -1.0]).astype(complex)


def basis_vec(s):
    v = np.zeros(16, dtype=complex)
    v[int(s, 2)] = 1.0
    return v


def canonical_families(a=0.8, b=0.6, c=0.4, d=0.3):
    """Theorem 2: the 9 SLOCC families (up to normalization)."""
    fams = {}
    v = np.zeros(16, dtype=complex)
    for s, w in (("0000", (a + d) / 2), ("1111", (a + d) / 2), ("0011", (a - d) / 2), ("1100", (a - d) / 2),
                 ("0101", (b + c) / 2), ("1010", (b + c) / 2), ("0110", (b - c) / 2), ("1001", (b - c) / 2)):
        v += w * basis_vec(s)
    fams["G_abcd"] = v
    fams["L_abc2"] = ((a + b) / 2) * (basis_vec("0000") + basis_vec("1111")) + ((a - b) / 2) * (basis_vec("0011") + basis_vec("1100")) \
        + c * (basis_vec("0101") + basis_vec("1010")) + basis_vec("0110")
    fams["L_a2b2"] = a * (basis_vec("0000") + basis_vec("1111")) + b * (basis_vec("0101") + basis_vec("1010")) + basis_vec("0110") + basis_vec("0011")
    fams["L_ab3"] = a * (basis_vec("0000") + basis_vec("1111")) + ((a + b) / 2) * (basis_vec("0101") + basis_vec("1010")) \
        + ((a - b) / 2) * (basis_vec("0110") + basis_vec("1001")) + (1j / math.sqrt(2)) * (basis_vec("0001") + basis_vec("0010") + basis_vec("0111") + basis_vec("1011"))
    fams["L_a4"] = a * (basis_vec("0000") + basis_vec("0101") + basis_vec("1010") + basis_vec("1111")) + (1j * basis_vec("0001") + basis_vec("0110") - 1j * basis_vec("1011"))
    fams["L_a2_03+1"] = a * (basis_vec("0000") + basis_vec("1111")) + basis_vec("0011") + basis_vec("0101") + basis_vec("0110")
    fams["L_05+3"] = basis_vec("0000") + basis_vec("0101") + basis_vec("1000") + basis_vec("1110")
    fams["L_07+1"] = basis_vec("0000") + basis_vec("1011") + basis_vec("1101") + basis_vec("1110")
    fams["L_03+1_03+1"] = basis_vec("0000") + basis_vec("0111")
    return fams


def slocc_spectrum(psi):
    """Eigenvalues of P = [[0, R], [R^T, 0]] with R = T * psi_reshaped * T^dagger (Eqs. 1-2, 5)."""
    psi = psi / np.linalg.norm(psi)
    psi_mat = psi.reshape(4, 4)
    R = T_MAT @ psi_mat @ T_MAT.conj().T
    P = np.block([[np.zeros((4, 4), dtype=complex), R], [R.T, np.zeros((4, 4), dtype=complex)]])
    ev = np.sort_complex(np.linalg.eigvals(P))
    # P is symmetric complex; use eigvals of P (not Hermitian), magnitudes give (|a|,|b|,|c|,|d|)
    mags = np.sort(np.abs(ev))
    # Positive real parts (up to numerical phase)
    pos = []
    for z in ev:
        if z.real > 1e-8 or (abs(z.real) <= 1e-8 and z.imag >= 0):
            pos.append(z)
    return np.array(pos), mags, R


def m_alpha(eigs, alpha):
    """Eq. (11)-(12): M_alpha = |sum_i a_i^alpha|^(2/alpha)."""
    return float(abs(np.sum(eigs ** alpha)) ** (2.0 / alpha))


def wootters_concurrence(rho2):
    """Wootters concurrence for a 2-qubit density matrix."""
    yy = np.kron(SY, SY)
    R = rho2 @ yy @ rho2.conj() @ yy
    ev = np.sort(np.sqrt(np.maximum(0.0, np.real(np.linalg.eigvals(R)))))[::-1]
    return float(max(0.0, ev[0] - ev[1] - ev[2] - ev[3]))


def reduced_2qubit(psi, keep=(0, 1)):
    psi = psi / np.linalg.norm(psi)
    t = psi.reshape(2, 2, 2, 2)
    # Permute kept axes to front
    order = list(keep) + [q for q in range(4) if q not in keep]
    t = t.transpose(order).reshape(4, 4)
    return t @ t.conj().T


def three_tangle_pure(psi3):
    """CKW 3-tangle: four times the modulus of Cayley's hyperdeterminant."""
    psi3 = psi3 / np.linalg.norm(psi3)
    x = psi3
    tangle = (x[0] ** 2 * x[7] ** 2 + x[1] ** 2 * x[6] ** 2 + x[2] ** 2 * x[5] ** 2 + x[3] ** 2 * x[4] ** 2
              - 2.0 * (x[0] * x[1] * x[6] * x[7] + x[0] * x[2] * x[5] * x[7] + x[0] * x[3] * x[4] * x[7]
                       + x[1] * x[2] * x[5] * x[6] + x[1] * x[3] * x[4] * x[6] + x[2] * x[3] * x[4] * x[5])
              + 4.0 * (x[0] * x[3] * x[5] * x[6] + x[1] * x[2] * x[4] * x[7]))
    return float(4 * abs(tangle))


def run(output, plot=False):
    output.parent.mkdir(parents=True, exist_ok=True)
    rows = []

    a, b, c, d = 0.8, 0.6, 0.4, 0.3
    fams = canonical_families(a, b, c, d)
    # Theorem 2 labels give the four eigenvalues up to sign before normalization.
    expected_roots = {
        "G_abcd": (a, b, c, d),
        "L_abc2": (a, b, c, c),
        "L_a2b2": (a, a, b, b),
        "L_ab3": (a, a, a, b),
        "L_a4": (a, a, a, a),
        "L_a2_03+1": (a, a, 0, 0),
        "L_05+3": (0, 0, 0, 0),
        "L_07+1": (0, 0, 0, 0),
        "L_03+1_03+1": (0, 0, 0, 0),
    }
    fam_rows = []
    for name, v in fams.items():
        _, mags, R = slocc_spectrum(v)
        expected = np.asarray(expected_roots[name]) / np.linalg.norm(v)
        # Four power sums determine the characteristic polynomial of R R^T.
        # They avoid the eigenvalue splitting of defective Jordan blocks.
        squared = R @ R.T
        moments = np.array([np.trace(np.linalg.matrix_power(squared, k)) for k in range(1, 5)])
        target = np.array([np.sum(expected ** (2*k)) for k in range(1, 5)])
        err = float(np.max(np.abs(moments - target)))
        raw_error = float(np.max(np.abs(mags - np.sort(np.repeat(np.abs(expected), 2)))))
        fam_rows.append(dict(family=name, n_nonzero_eigs=int(np.sum(mags > 1e-6)),
                             max_eig=float(mags[-1]), min_eig=float(mags[0]),
                             expected_roots_up_to_sign=expected.tolist(),
                             max_power_sum_error=err, power_sums_match=err <= 1e-10,
                             raw_magnitude_max_error=raw_error,
                             M2=float(abs(moments[0]))))
        rows.append(dict(section="families", name=name, val1=float(mags[-1]),
                         val2=float(mags[0]), val3=float(abs(moments[0]))))

    # 2. Specific examples from the paper
    w4 = sum(basis_vec(s) for s in ("0001", "0010", "0100", "1000")) / 2.0
    _, w_mags, w_R = slocc_spectrum(w4)
    w_nilpotence_error = float(np.max(np.abs(np.linalg.matrix_power(w_R @ w_R.T, 4))))
    w_nonzero = 0 if w_nilpotence_error <= 1e-10 else int(np.sum(w_mags > 1e-8))
    w_conc = wootters_concurrence(reduced_2qubit(w4, (0, 1)))

    # GHZ on qubits 0,1,2 + sep on 3: |0000> + |1110> -> trace out 0 gives |00><00| + |11><11| (tau=0); 3-tangle of (0,1,2) is 1
    ghz012 = (np.array([1, 0, 0, 0, 0, 0, 0, 1], dtype=complex)) / math.sqrt(2)
    ghz012_tau = three_tangle_pure(ghz012)

    la4_0 = (basis_vec("0001") + basis_vec("0110") + basis_vec("1000")) / math.sqrt(3)
    # Tracing out qubits 2,3 (1-indexed, i.e. keep 0,3) gives concurrence 2/3 (paper p. 4)
    la4_conc14 = wootters_concurrence(reduced_2qubit(la4_0, (0, 3)))

    # 3. Optimal SLOCC filter on a generic random state: make all local 1-qubit density matrices I/2
    rng = np.random.default_rng(123)
    psi = rng.normal(size=16) + 1j * rng.normal(size=16)
    psi /= np.linalg.norm(psi)
    eigs_before, _, _ = slocc_spectrum(psi)
    # Alternating local whitening (SL(2,C) filters): for qubit q, compute rho_q, apply rho_q^{-1/2}, renormalize
    t = psi.copy()
    filters = [np.eye(2, dtype=complex) for _ in range(4)]
    for _ in range(200):
        for q in range(4):
            t_full = t.reshape(2, 2, 2, 2)
            others = [i for i in range(4) if i != q]
            t_perm = t_full.transpose([q] + others).reshape(2, 8)
            rho_q = t_perm @ t_perm.conj().T
            ev, vec = np.linalg.eigh(rho_q)
            filt = (vec * (1.0 / np.sqrt(ev))) @ vec.conj().T
            det_f = max(1e-30, abs(np.linalg.det(filt)))
            filt_sl = filt / math.sqrt(det_f)
            filters[q] = filt_sl @ filters[q]
            order = [q] + others
            t = (filt_sl @ t_perm).reshape(2, 2, 2, 2).transpose(np.argsort(order)).reshape(16)
            t /= np.linalg.norm(t)
    eigs_after, _, _ = slocc_spectrum(t)
    max_rho_err = 0.0
    tf = t.reshape(2, 2, 2, 2)
    for q in range(4):
        others = [i for i in range(4) if i != q]
        tp = tf.transpose([q] + others).reshape(2, 8)
        rq = tp @ tp.conj().T
        max_rho_err = max(max_rho_err, float(np.max(np.abs(rq - 0.5 * np.eye(2)))))
    m2_before, m2_after = m_alpha(eigs_before, 2.0), m_alpha(eigs_after, 2.0)
    m1_before, m1_after = m_alpha(eigs_before, 1.0), m_alpha(eigs_after, 1.0)
    m4_before, m4_after = m_alpha(eigs_before, 4.0), m_alpha(eigs_after, 4.0)
    # Verify unitary invariance of the 3-tangle on a generic 3-qubit state
    rng_s = np.random.default_rng(77)
    g3 = rng_s.normal(size=8) + 1j * rng_s.normal(size=8)
    g3 /= np.linalg.norm(g3)
    tau_before = three_tangle_pure(g3)
    ops = []
    for _ in range(3):
        z = rng_s.normal(size=(2, 2)) + 1j * rng_s.normal(size=(2, 2))
        u, _ = np.linalg.qr(z)
        ops.append(u)
    U3 = np.kron(np.kron(ops[0], ops[1]), ops[2])
    tau_after = three_tangle_pure(U3 @ g3)
    slocc_ok = abs(tau_before - tau_after) < 1e-10
    product_filter = np.kron(np.kron(filters[0], filters[1]), np.kron(filters[2], filters[3]))
    unnormalized = product_filter @ psi
    filter_error = float(np.max(np.abs(t - unnormalized / np.linalg.norm(unnormalized))))
    # Undo the output normalization before comparing the SL(2,C) invariants.
    _, _, R_before = slocc_spectrum(psi)
    _, _, R_after = slocc_spectrum(t)
    A = R_before @ R_before.T
    B = (R_after @ R_after.T) * np.linalg.norm(unnormalized)**2
    filter_spectrum_error = float(max(abs(np.trace(np.linalg.matrix_power(A, k))
                                          - np.trace(np.linalg.matrix_power(B, k)))
                                      for k in range(1, 5)))
    metrics = dict(
        paper_reproduced=False,
        local_checks=dict(family_power_sums=all(r["power_sums_match"] for r in fam_rows),
                          ghz_tangle=abs(ghz012_tau - 1) <= 1e-10,
                          representative_concurrences=max(abs(w_conc - 0.5), abs(la4_conc14 - 2/3)) <= 1e-10,
                          filter_marginals=max_rho_err < 1e-8,
                          filter_power_sums=filter_spectrum_error <= 1e-10,
                          three_tangle_unitary_invariance=slocc_ok),
        pending=["Jordan blocks and representative orbit equivalence",
                 "Full entanglement monotone comparison and mixed-reduction three-tangle"],
        families=fam_rows,
        w4_state=dict(nonzero_slocc_eigs=w_nonzero, nilpotence_error=w_nilpotence_error, reduced_2qubit_concurrence=w_conc, paper_concurrence=0.5),
        ghz012_tangle=ghz012_tau,
        la4_a0_reduced_conc14=la4_conc14,
        generic_slocc_filter=dict(max_rho_I2_err=max_rho_err, filter_application_error=filter_error,
                                  max_filter_power_sum_error=filter_spectrum_error,
                                  three_tangle_before=tau_before, three_tangle_after=tau_after, M2_before=m2_before, M2_after=m2_after,
                                  M1_before=m1_before, M1_after=m1_after,
                                  M4_before=m4_before, M4_after=m4_after, three_tangle_unitary_invariant=slocc_ok),
        note="Family power sums compare characteristic polynomials. Raw eigensolver magnitudes retain numerical splitting at defective roots.",
    )
    output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2))
    with output.with_name("comparison.csv").open("w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=["section", "name", "val1", "val2", "val3"], lineterminator="\n")
        wr.writeheader()
        wr.writerows(rows)
    if plot:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.0))
        names = [r["family"] for r in fam_rows]
        vals = [r["M2"] for r in fam_rows]
        ax1.bar(range(len(names)), vals, color="#1f77b4")
        ax1.set_xticks(range(len(names)))
        ax1.set_xticklabels([n.replace("_", "\n") for n in names], fontsize=6.5)
        ax1.set(ylabel="M_2 = |sum a_i^2|", title="Local check: M₂ for nine canonical states")
        # Show before/after local spectra for the filtered generic state
        ax2.plot([0, 1], [m2_before, m2_after], "o-", label="M_2")
        ax2.plot([0, 1], [m1_before, m1_after], "s--", label="M_1")
        ax2.plot([0, 1], [m4_before, m4_after], "^-", label="M_4")
        ax2.set_xticks([0, 1]); ax2.set_xticklabels(["Before filter", "Locally stochastic G_abcd"])
        ax2.set(title="Optimal SLOCC filter on generic state")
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
