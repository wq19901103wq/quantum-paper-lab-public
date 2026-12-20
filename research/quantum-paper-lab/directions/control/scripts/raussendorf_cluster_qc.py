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
    min_rot_fid = min(rotation_fidelities)
    min_h_fid = min(hadamard_fidelities)
    metrics = dict(
        paper_reproduced=False,
        local_checks_passed=local_checks_passed,
        stabilizer_checks=stab_checks,
        min_rotation_fidelity=min_rot_fid,
        max_rotation_fidelity=max(rotation_fidelities),
        min_hadamard_fidelity=min_h_fid,
        max_hadamard_fidelity=max(hadamard_fidelities),
        gate_branches_checked=len(rotation_fidelities) + len(hadamard_fidelities),
        persistency_bell_fidelity=bell_fidelity,
        post_z_concurrence=concurrence,
        unchecked=["Procedure 3 pi/2 phase gate", "minimum local measurements for entanglement persistency"],
        note="Exact statevector checks of Eqs. (1)-(6), (25)-(31) and of the residual edge after Z_2=+1.",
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
