"""Trace the archived Steane solution in the released and corrected search environments."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

import jax
import stim

from zen_steane_ppo import REVISION, TARGET, fault_table, steane_flag_score
from zen_table1 import REFERENCE, accepted, evaluate_axis


def trace(gate_names, fix_actions, fix_denominator):
    from rlftqc.ft_logical_state_preparation import FTLogicalStatePreparation
    from rlftqc.simulators import CliffordGates

    gates = CliffordGates(8)
    env = FTLogicalStatePreparation(TARGET, gates=[gates.h, gates.s, gates.cz, gates.cx],
                                    ignore_z_errors=True, max_steps=50, threshold=0.9999).env
    if fix_actions:
        env.action_errors, _ = fault_table(env)
    if fix_denominator:
        env.count_flagged_errors = steane_flag_score
    key = jax.random.PRNGKey(0)
    _, state = env.reset_env(key, None)
    step = jax.jit(env.step_env)
    rows = []
    for gate in gate_names:
        action = env.action_string.index(gate.lower().replace(" ", "-"))
        _, state, _, done, _ = step(key, state, action, None)
        scores = [float(state.previous_distance), float(state.previous_flagged_errors),
                  float(state.previous_product_ancilla)]
        rows.append(dict(step=int(state.time), gate=gate, distance_score=scores[0],
                         fault_score=scores[1], product_score=scores[2],
                         mean_score=sum(scores) / len(scores), done=bool(done)))
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--upstream", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    upstream = args.upstream.resolve()
    rev = subprocess.check_output(["git", "-C", str(upstream), "rev-parse", "HEAD"], text=True).strip()
    if rev != REVISION or subprocess.run(["git", "-C", str(upstream), "diff", "--quiet", "HEAD", "--", "rlftqc"]).returncode:
        raise ValueError("Use the unmodified pinned rlftqc source.")
    sys.path.insert(0, str(upstream))
    reference = json.loads(REFERENCE.read_text())
    gate_names = reference["circuits"]["6"].split("; ")
    checks = evaluate_axis([stim.Circuit(g) for g in gate_names],
                           reference["code_generators"]["Steane"], "0", "Z", css=True)
    result = dict(appendix_m_circuit=6, upstream=rev, threshold=0.9999,
                  independent_physics=checks, physics_pass=accepted(checks),
                  released=trace(gate_names, False, False),
                  fixed_actions=trace(gate_names, True, False),
                  training_environment=trace(gate_names, True, True))
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    for name in ("released", "fixed_actions", "training_environment"):
        print(name, result[name][-1])


if __name__ == "__main__":
    main()
