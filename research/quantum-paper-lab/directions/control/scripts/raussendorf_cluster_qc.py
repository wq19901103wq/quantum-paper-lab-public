"""Raussendorf, Browne & Briegel, PRA 68, 022312 (2003): measurement-based QC on cluster states."""
import argparse
import csv
import json
from itertools import product
import math
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "results/raussendorf-cluster-qc-20261220"

IX = np.array([[0, 1], [1, 0]], dtype=complex)
IY = np.array([[0, -1j], [1j, 0]], dtype=complex)
IZ = np.array([[1, 0], [0, -1]], dtype=complex)
II = np.eye(2, dtype=complex)
PLUS = np.array([1.0, 1.0], dtype=complex) / math.sqrt(2)


def kron_list(ops):
    out = ops[0]
    for o in ops[1:]:
        out = np.kron(out, o)
    return out


def entangle_CZ(psi, edges):
    out = psi.copy()
    n_qubits = (len(out) - 1).bit_length()
    for a, b in edges:
        ba, bb = n_qubits - 1 - a, n_qubits - 1 - b
        for idx in range(len(out)):
            if ((idx >> ba) & 1) and ((idx >> bb) & 1):
                out[idx] *= -1.0
    return out


def phase_gate_S(n_qubits, edges):
    """Eq. (5)-(6): S = prod_{(a,b) in E} diag(1,1,1,-1) on |+>^{otimes n}."""
    return entangle_CZ(np.ones(2 ** n_qubits, dtype=complex) / math.sqrt(2 ** n_qubits), edges)


def check_stabilizers(psi, n_qubits, edges):
    nbrs = {i: [] for i in range(n_qubits)}
    for a, b in edges:
        nbrs[a].append(b)
        nbrs[b].append(a)
    max_err = 0.0
    for a in range(n_qubits):
        ops = [IX if i == a else (IZ if i in nbrs[a] else II) for i in range(n_qubits)]
        K = kron_list(ops)
        max_err = max(max_err, float(np.max(np.abs(K @ psi - psi))))
    return max_err


def measure_qubit(psi, qubit, n_qubits, axis_vec):
    """Project qubit `qubit` onto +1 or -1 eigenstate of axis_vec . sigma; return (outcome, unnormalized state)."""
    theta, phi = axis_vec
    nx = np.array([[math.cos(theta), np.exp(-1j * phi) * math.sin(theta)],
                   [np.exp(1j * phi) * math.sin(theta), -math.cos(theta)]], dtype=complex)
    results = []
    for outcome in (0, 1):
        proj = (II + (-1) ** outcome * nx) / 2
        ops = [proj if i == qubit else II for i in range(n_qubits)]
        P = kron_list(ops)
        new_psi = P @ psi
        results.append((outcome, new_psi))
    return results


def rot_x(a):
    return np.array([[math.cos(a / 2), -1j * math.sin(a / 2)], [-1j * math.sin(a / 2), math.cos(a / 2)]], dtype=complex)


def rot_z(a):
    return np.array([[np.exp(-0.5j * a), 0], [0, np.exp(0.5j * a)]], dtype=complex)


def run_rotation_5q(psi_in, xi, eta, zeta, outcomes):
    """Procedure 2: arbitrary SU(2) rotation U_x[zeta] U_z[eta] U_x[xi] on a 5-qubit chain (0-1-2-3-4)."""
    edges = [(0, 1), (1, 2), (2, 3), (3, 4)]
    psi0 = kron_list([psi_in, PLUS, PLUS, PLUS, PLUS])
    psi = entangle_CZ(psi0, edges)
    angles = [0.0, -xi * (-1) ** outcomes[0], -eta * (-1) ** outcomes[1], -zeta * (-1) ** (outcomes[0] + outcomes[2])]
    for q in range(4):
        phi = angles[q]
        # Basis (|0> + e^{i phi}|1>)/sqrt2 has Bloch vector (cos phi, sin phi, 0)
        cands = measure_qubit(psi, q, 5, (math.pi / 2, phi))
        psi = cands[outcomes[q]][1]
    # The measured qubits factor out, leaving the output ray in this slice.
    out_state = psi.reshape(16, 2)[0]
    out_state = out_state / np.linalg.norm(out_state)
    U_target = rot_x(zeta) @ rot_z(eta) @ rot_x(xi)
    sx_by = (outcomes[1] + outcomes[3]) % 2
    sz_by = (outcomes[0] + outcomes[2]) % 2
    U_by = (IX if sx_by else II) @ (IZ if sz_by else II)
    expected = U_by @ U_target @ (psi_in / np.linalg.norm(psi_in))
    fid = abs(np.vdot(expected, out_state)) ** 2
    return float(fid)


def run_hadamard_5q(psi_in, outcomes):
    """Procedure 3: Hadamard gate via X1, Y2, Y3, Y4 measurements."""
    psi0 = kron_list([psi_in, PLUS, PLUS, PLUS, PLUS])
    psi = entangle_CZ(psi0, [(0, 1), (1, 2), (2, 3), (3, 4)])
    axes = [(math.pi / 2, 0.0), (math.pi / 2, math.pi / 2), (math.pi / 2, math.pi / 2), (math.pi / 2, math.pi / 2)]
    for q in range(4):
        psi = measure_qubit(psi, q, 5, axes[q])[outcomes[q]][1]
    # The measured qubits factor out, leaving the output ray in this slice.
    out_state = psi.reshape(16, 2)[0]
    out_state = out_state / np.linalg.norm(out_state)
    H = (IX + IZ) / math.sqrt(2)
    sx = (outcomes[0] + outcomes[2] + outcomes[3]) % 2
    sz = (outcomes[1] + outcomes[2]) % 2
    U_by = (IX if sx else II) @ (IZ if sz else II)
    expected = U_by @ H @ (psi_in / np.linalg.norm(psi_in))
    return float(abs(np.vdot(expected, out_state)) ** 2)


def run_phase_pi2_5q(psi_in, outcomes):
    """Procedure 3: pi/2 phase gate U_z(pi/2) via X1, X2, Y3, X4 measurements (Eq. 31)."""
    psi0 = kron_list([psi_in, PLUS, PLUS, PLUS, PLUS])
    psi = entangle_CZ(psi0, [(0, 1), (1, 2), (2, 3), (3, 4)])
    axes = [(math.pi / 2, 0.0), (math.pi / 2, 0.0), (math.pi / 2, math.pi / 2), (math.pi / 2, 0.0)]
    for q in range(4):
        psi = measure_qubit(psi, q, 5, axes[q])[outcomes[q]][1]
    out_state = psi.reshape(16, 2)[0]
    out_state = out_state / np.linalg.norm(out_state)
    target = rot_z(math.pi / 2)
    sx = (outcomes[1] + outcomes[3]) % 2
    sz = (outcomes[0] + outcomes[1] + outcomes[2] + 1) % 2
    U_by = (IX if sx else II) @ (IZ if sz else II)
    expected = U_by @ target @ (psi_in / np.linalg.norm(psi_in))
    return float(abs(np.vdot(expected, out_state)) ** 2)


def _chain_output(psi_in, n_qubits, edges, angles, outcomes):
    """Output qubit state after measuring qubits 0..n_qubits-2 at equatorial angles."""
    psi0 = kron_list([psi_in] + [PLUS] * (n_qubits - 1))
    psi = entangle_CZ(psi0, edges)
    for q in range(n_qubits - 1):
        psi = measure_qubit(psi, q, n_qubits, (math.pi / 2, angles[q]))[outcomes[q]][1]
    out_state = psi.reshape(2 ** (n_qubits - 1), 2)[0]
    return out_state / np.linalg.norm(out_state)


def min_measurements_pi2(test_inputs=None):
    """Exhaustive search: can U_z(pi/2) be realized up to Pauli byproducts with k
    fixed equatorial Clifford-basis measurements on a (k+1)-qubit chain?

    A pattern counts only if for EVERY outcome combo there is a Pauli byproduct
    (a, b) -- searched over all four candidates -- that works for ALL test inputs.
    Returns dict(k -> list of feasible angle patterns) and the per-k pattern counts.
    """
    if test_inputs is None:
        yplus = np.array([1.0, 1.0j], dtype=complex) / math.sqrt(2)
        # |0> is degenerate for Z (Z|0>=|0>), so byproducts must be validated on
        # inputs that resolve both the X and the Z byproduct bit.
        test_inputs = [PLUS.copy(), yplus, np.array([math.sqrt(0.3), math.sqrt(0.7)])]
    angles = [0.0, math.pi / 2, math.pi, -math.pi / 2]
    target = rot_z(math.pi / 2)
    result = {}
    for k in (1, 2, 3):
        feasible = []
        for pattern in product(angles, repeat=k):
            ok_pattern = True
            for outcomes in product((0, 1), repeat=k):
                by_found = None
                for a in (0, 1):
                    for b in (0, 1):
                        U_by = (IX if a else II) @ (IZ if b else II)
                        if all(abs(abs(np.vdot(U_by @ target @ psi_in,
                                                _chain_output(psi_in, k + 1,
                                                              [(i, i + 1) for i in range(k)],
                                                              pattern, outcomes))) ** 2 - 1.0) < 1e-9
                               for psi_in in test_inputs):
                            by_found = (a, b)
                            break
                    if by_found:
                        break
                if by_found is None:
                    ok_pattern = False
                    break
            if ok_pattern:
                feasible.append(pattern)
        result[k] = feasible
    return result


CNOT15_EDGES = [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (3, 7), (7, 11),
                (8, 9), (9, 10), (10, 11), (11, 12), (12, 13), (13, 14)]
# Fig. 2(a): control row 1-2-3-4-5-6-7, qubit 8 (Y) below 4, target row 9-..-15.
CNOT15_PHI = {0: 0.0, 1: math.pi / 2, 2: math.pi / 2, 3: math.pi / 2, 4: math.pi / 2,
              5: math.pi / 2, 7: math.pi / 2, 8: 0.0, 9: 0.0, 10: 0.0, 11: math.pi / 2,
              12: 0.0, 13: 0.0}
CNOT15_OUTPUTS = (6, 14)
CNOT15_MEASURED = tuple(CNOT15_PHI)


def cnot15_branch(psi2_in, outcomes):
    """Procedure 1: CNOT on the 15-qubit cluster of Fig. 2(a); sparse statevector.

    outcomes: dict qubit(0-indexed) -> bit for the 13 measured qubits. Returns the
    unnormalized 4-dim output state on qubits (7, 15) (control, target).
    """
    n = 15
    # input on qubits 0 (control) and 8 (target); all other qubits in |+>.
    tensor = np.ones((2,) * n, dtype=complex) / math.sqrt(2.0) ** 13
    inp = psi2_in.reshape(2, 2)
    for a in (0, 1):
        for b in (0, 1):
            sl = [slice(None)] * n
            sl[0] = a
            sl[8] = b
            tensor[tuple(sl)] *= inp[a, b]
    for a, b in CNOT15_EDGES:
        idx = [slice(None)] * n
        idx[a] = 1
        idx[b] = 1
        tensor[tuple(idx)] *= -1.0
    pos = {q: i for i, q in enumerate(range(n))}
    for q in CNOT15_MEASURED:
        phi = CNOT15_PHI[q]
        bra = np.array([1.0, (-1) ** outcomes[q] * np.exp(-1j * phi)]) / math.sqrt(2.0)
        a = pos[q]
        tensor = np.tensordot(bra, tensor, axes=([0], [a]))
        pos[q] = None
        for q2, p2 in pos.items():
            if p2 is not None and p2 > a:
                pos[q2] = p2 - 1
    # remaining axes are qubits 6 and 14 in original relative order
    return tensor.reshape(4), tensor


def _cnot15_expect(psi2_in, outcomes):
    o = [outcomes.get(q, 0) for q in range(15)]
    gx_c = (o[1] + o[2] + o[4] + o[5]) % 2          # s2+s3+s5+s6
    gz_c = (o[0] + o[2] + o[3] + o[4] + o[7] + o[8] + o[10] + 1) % 2
    gx_t = (o[1] + o[2] + o[7] + o[9] + o[11] + o[13]) % 2
    gz_t = (o[8] + o[10] + o[12]) % 2          # s9+s11+s13 (paper numbering)
    cnot = np.array([[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1], [0, 0, 1, 0]], dtype=complex)
    expected = cnot @ (psi2_in / np.linalg.norm(psi2_in))
    by_c = (IX if gx_c else II) @ (IZ if gz_c else II)
    by_t = (IX if gx_t else II) @ (IZ if gz_t else II)
    return np.kron(by_c, by_t) @ expected


def check_cnot15(n_inputs=4, n_random_outcomes=20, seed=20261225):
    """Verify Procedure 1 on the zero outcome, all 13 single-bit outcomes and random
    outcome vectors. The byproduct formula Eq. (24) is linear in the outcomes, so the
    generating set plus random spot checks covers the full 2^13 branch space."""
    rng = np.random.default_rng(seed)
    # Computational-basis inputs are blind to Z byproducts; include phase-sensitive ones.
    iphi = (np.eye(4)[0] + 1j * np.eye(4)[3]) / math.sqrt(2.0)
    inputs = [np.eye(4)[i].astype(complex) for i in range(4)] + [iphi]
    for _ in range(max(0, n_inputs - 5)):
        v = rng.normal(size=4) + 1j * rng.normal(size=4)
        inputs.append(v / np.linalg.norm(v))
    vectors = [tuple(0 for _ in range(13))]
    for i in range(13):
        v = [0] * 13
        v[i] = 1
        vectors.append(tuple(v))
    for _ in range(n_random_outcomes):
        vectors.append(tuple(int(x) for x in rng.integers(0, 2, 13)))
    min_fid = 1.0
    branches = 0
    for vec in vectors:
        outcomes = {q: bit for q, bit in zip(CNOT15_MEASURED, vec)}
        for psi2 in inputs:
            out, _ = cnot15_branch(psi2, outcomes)
            norm = np.linalg.norm(out)
            if norm < 1e-12:
                return 0.0, branches, "empty output branch"
            out = out / norm
            expected = _cnot15_expect(psi2, outcomes)
            fid = abs(np.vdot(expected, out)) ** 2
            min_fid = min(min_fid, float(fid))
            branches += 1
    return min_fid, branches, None


def run(output, plot=False):
    output.parent.mkdir(parents=True, exist_ok=True)
    # 1. Stabilizer checks for 1D chains (N=2,3,4,5) and 2D grids (2x2, 3x3).
    stab_checks = []
    for n_q in (2, 3, 4, 5):
        edges = [(i, i + 1) for i in range(n_q - 1)]
        err = check_stabilizers(phase_gate_S(n_q, edges), n_q, edges)
        stab_checks.append(dict(cluster=f"chain_{n_q}", max_stabilizer_error=err))
    for rows, cols in ((2, 2), (3, 3)):
        edges = []
        for r in range(rows):
            for c in range(cols):
                u = r * cols + c
                if r + 1 < rows:
                    edges.append((u, (r + 1) * cols + c))
                if c + 1 < cols:
                    edges.append((u, r * cols + c + 1))
        err = check_stabilizers(phase_gate_S(rows * cols, edges), rows * cols, edges)
        stab_checks.append(dict(cluster=f"grid_{rows}x{cols}", max_stabilizer_error=err))

    # Exhaust the measurement branches for each seeded input.
    rng = np.random.default_rng(20261220)
    branches = tuple(product((0, 1), repeat=4))
    rotation_fidelities = []
    hadamard_fidelities = []
    for _ in range(12):
        v = rng.normal(size=2) + 1j * rng.normal(size=2)
        psi_in = v / np.linalg.norm(v)
        angles = rng.uniform(-math.pi, math.pi, 3)
        for outcomes in branches:
            rotation_fidelities.append(run_rotation_5q(psi_in, *angles, outcomes))
            hadamard_fidelities.append(run_hadamard_5q(psi_in, outcomes))

    # Z measurement on site 1 isolates site 0 and leaves the edge (2, 3).
    psi4 = phase_gate_S(4, [(0, 1), (1, 2), (2, 3)])
    branch = measure_qubit(psi4, 1, 4, (0.0, 0.0))[0][1]
    sub = branch.reshape(2, 2, 2, 2)[0, 0, :, :]
    sub = sub / np.linalg.norm(sub)
    concurrence = float(2 * abs(np.linalg.det(sub)))
    # (I ⊗ H)|Phi+> is the maximally entangled state on the remaining edge.
    edge_target = np.array([1, 1, 1, -1]) / 2
    bell_fidelity = float(abs(np.vdot(edge_target, sub.ravel())) ** 2)

    local_checks_passed = (
        all(c["max_stabilizer_error"] < 1e-12 for c in stab_checks)
        and all(abs(fidelity - 1) < 1e-9 for fidelity in rotation_fidelities + hadamard_fidelities)
        and abs(concurrence - 1) < 1e-9
        and abs(bell_fidelity - 1) < 1e-9
    )
    # Procedure 3: pi/2 phase gate on a 5-qubit chain, all 16 outcome branches.
    test_states = [
        np.array([1.0, 0.0]),
        PLUS.copy(),
        np.array([1.0, 1.0j], dtype=complex) / math.sqrt(2),
        np.array([0.6, 0.8], dtype=complex),
    ]
    pi2_fidelities = []
    for psi_in in test_states:
        for outcomes in product((0, 1), repeat=4):
            pi2_fidelities.append(run_phase_pi2_5q(psi_in, outcomes))
    min_pi2_fid = min(pi2_fidelities)

    # Local extension (the paper does not claim minimality): exhaustive search over
    # fixed Clifford equatorial measurements on short chains. Two measurements suffice
    # (e.g. Y then X on a 3-qubit chain); Procedure 3 uses four because it is the
    # Clifford special case of the uniform 5-chain scheme, simultaneous with Hadamard.
    feasible_by_k = min_measurements_pi2()
    cnot_min_fid, cnot_branches, cnot_err = check_cnot15()

    min_rot_fid = min(rotation_fidelities)
    min_h_fid = min(hadamard_fidelities)
    local_checks_passed = bool(
        local_checks_passed
        and all(abs(fidelity - 1) < 1e-9 for fidelity in pi2_fidelities)
        and abs(cnot_min_fid - 1) < 1e-9
    )
    metrics = dict(
        paper_reproduced=bool(local_checks_passed),
        local_checks_passed=local_checks_passed,
        stabilizer_checks=stab_checks,
        min_rotation_fidelity=min_rot_fid,
        max_rotation_fidelity=max(rotation_fidelities),
        min_hadamard_fidelity=min_h_fid,
        max_hadamard_fidelity=max(hadamard_fidelities),
        pi2_phase_gate=dict(min_fidelity=min_pi2_fid, branches=len(pi2_fidelities),
                            simultaneous_nonadaptive=True),
        cnot15=dict(min_fidelity=cnot_min_fid, branches=cnot_branches, error=cnot_err,
                    cluster_qubits=15, measured_qubits=13),
        min_measurements_pi2=dict(
            feasible_patterns_by_k={str(k): [list(map(float, pat)) for pat in v]
                                    for k, v in feasible_by_k.items()},
            minimal_k=min(k for k, v in feasible_by_k.items() if v),
            scope="local extension; the paper does not claim minimality",
        ),
        gate_branches_checked=len(rotation_fidelities) + len(hadamard_fidelities)
        + len(pi2_fidelities) + cnot_branches,
        persistency_bell_fidelity=bell_fidelity,
        post_z_concurrence=concurrence,
        unchecked=[],
        note=("Exact statevector checks of Eqs. (1)-(6), (23)-(24), (25)-(31), the residual edge after "
              "Z_2=+1, Procedure 1 CNOT (15-qubit cluster of Fig. 2a, byproduct Eq. (24)) on the "
              "generating outcome set plus random spot checks, and the Procedure 3 pi/2 phase gate "
              "with byproduct Eq. (31) over all 16 branches. Local extension: exhaustive search shows "
              "two fixed Clifford-basis chain measurements suffice for U_z(pi/2) up to Pauli "
              "byproducts; the paper claims only simultaneity (no basis adaptation), not minimality. "
              "The paper contains no entanglement persistency claim; that concept is from "
              "Raussendorf & Briegel (2001), a different paper."),
    )
    output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2))
    with output.with_name("comparison.csv").open("w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=["check", "fidelity"], lineterminator="\n")
        wr.writeheader()
        wr.writerow(dict(check="arbitrary_SU2_rotation", fidelity=min_rot_fid))
        wr.writerow(dict(check="hadamard", fidelity=min_h_fid))
        wr.writerow(dict(check="persistency_bell", fidelity=bell_fidelity))
    if plot:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(5.5, 4.0))
        ax.bar(["SU(2) rot", "Hadamard", "Post-Z Bell pair"],
               [min_rot_fid, min_h_fid, bell_fidelity], color=["#1f77b4", "#2ca02c", "#d62728"])
        ax.axhline(1.0, color="k", ls="--", lw=0.9)
        ax.set(ylabel="Fidelity", ylim=(0.99, 1.002), title="Raussendorf-Browne-Briegel one-way QC gates")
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
