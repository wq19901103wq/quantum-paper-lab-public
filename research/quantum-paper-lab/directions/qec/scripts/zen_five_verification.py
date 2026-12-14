"""Replay the five-qubit negative logical-X state in Zen et al., Fig. 6."""
import argparse
import json
from pathlib import Path

import numpy as np
import stim

from zen_steane_verification import SHOTS, compare, paper_value
from zen_surface17 import joint_probabilities
from zen_table1 import possible_faults, signature

REF = Path(__file__).resolve().parents[1] / "references"


def observables(ops, words, logical="XXXXX"):
    circuit = sum(ops, stim.Circuit())
    size = circuit.num_qubits
    checks = [stim.PauliString(word + "I" * (size - 5)) for word in words + [logical]]
    for q in range(5, size):
        check = stim.PauliString(size)
        check[q] = "Z"
        checks.append(check)
    ideal = stim.TableauSimulator()
    ideal.do(circuit)
    signs = [ideal.peek_observable_expectation(check) for check in checks]
    if signs != [1] * 4 + [-1] + [1] * (size - 5):
        raise ValueError(f"Unexpected ideal stabilizer, logical {logical} or flag: {signs}")
    return checks, signs


def logical_recovery(checks):
    recovery = {0: 0}
    for q in range(5):
        for error in possible_faults(len(checks[0]), [q]):
            flips = signature(error, checks[:5])
            syndrome = sum(int(v) << j for j, v in enumerate(flips[:4]))
            if syndrome in recovery:
                raise ValueError("Ambiguous single-qubit recovery")
            recovery[syndrome] = int(flips[4])
    return np.array([recovery[s] for s in range(16)])


def sample(ops, p, checks, recovery, seed):
    circuit = stim.Circuit()
    for op in ops:
        sites = [target.value for target in op[0].targets_copy()]
        circuit += op
        circuit.append(f"DEPOLARIZE{len(sites)}", sites, p)
    for check in checks:
        factors = []
        for q in check.pauli_indices():
            if factors:
                factors.append(stim.target_combiner())
            factors.append(stim.target_pauli(q, check[q]))
        circuit.append("MPP", factors)
    sampler = circuit.compile_sampler(seed=seed)
    counts = np.zeros(32, dtype=np.int64)
    for _ in range(SHOTS // 100_000):
        packed = sampler.sample(100_000, bit_packed=True)
        accepted = (packed[:, 0] & 224) == 0
        if packed.shape[1] > 1:
            accepted &= packed[:, 1] == 0
        # The target has logical eigenvalue -1, so raw bit 0 signals a flip.
        frames = (packed[accepted, 0] & 31) ^ 16
        counts += np.bincount(frames, minlength=32)
    failed = counts[np.arange(16) + 16 * (1 - recovery)].sum()
    return dict(seed=seed, shots=SHOTS, accepted=int(counts.sum()), failed=int(failed))


def run():
    ref = json.loads((REF / "zen-fig6-five.json").read_text())
    words = json.loads((REF / "zen-table1.json").read_text())["code_generators"]["Perfect"]
    grid = np.r_[np.logspace(-3, -.5, 20), 1e-6, 1e-5]
    result = {}
    for m, (name, suffix) in enumerate(ref["verification"].items()):
        ops = [stim.Circuit(g) for g in ref["encoding"] + suffix]
        checks, signs = observables(ops, words)
        recovery = logical_recovery(checks)
        frames = joint_probabilities(ops, checks, grid)
        kept = frames[:, :32]
        acceptance = kept.sum(axis=1) if suffix else np.ones_like(grid)
        rate = kept[:, np.arange(16) + 16 * (1 - recovery)].sum(axis=1) / acceptance
        rows = []
        for i, p in enumerate(grid[:-2]):
            a, q = acceptance[i], rate[i]
            mc = sample(ops, p, checks, recovery, 20261211660 + 20*m + i)
            a_obs, q_obs = mc["accepted"]/SHOTS, mc["failed"]/mc["accepted"]
            se_a = np.sqrt(a*(1-a)/SHOTS)
            se_q = np.sqrt(q*(1-q)/(a*SHOTS))
            mc.update(acceptance=a_obs, conditional_error=q_obs,
                      acceptance_z=(a_obs-a)/se_a if suffix else 0.,
                      conditional_error_z=(q_obs-q)/np.sqrt(q*(1-q)/mc["accepted"]))
            row = dict(p=p, monte_carlo=mc)
            panel = ref["panels"]["6d"]
            if panel["marker_center_y_px"][name][i] is None:
                row["conditional_error"] = dict(exact=q, paper=None, delta=None, passed=None)
            else:
                row["conditional_error"] = compare(q, paper_value(panel, name, i),
                                                   (q/10**.06-4*se_q, q*10**.06+4*se_q))
            if suffix:
                panel = ref["panels"]["6c"]
                tolerance = 3/(panel["y_ticks_px_value"][-1][0]-panel["y_ticks_px_value"][0][0]) + 4*se_a
                row["acceptance"] = compare(a, paper_value(panel, name, i), (a-tolerance, a+tolerance))
            rows.append(row)
        order = np.log10(rate[-1]/rate[-2])
        expected = 2 if suffix else 1
        result[name] = dict(noiseless_expectations=signs, two_qubit_gates=sum(
            op[0].name in ("CX", "CZ") for op in ops), flags=len(checks)-5,
            logical_flip_by_syndrome=recovery.tolist(), low_noise_order=order,
            order_passed=bool(abs(order-expected)<=.05), low_noise=[
                dict(p=p, acceptance=a, conditional_error=q)
                for p,a,q in zip(grid[-2:], acceptance[-2:], rate[-2:])], points=rows)
        print(f"{name}: {len(rows)*SHOTS:,} trajectories", flush=True)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.write_text(json.dumps(run(), indent=2, allow_nan=False) + "\n")
