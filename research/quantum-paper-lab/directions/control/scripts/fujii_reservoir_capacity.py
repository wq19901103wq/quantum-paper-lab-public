"""Independent simulation of Fujii & Nakajima, arXiv:1602.08159v2, Fig. 5 left."""
import argparse
import json
from pathlib import Path

import numpy as np
from scipy.linalg import expm, lstsq

VIRTUAL_NODES = (1, 2, 5, 10, 25, 50)
DELAYS = {"STM": [*range(51), 500], "PC": [*range(1, 11), 500]}
SEED = 160208159
RCOND = 1e-15
SPLIT = 3000
BASIS = np.arange(32)
P_ZERO = ((BASIS[:, None] & (1 << np.arange(4, -1, -1))) == 0).astype(float)


def hamiltonian(rng, count_both_orders, coupling_scale=1.):
    matrix = np.diag(0.5 * (2 * P_ZERO - 1).sum(axis=1))
    couplings = []
    for i in range(5):
        for j in range(i + 1, 5):
            coupling = coupling_scale * rng.uniform(-0.5, 0.5)
            couplings.append(coupling)
            strength = 2 * coupling if count_both_orders else coupling
            matrix[BASIS, BASIS ^ (1 << (4-i)) ^ (1 << (4-j))] += strength
    return matrix, couplings


def features(matrix, bits, discard, left_endpoints, tau=1., nodes=50):
    """Propagate the four retained spins and evaluate five nonprojective readouts."""
    energies, vectors = np.linalg.eigh(matrix)
    times = tau * np.arange(1, nodes + 1) / nodes
    evolutions = (vectors * np.exp(-1j * times[:, None, None] * energies)) @ vectors.T
    kraus = evolutions[-1].reshape(2, 16, 2, 16).transpose(2, 0, 1, 3).copy()
    if left_endpoints:
        evolutions = np.concatenate((np.eye(32)[None], evolutions[:-1]))
    state = np.zeros((16, 16), complex)
    state[0, 0] = 1
    history = np.empty((len(bits) - discard, 16, 16), complex)
    for k, bit in enumerate(bits):
        if k >= discard:
            history[k-discard] = state
        operators = kraus[bit]
        state = (operators @ state @ operators.conj().transpose(0, 2, 1)).sum(axis=0)

    traces = history.trace(axis1=1, axis2=2)
    trace_error = float(np.max(np.abs(traces - 1)))
    if trace_error > 1e-9:
        raise ArithmeticError(f"Density matrix trace drift: {trace_error}")
    observed = np.empty((len(history), nodes, 5))
    for bit in (0, 1):
        block = evolutions[:, :, 16*bit:16*(bit+1)]
        operators = block.conj().transpose(0, 2, 1)[:, None] @ (
            P_ZERO.T[None, :, :, None] * block[:, None])
        mask = bits[discard:] == bit
        values = history[mask].reshape(-1, 256) @ operators.swapaxes(-1, -2).reshape(nodes * 5, 256).T
        observed[mask] = values.real.reshape(-1, nodes, 5)
    return observed, trace_error


def direct_check(matrix, left_endpoints, tau=1., nodes=50):
    bits = np.array([0, 1, 1, 0, 1, 0, 0, 1])
    fast, _ = features(matrix, bits, 0, left_endpoints, tau, nodes)
    unitary = expm(-1j * matrix * (tau / nodes))
    full = np.zeros((32, 32), complex)
    full[0, 0] = 1
    error = 0.
    for k, bit in enumerate(bits):
        memory = full.reshape(2, 16, 2, 16).trace(axis1=0, axis2=2)
        full = np.kron(np.diag([1-bit, bit]), memory)
        for v in range(nodes):
            before = full
            full = unitary @ full @ unitary.conj().T
            sample = before if left_endpoints else full
            observed = sample.diagonal().real @ P_ZERO
            error = max(error, float(np.max(np.abs(fast[k, v] - observed))))
    if error > 1e-11:
        raise ArithmeticError(f"Full-state readout disagrees: {error}")
    return error


def targets(bits, delays=DELAYS):
    times = np.arange(1000, len(bits))
    prefix = np.concatenate(([0], np.bitwise_xor.accumulate(bits)))
    delayed = bits[times[:, None] - delays["STM"]]
    parity = prefix[times[:, None] + 1] ^ prefix[times[:, None] - delays["PC"]]
    if not np.array_equal(parity[:, delays["PC"].index(1)], bits[times] ^ bits[times-1]):
        raise ArithmeticError("Parity target delay misaligned")
    return np.column_stack([delayed, parity]).astype(float)


def test_r2(features_2d, target):
    design = np.column_stack([np.ones(len(target)), features_2d])
    weights, _, rank, _ = lstsq(design[:SPLIT], target[:SPLIT], cond=RCOND, lapack_driver="gelsd")
    predicted = design[SPLIT:] @ weights
    predicted -= predicted.mean(axis=0)
    expected = target[SPLIT:] - target[SPLIT:].mean(axis=0)
    norm = (predicted**2).sum(axis=0) * (expected**2).sum(axis=0)
    r2 = np.divide((predicted * expected).sum(axis=0)**2, norm, out=np.zeros_like(norm), where=norm > 0)
    return r2, int(rank)


def capacities(features_2d, target):
    r2, rank = test_r2(features_2d, target)
    row = {"rank": rank, "delay500_r2": {}}
    for task, values in zip(DELAYS, np.split(r2, [len(DELAYS["STM"])])):
        row[task] = (values[:-1] - values[-1]).tolist()
        row["delay500_r2"][task] = float(values[-1])
    return row


def simulate(number, left_endpoints, count_both_orders):
    trials = []
    for index in range(number):
        coupling_seed, input_seed = np.random.SeedSequence([SEED, index]).spawn(2)
        matrix, couplings = hamiltonian(np.random.default_rng(coupling_seed), count_both_orders)
        bits = np.random.default_rng(input_seed).integers(2, size=5000, dtype=np.int64)
        if index == 0:
            direct_error = direct_check(matrix, left_endpoints)
        readings, trace_error = features(matrix, bits, 1000, left_endpoints)
        output = targets(bits)
        scores = {"LR": capacities(bits[1000:, None], output)}
        for v in VIRTUAL_NODES:
            stride = 50 // v
            first = 0 if left_endpoints else stride - 1
            selected = readings[:, first::stride].reshape(len(output), 5*v)
            scores[f"V{v}"] = capacities(selected, output)
        trials.append({"index": index, "couplings": couplings, "max_trace_error": trace_error, "scores": scores})
        print(f"trial {index + 1}/{number}", flush=True)
    return {"base_seed": SEED, "seed_rule": "SeedSequence([base_seed, index]).spawn(2): couplings, then input",
            "sample_times": "v/V, v=0..V-1" if left_endpoints else "v/V, v=1..V",
            "coupling_sum": "i != j, Jji = Jij" if count_both_orders else "i < j",
            "rcond": RCOND, "delays": {k: v[:-1] for k, v in DELAYS.items()},
            "bias_reference_delay": 500, "washout_train_test": [1000, 3000, 1000],
            "full_density_max_abs_error": direct_error, "trials": trials}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--trials", type=int, choices=range(1, 21), default=20)
    parser.add_argument("--left-endpoints", action="store_true", help="Sample at the start of each subinterval")
    parser.add_argument("--count-both-orders", action="store_true", help="Sum each symmetric spin pair twice")
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    result = simulate(args.trials, args.left_endpoints, args.count_both_orders)
    args.output.write_text(json.dumps(result, allow_nan=False, indent=2) + "\n")
