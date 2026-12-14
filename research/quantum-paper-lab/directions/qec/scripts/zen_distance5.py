"""Evaluate Zen et al. PRX Fig. 13 on the published Appendix S circuits."""
import argparse
from collections import Counter
from itertools import combinations
import json
from pathlib import Path

import numpy as np
import stim

from lahiri_state_preparation import CHECKS, elementary_gates, target_checks

REFERENCES = Path(__file__).resolve().parents[1] / "references"
COLOR17 = [tuple(i for i, p in enumerate(word) if p == "X") for word in (
    "XXXXIIIIIIIIIIIII", "XIXIXXIIIIIIIIIII", "IIIIXXIIXXIIIIIII", "IIIIIIXXIIXXIIIII",
    "IIIIIIIIXXIIXXIII", "IIIIIIIIIIXXIIXXI", "IIIIIIIXIIIXIIIXX", "IIXXIXXIIXXIIXXII",
)]
TARGETS = {**CHECKS, 17: (COLOR17, COLOR17)}
PAPER_COUNTS = {17: (38, 3), 19: (52, 5), 25: (55, 4)}
SHOTS = 1_000_000


def ideal_circuit(gates):
    circuit = stim.Circuit()
    for name, *qubits in gates:
        circuit.append(name, qubits)
    return circuit


def zero_state(n, gates):
    circuit = ideal_circuit(gates)
    sim = stim.TableauSimulator()
    sim.do(circuit)
    signs = [sim.peek_observable_expectation(s) for s in target_checks(n, *TARGETS[n])]
    flags = [sim.peek_z(q) for q in range(n, circuit.num_qubits)]
    if any(v != 1 for v in signs + flags):
        raise ValueError(f"Ideal target mismatch for n={n}: {signs}, {flags}")
    return dict(target_expectations=signs, flag_z_expectations=flags)


def decoding(n):
    """Each Z syndrome gets the logical parity of its lightest X recovery."""
    checks = TARGETS[n][1]
    units = [sum((q in row) << j for j, row in enumerate(checks)) for q in range(n)]
    lut = np.full(1 << len(checks), -1, dtype=np.int8)
    for weight in range(n + 1):
        for sites in combinations(units, weight):
            syndrome = 0
            for site in sites:
                syndrome ^= site
            if lut[syndrome] < 0:
                lut[syndrome] = weight % 2
        if np.all(lut >= 0):
            break
    return units, lut


def noise_signatures(n, gates, units, logical_bit):
    # Only final Z checks, Z_L and flag Z are scored. The gates after the
    # initial H layer are all CNOTs, so only each fault's X component survives.
    nq = ideal_circuit(gates).num_qubits
    wires = [s | logical_bit for s in units] + [
        logical_bit << (q - n + 1) for q in range(n, nq)]
    locations = []
    for gate, *qs in reversed(gates):
        if gate == "CX":
            c, t = qs
            # Four of the fifteen Paulis have each nonzero pair of X bits.
            locations.append((4/15, (wires[c], wires[t], wires[c] ^ wires[t])))
            wires[c] ^= wires[t]
        elif gate == "H":
            locations.append((2/3, (wires[qs[0]],)))
        else:
            raise ValueError(gate)
    return locations, nq - n


def exact_rates(n, gates, grid, units, lut):
    logical_bit = len(lut)
    locations, flag_count = noise_signatures(n, gates, units, logical_bit)
    # Separate rows for p. All updates add nonnegative probabilities, retaining
    # accuracy for rare events without subtracting two nearly equal totals.
    indices = np.arange((2 * logical_bit) << flag_count, dtype=np.int32)
    frame = np.zeros((len(grid), len(indices)))
    frame[:, 0] = 1
    for scale, flips in locations:
        weight = scale * grid[:, None]
        updated = (1 - len(flips) * weight) * frame
        for flip in flips:
            updated += weight * frame[:, indices ^ flip]
        frame = updated
    np.testing.assert_allclose(frame.sum(axis=1), 1, rtol=1e-12)
    accepted = frame[:, :2*logical_bit]
    mass = accepted.sum(axis=1)
    bad = np.arange(logical_bit) + (1 - lut.astype(int)) * logical_bit
    return mass, accepted[:, bad].sum(axis=1) / mass


def monte_carlo(n, gates, p, lut, seed):
    """Independently sample physical wires in Stim and decode their Z readouts."""
    circuit = stim.Circuit()
    for gate, *qs in gates:
        circuit.append(gate, qs)
        circuit.append("DEPOLARIZE" + str(len(qs)), qs, p)
    circuit.append("M", range(circuit.num_qubits))
    sampler = circuit.compile_sampler(seed=seed)
    accepted = failed = 0
    for _ in range(SHOTS // 50_000):
        bits = sampler.sample(50_000)
        data = bits[~bits[:, n:].any(axis=1), :n]
        syndrome = np.zeros(len(data), dtype=np.uint16)
        for j, row in enumerate(TARGETS[n][1]):
            syndrome |= np.logical_xor.reduce(data[:, row], axis=1).astype(np.uint16) << j
        failed += int(np.count_nonzero(np.logical_xor.reduce(data, axis=1) ^ lut[syndrome]))
        accepted += len(data)
    return dict(p=p, seed=seed, trials=SHOTS, accepted=accepted, failed=failed, rate=failed/accepted)


def compare(rate, accept, y, ticks):
    if y is None:
        return dict(paper_rate=None, delta=None, within_tolerance=None)
    (y0, log0), (y1, log1) = ticks
    reference = 10 ** (log0 + (log1 - log0) * (y - y0) / (y1 - y0))
    se = np.sqrt(rate * (1-rate) / (3e10 * accept))
    low, high = rate / 10**0.06 - 4*se, rate * 10**0.06 + 4*se
    return dict(paper_rate=reference, delta=rate-reference, reference_interval=[low, high],
                within_tolerance=bool(low <= reference <= high))


def archive_comparison(upstream, n, gates):
    counts = []
    for path in sorted((upstream / f"circuits/distance-5/{n}-1-5").glob("*.stim")):
        other = list(elementary_gates(stim.Circuit.from_file(path)))
        # Independent gates may move in the drawing; keep every wire's order.
        def wire_order(ops):
            return [[g for g in ops if q in g[1:]] for q in range(max(max(g[1:]) for g in ops)+1)]
        counts.append(dict(file=path.name, cx=sum(g[0]=="CX" for g in other),
                           flags=ideal_circuit(other).num_qubits-n,
                           same_gates=Counter(other)==Counter(gates),
                           same_wire_order=wire_order(other)==wire_order(gates)))
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--upstream", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    appendix = json.loads((REFERENCES / "zen-appendix-s.json").read_text())
    ref = json.loads((REFERENCES / "zen-fig13.json").read_text())
    grid = np.r_[np.logspace(-4, -0.5, 10), 1e-6, 1e-5, 0.03]
    result = {}
    for n, (paper_cx, paper_flags) in PAPER_COUNTS.items():
        row = appendix[str(n)]
        prefix = [("H", q) for q in row["H"]] + [("CX", *p) for p in row["encoding"]]
        full = prefix + [("CX", *p) for p in row["verification"]]
        units, lut = decoding(n)
        counts = [len(full)-len(row["H"]), ideal_circuit(full).num_qubits-n]
        result[n] = dict(resources=dict(paper=[paper_cx, paper_flags], simulated=counts,
                                        delta=[counts[0]-paper_cx, counts[1]-paper_flags]),
                         archive=archive_comparison(args.upstream, n, full))
        for mode, gates in [("FT", full), ("nonFT", prefix)]:
            ideal = zero_state(n, gates)
            accept, rates = exact_rates(n, gates, grid, units, lut)
            curve = ref["curves"][f"{n}_{mode}"]
            points = [dict(p=p, accepted=a, rate=r, **compare(r, a, y, ref["y_ticks"]))
                      for p, a, r, y in zip(grid, accept, rates, curve["y_px"])]
            order = np.log10(rates[-2]/rates[-3])
            mc = monte_carlo(n, gates, grid[-1], lut, 20261211+n+(100 if mode=="FT" else 0))
            mc["exact_rate"] = rates[-1]
            mc["exact_acceptance"] = accept[-1]
            mc["difference_in_se"] = (mc["rate"]-rates[-1])/np.sqrt(rates[-1]*(1-rates[-1])/mc["accepted"])
            coef, exponent = curve["fit"]
            result[n][mode] = dict(ideal=ideal, points=points, stim_check=mc,
                                    order=order, paper_order=exponent, delta_order=order-exponent,
                                    order_probe=[dict(p=p,rate=r) for p,r in zip(grid[-3:-1],rates[-3:-1])],
                                    paper_fitted_coefficient=coef,
                                    low_p_effective_coefficient=rates[-3]/grid[-3]**exponent)
    args.output.write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
