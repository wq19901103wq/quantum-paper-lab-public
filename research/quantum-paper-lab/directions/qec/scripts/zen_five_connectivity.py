"""Compare the selected five-qubit circuits of Zen et al. Figs. 8 and 21."""
import argparse
from collections import Counter
import json
from pathlib import Path

import numpy as np
import stim

from zen_five_verification import REF, logical_recovery, observables, sample
from zen_steane_verification import SHOTS, compare, paper_value
from zen_surface17 import exact


def score(panel, method, index, estimate, se, bounds):
    if panel["marker_center_y_px"][method][index] is None:
        return dict(exact=estimate, se=se, paper=None, delta=None, passed=None)
    return dict(se=se, **compare(estimate, paper_value(panel, method, index), bounds))


def run():
    ref = json.loads((REF / "zen-fig21-five.json").read_text())
    words = json.loads((REF / "zen-table1.json").read_text())["code_generators"]["Perfect"]
    grid = np.r_[np.logspace(-3, -.5, 20), 1e-6, 1e-5]
    a_panel, q_panel = (ref["panels"][key] for key in ("21a", "21b"))
    ticks = a_panel["y_ticks_px_value"]
    pixel_margin = 3 / (ticks[-1][0] - ticks[0][0])
    results = {}
    for m, (method, spec) in enumerate(ref["circuits"].items()):
        ops = [stim.Circuit(gate) for gate in spec["gates"]]
        checks, signs = observables(ops, words, logical="ZZZZZ")
        recovery = logical_recovery(checks)
        acceptance, rate = exact(ops, checks, grid, recovery)
        rows = []
        for i, p in enumerate(grid[:-2]):
            a, q = acceptance[i], rate[i]
            mc = sample(ops, p, checks, recovery, 202612122100 + 20*m + i)
            a_obs = mc["accepted"] / SHOTS
            q_obs = mc["failed"] / mc["accepted"]
            se_a = np.sqrt(a*(1-a)/SHOTS)
            se_q = np.sqrt(q*(1-q)/(SHOTS*a))
            z_a = (a_obs-a) / se_a
            z_q = (q_obs-q) / np.sqrt(q*(1-q)/mc["accepted"])
            mc.update(acceptance=a_obs, conditional_error=q_obs, acceptance_z=z_a,
                      conditional_error_z=z_q, passed=bool(max(abs(z_a), abs(z_q)) <= 5))
            margin = pixel_margin + 4*se_a
            rows.append(dict(p=p, monte_carlo=mc,
                             acceptance=score(a_panel, method, i, a, se_a, (a-margin, a+margin)),
                             conditional_error=score(q_panel, method, i, q, se_q,
                                                     (q/10**.06 - 4*se_q, q*10**.06 + 4*se_q))))
        order = np.log10(rate[-1]/rate[-2])
        gates = Counter(op[0].name for op in ops)
        results[method] = dict(figure=spec["figure"], gates=gates, two_qubit_gates=gates["CX"]+gates["CZ"],
                               flags=len(checks)-5, noiseless_expectations=signs,
                               logical_flip_by_syndrome=recovery.tolist(), low_noise_order=order,
                               order_passed=bool(abs(order-2) <= .05), low_noise=[
                                   dict(p=p, acceptance=a, conditional_error=q, coefficient=q/p**2)
                                   for p,a,q in zip(grid[-2:], acceptance[-2:], rate[-2:])], points=rows)
        print(f"{method}: {len(rows)*SHOTS:,} trajectories", flush=True)
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.write_text(json.dumps(run(), indent=2, allow_nan=False) + "\n")
