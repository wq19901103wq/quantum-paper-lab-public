"""Reproduce the published Steane circuits in Zen et al. Figs. 8a,c and 21."""
import argparse
import json
from pathlib import Path

import numpy as np
import stim

from zen_five_connectivity import score
from zen_steane_verification import REFERENCE, SHOTS, decoder, noiseless_checks, sample
from zen_surface17 import joint_probabilities


def nonlocal_gates(pairs, layout):
    positions = {q: (r, c) for r, row in enumerate(layout) for c, q in enumerate(row)
                 if q is not None}
    return [(a, b) for a, b in pairs
            if sum(abs(x-y) for x, y in zip(positions[a], positions[b])) != 1]


def run():
    ref = json.loads(REFERENCE.with_name("zen-fig21-steane.json").read_text())
    words = json.loads(REFERENCE.read_text())["z_checks"]
    decision = decoder(words)
    grid = np.r_[np.logspace(-3, -.5, 20), 1e-6, 1e-5]
    a_panel = ref["panels"]["21a"]
    q_panel = ref["panels"]["21b"]
    ticks = a_panel["y_ticks_px_value"]
    pixel_margin = 3 / (ticks[-1][0] - ticks[0][0])
    results = {}
    for m, (method, spec) in enumerate(ref["circuits"].items()):
        ops = [stim.Circuit(gate) for gate in spec["gates"]]
        signs, checks = noiseless_checks(ops, words, flagged=True)
        pairs = [tuple(t.value for t in op[0].targets_copy()) for op in ops if op[0].name == "CX"]
        entry = dict(figure=spec["figure"], cx=len(pairs), flags=1, noiseless_expectations=signs)
        if method == "grid":
            row_index = spec["wire_order"].index
            wrong_pairs = [(row_index(a), row_index(b)) for a, b in pairs]
            entry["nonlocal_gates"] = nonlocal_gates(pairs, spec["layout"])
            entry["row_index_control_nonlocal_gates"] = nonlocal_gates(wrong_pairs, spec["layout"])
            if entry["nonlocal_gates"]:
                raise ValueError(f"Gate outside Fig. 8c topology: {entry['nonlocal_gates']}")
        # Bits 0..2 record the syndrome, bit 3 logical Z, bit 4 the flag.
        accepted_frame = joint_probabilities(ops, checks, grid)[:, :16]
        acceptance = accepted_frame.sum(axis=1)
        # A nonzero syndrome triggers one X, which reverses the logical parity.
        rate = accepted_frame[:, [8, 1, 2, 3, 4, 5, 6, 7]].sum(axis=1) / acceptance
        rows = []
        for i, p in enumerate(grid[:-2]):
            a, q = acceptance[i], rate[i]
            mc = sample(ops, p, True, decision, 202612132100 + 20*m + i)
            a_obs, q_obs = mc["accepted"]/SHOTS, mc["failed"]/mc["accepted"]
            se_a = np.sqrt(a*(1-a)/SHOTS)
            se_q = np.sqrt(q*(1-q)/(a*SHOTS))
            z_a = (a_obs-a)/se_a
            z_q = (q_obs-q)/np.sqrt(q*(1-q)/mc["accepted"])
            mc.update(acceptance=a_obs, conditional_error=q_obs, acceptance_z=z_a,
                      conditional_error_z=z_q, passed=bool(max(abs(z_a), abs(z_q)) <= 5))
            margin = pixel_margin + 4*se_a
            rows.append(dict(p=p, monte_carlo=mc,
                             acceptance=score(a_panel, method, i, a, se_a, (a-margin, a+margin)),
                             conditional_error=score(q_panel, method, i, q, se_q,
                                                     (q/10**.06-4*se_q, q*10**.06+4*se_q))))
        order = np.log10(rate[-1]/rate[-2])
        entry.update(points=rows, low_noise_order=order, order_passed=bool(abs(order-2) <= .05),
                     low_noise=[dict(p=p, acceptance=a, conditional_error=q,
                                     acceptance_exp_coefficient=-np.log(a)/p,
                                     error_quadratic_coefficient=q/p**2)
                                for p, a, q in zip(grid[-2:], acceptance[-2:], rate[-2:])])
        results[method] = entry
        print(f"{method}: {len(rows)*SHOTS:,} independent trajectories", flush=True)
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.write_text(json.dumps(run(), indent=2, allow_nan=False) + "\n")
