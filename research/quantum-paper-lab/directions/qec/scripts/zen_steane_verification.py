"""Noisy Steane verification on Zen et al. Fig. 6a and its two baselines."""
import argparse
import json
from pathlib import Path

import numpy as np
import stim

from zen_surface17 import joint_probabilities

REFERENCE = Path(__file__).resolve().parents[1] / "references/zen-fig6-steane.json"
SHOTS = 10_000_000


def gates(ref, method):
    ops = []
    for q in ref["encoding_h"]:
        ops.append(stim.Circuit(f"H {q}"))
    for control, target in ref["encoding_cx"] + [[q, 7] for q in ref["flag_controls"][method]]:
        ops.append(stim.Circuit(f"CX {control} {target}"))
    return ops


def decoder(words):
    masks = [sum(1 << i for i, v in enumerate(w) if v == "Z") for w in words]
    def syndrome(word):
        return sum((((word & mask).bit_count() % 2) << i) for i, mask in enumerate(masks))
    corrections = {syndrome(1 << q): 1 << q for q in range(7)}
    assert sorted(corrections) == list(range(1, 8))
    corrections[0] = 0
    return np.array([(v ^ corrections[syndrome(v)]).bit_count() % 2 for v in range(128)])


def noiseless_checks(ops, words, flagged):
    sim = stim.TableauSimulator()
    sim.do(sum(ops, stim.Circuit()))
    checks = [w.replace("Z", "X") for w in words] + words + ["Z"*7]
    checks = [stim.PauliString(w + ("I" if flagged else "")) for w in checks]
    if flagged:
        checks.append(stim.PauliString("I"*7+"Z"))
    signs = [sim.peek_observable_expectation(c) for c in checks]
    if signs != [1] * len(checks):
        raise ValueError(f"Ideal code, logical state or flag mismatch: {signs}")
    return signs, checks[3:]


def sample(ops, p, flagged, decision, seed):
    noisy = stim.Circuit()
    for op in ops:
        sites = [t.value for t in op[0].targets_copy()]
        noisy += op
        noisy.append(f"DEPOLARIZE{len(sites)}", sites, p)
    noisy.append("M", range(8 if flagged else 7))
    sampler = noisy.compile_sampler(seed=seed)
    counts = np.zeros(256, dtype=np.int64)
    for _ in range(SHOTS // 100_000):
        packed = sampler.sample(100_000, bit_packed=True)[:, 0]
        counts += np.bincount(packed, minlength=256)
    # q7 is the most significant bit. In a circuit without q7, it is padding.
    kept = counts[:128]
    return dict(seed=seed, shots=SHOTS, accepted=int(kept.sum()), failed=int(kept @ decision))


def paper_value(panel, method, index):
    top, bottom = (panel["y_ticks_px_value"][i] for i in (0, -1))
    y = panel["marker_center_y_px"][method][index]
    value = top[1] + (y-top[0]) * (bottom[1]-top[1]) / (bottom[0]-top[0])
    return 10**value if panel["y_scale"] == "log10" else value


def compare(estimate, paper, limits):
    return dict(exact=estimate, paper=paper, delta=estimate-paper, bounds=list(limits),
                passed=bool(limits[0] <= paper <= limits[1]))


def run():
    ref = json.loads(REFERENCE.read_text())
    words = ref["z_checks"]
    decision = decoder(words)
    x = np.logspace(-3, -0.5, 20)
    grid = np.r_[x, 1e-6, 1e-5]
    results = {}
    for m, method in enumerate(("RL", "Goto", "no_flag")):
        ops = gates(ref, method)
        flagged = bool(ref["flag_controls"][method])
        signs, checks = noiseless_checks(ops, words, flagged)
        # Three Z syndromes, logical parity, then (if present) the flag.
        frame = joint_probabilities(ops, checks, grid)
        kept = frame[:, :16]
        acceptance = kept.sum(axis=1) if flagged else np.ones_like(grid)
        fail_indices = [8] + list(range(1, 8))
        rate = kept[:, fail_indices].sum(axis=1)/acceptance
        rows = []
        for i, p in enumerate(x):
            a, q = acceptance[i], rate[i]
            mc = sample(ops, p, flagged, decision, 20261211600 + 20*m + i)
            a_obs, q_obs = mc["accepted"]/SHOTS, mc["failed"]/mc["accepted"]
            mc.update(acceptance=a_obs, conditional_error=q_obs)
            se_a = np.sqrt(a*(1-a)/SHOTS)
            se_q = np.sqrt(q*(1-q)/(SHOTS*a))
            mc["acceptance_z"] = (a_obs-a)/se_a if flagged else 0.0
            mc["conditional_error_z"] = (q_obs-q)/np.sqrt(q*(1-q)/mc["accepted"])
            d = paper_value(ref["panels"]["6d"], method, i)
            row = dict(p=p, monte_carlo=mc, conditional_error=compare(
                q, d, (q/10**0.06-4*se_q, q*10**0.06+4*se_q)))
            if flagged:
                panel = ref["panels"]["6c"]
                top, bottom = panel["y_ticks_px_value"][::2]
                tolerance = 3/(bottom[0]-top[0])+4*se_a
                row["acceptance"] = compare(a, paper_value(panel, method, i), (a-tolerance,a+tolerance))
            rows.append(row)
        order = np.log10(rate[-1]/rate[-2])
        expected = 2 if flagged else 1
        results[method] = dict(noiseless_expectations=signs, total_cx=len(ops)-len(ref["encoding_h"]),
                               flag_qubits=int(flagged), points=rows, low_noise_order=order,
                               paper_order=expected, order_passed=bool(abs(order-expected)<=0.05),
                               low_noise=[dict(p=p, acceptance=a, conditional_error=q)
                                          for p,a,q in zip(grid[-2:],acceptance[-2:],rate[-2:])])
        print(f"{method}: {len(rows)*SHOTS:,} trajectories", flush=True)
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.write_text(json.dumps(run(), indent=2) + "\n")
