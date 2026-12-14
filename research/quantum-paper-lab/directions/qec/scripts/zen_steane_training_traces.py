"""Replay selected PPO seeds and inspect early training episodes separately from final selection."""
import argparse
from collections import Counter
import json
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

import jax
import numpy as np
import stim

from zen_steane_ppo import REVISION, TARGET, fault_table, steane_flag_score, candidate
from zen_table1 import accepted, evaluate_axis


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--upstream", type=Path, required=True)
    parser.add_argument("--run", type=Path, required=True, help="Main PPO metrics")
    parser.add_argument("--agents", type=int, nargs="+", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Choose a new output file.")
    upstream = args.upstream.resolve()
    run = json.loads(args.run.read_text())
    rev = subprocess.check_output(["git", "-C", str(upstream), "rev-parse", "HEAD"], text=True).strip()
    if rev != run["upstream"] or rev != REVISION or subprocess.run(
            ["git", "-C", str(upstream), "diff", "--quiet", "HEAD", "--", "rlftqc"]).returncode:
        raise ValueError("Use the same unmodified upstream revision as the main run.")
    sys.path.insert(0, str(upstream))
    from rlftqc import agents
    from rlftqc.ft_logical_state_preparation import FTLogicalStatePreparation
    from rlftqc.simulators import CliffordGates

    class ActionLog(agents.LogWrapper):
        def step(self, key, state, action, params=None):
            obs, state, reward, done, info = super().step(key, state, action, params)
            return obs, state, reward, done, dict(info, chosen_action=action)

    gates = CliffordGates(8)
    env = FTLogicalStatePreparation(TARGET, gates=[gates.h, gates.s, gates.cz, gates.cx],
                                    ignore_z_errors=True, max_steps=run["max_steps"],
                                    threshold=run["threshold"]).env
    env.action_errors, _ = fault_table(env)
    env.count_flagged_errors = steane_flag_score
    cfg = run["config"]
    keys = jax.random.split(jax.random.PRNGKey(run["seed"]), run["seed_split"])
    original = {r["agent"]: r for r in run["results"]}
    init = agents.orthogonal
    with patch.object(agents, "LogWrapper", ActionLog), patch.object(
            agents, "orthogonal", lambda scale: init(run["kernel_scale"])):
        compiled = jax.jit(jax.vmap(agents.make_train(cfg, env))).lower(keys[:1]).compile()
    reports = []
    for idx in args.agents:
        expected = original[idx]
        out = jax.block_until_ready(compiled(keys[idx:idx+1]))
        stats = {k: np.asarray(v).reshape(-1, cfg["NUM_ENVS"]) for k, v in out["metrics"].items()}
        done = stats["returned_episode"].astype(bool)
        lengths = stats["returned_episode_lengths"]
        short = done & (lengths < env.max_steps)
        if (int(done.sum()), int(short.sum()), lengths[-1].mean()) != (
                expected["training_episodes"], expected["sublimit_training_episodes"],
                expected["final_mean_returned_episode_length"]):
            raise ValueError(f"Replay counts differ for agent {idx}")
        if "gates" in expected:
            network = agents.ActorCritic(env.num_actions, activation=cfg["ACTIVATION"])
            params = jax.tree_util.tree_map(lambda x: x[0], out["runner_state"][0].params)
            if candidate(env, network, params, run["seed"])["gates"] != expected["gates"]:
                raise ValueError(f"Final greedy circuit differs for agent {idx}")
        circuits = Counter()
        for end, col in np.argwhere(short):
            start = end + 1 - int(lengths[end, col])
            if start < 0 or (start and not done[start-1, col]) or done[start:end, col].any():
                raise ValueError("Episode boundaries inconsistent")
            actions = stats["chosen_action"][start:end+1, col]
            circuits[tuple(env.action_string[a] for a in actions)] += 1
        rows = []
        for path, count in circuits.items():
            ops = [stim.Circuit(g.replace("-", " ")) for g in path]
            checks = evaluate_axis(ops, [s[1:] for s in TARGET[1:]], "0", "Z", css=True)
            rows.append(dict(gates=path, occurrences=count, two_qubit_gates=sum(g.count("-") == 2 for g in path),
                             used_flags=len(checks["flags"]), physics_pass=accepted(checks), checks=checks))
        reports.append(dict(agent=idx, completed_episodes=int(done.sum()), sublimit=int(short.sum()),
                            final_mean_length=float(lengths[-1].mean()), circuits=rows))
        args.output.write_text(json.dumps(dict(upstream=rev, diagnostic_only=True, results=reports), indent=2)+"\n")
        print(f"Agent {idx}: {int(short.sum())} episodes, {len(rows)} distinct circuits", flush=True)


if __name__ == "__main__":
    main()
