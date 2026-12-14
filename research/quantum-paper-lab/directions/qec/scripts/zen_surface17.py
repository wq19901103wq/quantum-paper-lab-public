"""Replay Zen et al. Fig. 9b on the two published grid circuits."""
import argparse
from collections import Counter
import json
from pathlib import Path

import numpy as np
import stim

from zen_table1 import possible_faults, signature

REF = Path(__file__).resolve().parents[1] / "references"
SHOTS = 10_000_000
AUX = range(9, 13)
LOGICAL = 16  # Four syndrome bits followed by the logical-Z bit.


def observable(word, ancilla=None):
    result = stim.PauliString(word + "IIII")
    if ancilla is not None:
        result[ancilla] = 3
    return result


def data_masks(words):
    return [sum(1 << q for q, axis in enumerate(word) if axis == "Z") for word in words]


def decision_table(masks):
    """Map every Z-basis data readout to failure after minimum-weight X recovery."""
    syndromes = [sum(((bits & mask).bit_count() % 2) << j for j, mask in enumerate(masks))
                 for bits in range(512)]
    parity = np.array([bits.bit_count() % 2 for bits in range(512)])
    recovery = {}
    for bits in sorted(range(512), key=int.bit_count):
        recovery.setdefault(syndromes[bits], parity[bits])
    lut = np.array([recovery[s] for s in range(16)])
    return lut, parity ^ lut[syndromes]


def circuits(row, p):
    ideal = []
    noisy = stim.Circuit()
    gates = [("H", [q]) for q in row["h_start"]]
    gates += [("CX", pair) for pair in row["cx"]]
    gates += [("H", [q]) for q in row["h_end"]]
    for gate, sites in gates:
        unit = stim.Circuit()
        unit.append(gate, sites)
        ideal.append(unit)
        noisy += unit
        noisy.append("DEPOLARIZE" + str(len(sites)), sites, p)
    return ideal, noisy


def check_ideal(ops, mode, words):
    sim = stim.TableauSimulator()
    sim.do(sum(ops, stim.Circuit()))
    checks = []
    xs = [w for w in words if "X" in w]
    for word in words + ["Z"*9]:
        # In measurement preparation, each X eigenvalue is the corresponding
        # ancilla result. A Z frame update fixes it without changing logical Z.
        anc = 9 + xs.index(word) if mode == "msmt" and word in xs else None
        checks.append(sim.peek_observable_expectation(observable(word, anc)))
    readouts = [sim.peek_z(q) for q in AUX]
    if checks != [1]*9 or readouts != ([1]*4 if mode == "flag" else [0]*4):
        raise ValueError(f"Ideal state / ancilla mismatch: {checks}, {readouts}")
    return dict(code_checks_and_logical_z=checks, individual_ancilla_z=readouts)


def joint_probabilities(ops, checks, grid):
    indices = np.arange(1 << len(checks))
    frame = np.zeros((len(grid), len(indices)))
    frame[:, 0] = 1
    suffix = stim.Circuit()
    for op in reversed(ops):
        sites = [q.value for q in op[0].targets_copy()]
        counts = Counter()
        for fault in possible_faults(len(checks[0]), sites):
            flips = signature(fault.after(suffix), checks)
            counts[sum(bit << j for j, bit in enumerate(flips))] += 1
        unit = grid[:, None] / sum(counts.values())
        updated = (1 - grid[:, None]) * frame
        for offset, count in counts.items():
            updated += count * unit * frame[:, indices ^ offset]
        frame = updated
        suffix = op + suffix
    np.testing.assert_allclose(frame.sum(axis=1), 1, rtol=2e-13)
    return frame


def exact(ops, checks, grid, recovery):
    frame = joint_probabilities(ops, checks, grid)
    # States with any flag bit set lie outside the first 32 columns.
    accepted = frame[:, :2*LOGICAL].sum(axis=1)
    failed_indices = np.arange(LOGICAL) + LOGICAL * (1 - recovery)
    return accepted, frame[:, failed_indices].sum(axis=1) / accepted


def sample(noisy, decision, mode, seed):
    noisy.append("M", range(13))
    sampler = noisy.compile_sampler(seed=seed)
    failed = accepted = 0
    for _ in range(SHOTS // 100_000):
        packed = sampler.sample(100_000, bit_packed=True)
        if mode == "flag":
            packed = packed[(packed[:, 1] & 30) == 0]
        data = packed[:, 0].astype(np.uint16) | ((packed[:, 1].astype(np.uint16) & 1) << 8)
        accepted += len(data)
        failed += int(decision[data].sum())
    return dict(seed=seed, shots=SHOTS, accepted=accepted, failed=failed, rate=failed/accepted)


def run():
    ref = json.loads((REF / "zen-fig9.json").read_text())
    words = json.loads((REF / "zen-table1.json").read_text())["code_generators"]["Surface-17"]
    zs = [w for w in words if "Z" in w]
    recovery, decision = decision_table(data_masks(zs))
    x = np.logspace(-3, -0.5, 20)
    probes = [1e-6, 1e-5]
    grid = np.r_[x, probes]
    # First and last major ticks set the scale; the intermediate ticks check it.
    (top, log_top), *_, (bottom, log_bottom) = ref["plot"]["y_ticks_px_log10"]
    result = {}
    for method_index, mode in enumerate(("flag", "msmt")):
        row = ref[mode]
        ops, _ = circuits(row, 0)
        ideal = check_ideal(ops, mode, words)
        checks = [observable(w) for w in zs + ["Z"*9]]
        if mode == "flag":
            checks += [observable("I"*9, q) for q in AUX]
        acc, rates = exact(ops, checks, grid, recovery)
        points = []
        for i, (p, y) in enumerate(zip(x, row["y_px"], strict=True)):
            paper = 10 ** (log_top + (y-top) * (log_bottom-log_top) / (bottom-top))
            q, a = rates[i], acc[i]
            se = np.sqrt(q*(1-q)/(SHOTS*a))
            limits = [q/10**0.06-4*se, q*10**0.06+4*se]
            _, noisy = circuits(row, p)
            mc = sample(noisy, decision, mode, 2026121100 + 20*method_index + i)
            mc["standardized_difference"] = (mc["rate"]-q)/np.sqrt(q*(1-q)/mc["accepted"])
            points.append(dict(p=p, paper=paper, exact=q, delta=q-paper, acceptance=a,
                               bounds=limits, within_tolerance=bool(limits[0] <= paper <= limits[1]),
                               monte_carlo=mc))
        order = float(np.log10(rates[-1]/rates[-2]))
        result[mode] = dict(cx=len(row["cx"]), ideal=ideal, points=points,
                            low_p=[dict(p=p, exact=r) for p, r in zip(probes, rates[-2:])],
                            order=order, delta_order=order-2, within_order=abs(order-2)<=0.05,
                            paper_fit=row["paper_fit"], coefficient_at_1e_minus_6=rates[-2]/1e-12)
    ratio = result["msmt"]["low_p"][0]["exact"]/result["flag"]["low_p"][0]["exact"]
    result["comparison"] = dict(stabilizer_to_flag_ratio=ratio, delta_from_approx_five=ratio-5,
                                within_ratio=bool(4.5 <= ratio <= 5.5),
                                passed=bool(4.5 <= ratio <= 5.5 and all(
                                    result[m]["within_order"] and all(p["within_tolerance"] for p in result[m]["points"])
                                    for m in ("flag","msmt"))))
    return result


def diagnose(metrics):
    """Condition on the published acceptance rule. Bound what each decoder can change."""
    ref = json.loads((REF / "zen-fig9.json").read_text())
    words = json.loads((REF / "zen-table1.json").read_text())["code_generators"]["Surface-17"]
    zs = [word for word in words if "Z" in word]
    xs = [word for word in words if "X" in word]
    recovery, _ = decision_table(data_masks(zs))
    result = {}
    for mode in ("flag", "msmt"):
        points = metrics[mode]["points"]
        grid = np.array([point["p"] for point in points])
        ops, circuit = circuits(ref[mode], 0)
        sim = stim.TableauSimulator()
        sim.do(circuit)
        moments = []
        for mask in range(16):
            obs = stim.PauliString(13)
            for bit, q in enumerate(AUX):
                if mask & (1 << bit):
                    obs[q] = 3
            moments.append(sim.peek_observable_expectation(obs))
        # P(all four results zero) = expectation of the product of (I+Z_i)/2.
        all_zero = sum(moments)/16
        assert moments == ([1]*16 if mode == "flag" else [1]+[0]*15)
        checks = [observable(word) for word in zs + ["Z"*9]]
        checks += [observable(word, 9+i if mode == "msmt" else None) for i, word in enumerate(xs)]
        if mode == "flag":
            checks += [observable("I"*9, q) for q in AUX]
        frame = joint_probabilities(ops, checks, grid)
        # All flags zero. Axes are p, X-check syndrome, logical flip, Z-check syndrome.
        kept = frame[:, :512].reshape(len(grid), 16, 2, 16)
        acceptance = kept.sum(axis=(1, 2, 3))
        conditional = kept / acceptance[:, None, None, None]
        z_only = conditional.sum(axis=1)
        replay = z_only[:, 1-recovery, np.arange(16)].sum(axis=1)
        np.testing.assert_allclose(replay, [pt["exact"] for pt in points], rtol=2e-13)
        np.testing.assert_allclose(acceptance, [pt["acceptance"] for pt in points], rtol=2e-13)
        best_z = z_only.min(axis=1).sum(axis=1)
        best_full = conditional.min(axis=2).sum(axis=(1, 2))
        result[mode] = dict(ideal_z_product_moments=moments, ideal_all_zero=all_zero,
                            points=[dict(p=p, acceptance=a, paper=pt["paper"], primary=q,
                                         floor_four_z_checks=z, floor_all_eight_checks=f)
                                    for p, a, pt, q, z, f in zip(grid, acceptance, points, replay, best_z, best_full)])
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--diagnose", type=Path, metavar="METRICS",
                        help="check ideal acceptance and decoder bounds against a completed run")
    args = parser.parse_args()
    result = diagnose(json.loads(args.diagnose.read_text())) if args.diagnose else run()
    args.output.write_text(json.dumps(result, indent=2) + "\n")
