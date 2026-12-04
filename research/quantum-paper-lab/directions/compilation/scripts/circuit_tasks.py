"""Small circuit tasks and shared numerical metrics for compiler comparisons.

The four generators are local examples inspired by arXiv:2601.21629 §3.4;
they are not the authors' unpublished circuit generator or dataset.
"""
import numpy as np
from scipy.stats import unitary_group
from pytket import Circuit, OpType
from pytket.circuit import Unitary2qBox
from pytket.passes import DecomposeBoxes

FAMILIES = ("random_su4", "iqp", "clifford_su4", "ordered_clifford_su4")


def unitary_error(initial, output):
    """Return max entrywise error after aligning global phase of square matrices.

    An orthogonal overlap uses phase 1, so a genuinely different circuit returns
    a finite error instead of a division by zero. Matrices are never modified.
    """
    overlap = np.vdot(initial, output)
    phase = overlap / abs(overlap) if abs(overlap) > 1e-15 else 1.0
    return float(np.max(np.abs(output - phase * initial)))


def two_qubit_count(circuit):
    """Count ZZPhase gates in a circuit already rebased to the native gateset."""
    return circuit.n_gates_of_type(OpType.ZZPhase)


def make_circuit(family, n_qubits, seed, blocks=4):
    """Generate an unmeasured unitary circuit using one independent RNG seed.

    SU4 blocks use Haar U(4), whose global phase is immaterial. Clifford blocks
    contain random H/S/CX gates. Ordered blocks insert C followed by C† between
    random two-qubit blocks, deliberately providing removable structure.
    IQP uses H layers around commuting diagonal rotations, with inverse pairs.
    Angles use pytket's half-turn units. The returned circuit contains no boxes.
    """
    rng = np.random.default_rng(seed)
    circuit = Circuit(n_qubits)
    if family == "iqp":
        for q in range(n_qubits):
            circuit.H(q)
        for _ in range(blocks):
            a, b = map(int, rng.choice(n_qubits, 2, replace=False))
            theta = float(rng.uniform(-1, 1))
            circuit.ZZPhase(theta, a, b).Rz(float(rng.random()), b)
            circuit.ZZPhase(-theta, a, b)
            circuit.ZZPhase(float(rng.random()), a, b)
        for q in range(n_qubits):
            circuit.H(q)
    else:
        if family not in FAMILIES:
            raise ValueError(f"Unknown circuit family: {family}")
        for _ in range(blocks):
            a, b = map(int, rng.choice(n_qubits, 2, replace=False))
            circuit.add_unitary2qbox(Unitary2qBox(unitary_group.rvs(4, random_state=rng)), a, b)
            if family != "random_su4":
                clifford = Circuit(n_qubits)
                for _ in range(4):
                    x, y = map(int, rng.choice(n_qubits, 2, replace=False))
                    clifford.H(x).S(y).CX(x, y)
                circuit.append(clifford)
                if family == "ordered_clifford_su4":
                    circuit.append(clifford.dagger())
    DecomposeBoxes().apply(circuit)
    return circuit


def make_dataset(rebase, counts):
    """Return deterministic split records, preserving rebased circuit dictionaries.

    counts maps train/validation/test/ood to counts divisible by four. Seeds
    occupy disjoint ranges; OOD changes both width (5–6) and blocks (6 vs 4).
    Each input is compared with its rebased version before it enters the set.
    """
    records = []
    for split_index, (split, count) in enumerate(counts.items()):
        if count < 4 or count % 4:
            raise ValueError("Each split needs a positive multiple of four circuits")
        for index in range(count):
            family = FAMILIES[index % 4]
            # Width alternates within each family, not with the family index.
            width = (5 if split == "ood" else 3) + (index // 4) % 2
            seed = 200_000 * (split_index + 1) + index
            original = make_circuit(family, width, seed, 6 if split == "ood" else 4)
            native = rebase.apply(original)
            error = unitary_error(original.get_unitary(), native.get_unitary())
            if error > 1e-8:
                raise RuntimeError(f"Input rebase changed the unitary: {split}/{index}: {error}")
            records.append(dict(id=f"{split}-{index:03d}", split=split, family=family,
                                seed=seed, n_qubits=width, input_rebase_error=error,
                                circuit=native.to_dict()))
    return records
