"""Run independent Steane IFT-LSP searches from the pinned rlftqc implementation."""
import argparse
import itertools
import json
from pathlib import Path
import platform
import subprocess
import sys
import time
from unittest.mock import patch

import jax
import jax.numpy as jnp
import numpy as np
import stim

from zen_table1 import accepted, evaluate_axis


TARGET = ["+ZZZZZZZ", "+ZIZIZIZ", "+XIXIXIX", "+IZZIIZZ", "+IXXIIXX", "+IIIZZZZ", "+IIIXXXX"]
REVISION = "849341f5d7cf9051a721f5beb3bb4a6618e43e2a"


def fault_table(env):
    """Construct exactly the 3 or 15 local Paulis per gate, in upstream order."""
    from rlftqc.simulators import PauliString

    rows = []
    for gate in env.action_string:
        sites = list(map(int, gate.split("-")[1:]))
        words = []
        for axes in list(itertools.product("IXYZ", repeat=len(sites)))[1:]:
            word = ["I"] * env.n_qubits_physical
            for site, axis in zip(sites, axes):
                word[site] = axis
            words.append("".join(word))
        words += ["I" * env.n_qubits_physical] * (15 - len(words))
        rows.append(PauliString(words).to_numpy())
    fixed = jnp.stack(rows)
    looked_up = np.asarray(env.action_errors[jnp.arange(len(rows))])
    expected = np.asarray(fixed)
    def local_paulis(row):
        x, z = np.split(row, 2, axis=1)
        return dict(sites=np.flatnonzero((x | z).any(axis=0)).tolist(),
                    nonidentity=int((x | z).any(axis=1).sum()))
    # Distinct enumeration order is immaterial to a complete fault set.
    mismatches = [gate for gate, a, b in zip(env.action_string, looked_up, expected)
                  if sorted(map(tuple, a)) != sorted(map(tuple, b))]
    audit = dict(action_count=len(rows), released_rows=len(env.action_errors),
                 mismatched_sets=mismatches, first_action=env.action_string[0],
                 first_released=local_paulis(looked_up[0]), first_fixed=local_paulis(expected[0]))
    return fixed, audit


def candidate(env, network, params, seed):
    # Reset and step are deterministic in this task. One rollout gives the
    # same greedy circuit as the upstream sixteen identical evaluations.
    rng = jax.random.PRNGKey(seed)
    obs, state = env.reset(rng)
    gates = []
    for _ in range(env.max_steps):
        pi, _ = network.apply(params, obs)
        action = int(jnp.argmax(pi.logits))
        gates.append(env.action_string[action])
        obs, state, _, done, _ = env.step(rng, state, action)
        if bool(done):
            break
    if len(gates) >= env.max_steps:
        return dict(gates=gates, selected=False)
    operations = [stim.Circuit(gate.replace("-", " ")) for gate in gates]
    checks = evaluate_axis(operations, [s[1:] for s in TARGET[1:]], "0", "Z", css=True)
    return dict(gates=gates, selected=True, physics_pass=accepted(checks),
                two_qubit_gates=sum(len(g.split("-")) == 3 for g in gates),
                used_flags=len(checks["flags"]), independent_check=checks)


def steane_flag_score(tableau, faults, slots):
    """Count real gate-location faults for the Z target and one Z-readout flag."""
    bits = jnp.array([1, 2, 4, 8, 16, 32, 64], dtype=jnp.uint8)
    # Upstream tests the identity and the current seven data generators.
    generators = jnp.append(tableau[8:15, :7] @ bits, jnp.uint8(0))
    light = (generators[:, None] ^ jnp.append(bits, jnp.uint8(0))[None, :]).ravel()
    tolerable = jnp.zeros(128, dtype=bool).at[light].set(True)
    unflagged_harmful = ~tolerable[faults[:, :7] @ bits] & (faults[:, 7] == 0)
    real = jnp.any(faults != 0, axis=1).sum()
    return (jnp.maximum(real, 1) - unflagged_harmful.sum()) / jnp.maximum(real, 1)


def audit_reward(env):
    """Compare the compact CSS test to the upstream Pauli calculation, before training."""
    from rlftqc.simulators import PauliString

    key = jax.random.PRNGKey(0)
    _, state = env.reset(key)
    records = []
    for gate in ("h-2", "cx-0-1", "s-0", "cz-1-7", "cx-0-7", "h-1"):
        action = env.action_string.index(gate)
        _, state, _, _, _ = env.step_env(key, state, action, None)
        faults = state.propagated_error
        good = np.asarray(env.measure_flag(state.tableau, PauliString().from_numpy(faults)))
        mask = np.any(np.asarray(faults) != 0, axis=1)
        expected = good[mask].mean()
        actual = float(steane_flag_score(state.tableau, faults, state.number_of_errors))
        if not np.isclose(expected, actual) or not good[~mask].all():
            raise ValueError(f"CSS score disagrees with explicit nonidentity rows at {gate}")
        records.append(dict(gate=gate, faults=int(mask.sum()), slots=int(state.number_of_errors),
                            harmful_unflagged=int((1-good[mask]).sum()), score=actual,
                            slot_normalized_score=float(state.previous_flagged_errors)))
    if not any(r["harmful_unflagged"] and r["slots"] != r["faults"] for r in records):
        raise ValueError("Mixed-gate control did not distinguish the denominators")
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--upstream", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--agent-start", type=int, default=0)
    parser.add_argument("--agents", type=int, default=10)
    parser.add_argument("--steps", type=int, default=1_000_000)
    args = parser.parse_args()
    if not (0 <= args.agent_start < args.agent_start + args.agents <= 10 and args.steps >= 800 and args.steps % 800 == 0):
        parser.error("Choose a nonempty subset of the ten agents and a positive multiple of 800 steps.")
    if args.output.exists():
        parser.error("Choose a new output file.")
    upstream = args.upstream.resolve()
    rev = subprocess.check_output(["git", "-C", str(upstream), "rev-parse", "HEAD"], text=True).strip()
    if rev != REVISION or subprocess.run(["git", "-C", str(upstream), "diff", "--quiet", "HEAD", "--", "rlftqc"]).returncode:
        raise ValueError("Use the unmodified pinned rlftqc source.")
    sys.path.insert(0, str(upstream))
    from rlftqc import agents
    from rlftqc.ft_logical_state_preparation import FTLogicalStatePreparation
    from rlftqc.simulators import CliffordGates

    gates = CliffordGates(8)
    task = FTLogicalStatePreparation(TARGET, gates=[gates.h, gates.s, gates.cz, gates.cx],
                                     ignore_z_errors=True, max_steps=50, threshold=0.9999)
    env = task.env
    env.action_errors, audit = fault_table(env)
    reward_control = audit_reward(env)
    env.count_flagged_errors = steane_flag_score
    print(json.dumps(reward_control), flush=True)
    cfg = dict(task.training_config, TOTAL_TIMESTEPS=args.steps)
    indices = range(args.agent_start, args.agent_start + args.agents)
    keys = jax.random.split(jax.random.PRNGKey(task.seed), 10)
    # Appendix B specifies scale 0.01 for each orthogonal kernel.
    initializer = agents.orthogonal
    with patch.object(agents, "orthogonal", lambda scale: initializer(0.01)):
        train = jax.jit(jax.vmap(agents.make_train(cfg, env)))
        start = time.perf_counter()
        compiled = train.lower(keys[:1]).compile()
        compile_s = time.perf_counter() - start
        print(f"Compiled in {compile_s:.2f}s", flush=True)

    network = agents.ActorCritic(env.num_actions, activation=cfg["ACTIVATION"])
    results = []
    metrics = dict(upstream=rev, target=TARGET, seed=task.seed, seed_split=10, config=cfg,
                   threshold=env.threshold, max_steps=env.max_steps, reward_control=reward_control,
                   kernel_scale=0.01, reward_weights=[env.weight_distance, env.weight_flag, env.weight_ancillas],
                   fault_table=audit, steps_per_agent=cfg["NUM_UPDATES"] * cfg["NUM_STEPS"] * cfg["NUM_ENVS"],
                   results=results, compile_seconds=compile_s,
                   platform=platform.platform(), device=str(jax.devices()[0]), jax=jax.__version__)
    for idx in indices:
        start = time.perf_counter()
        out = jax.block_until_ready(compiled(keys[idx:idx+1]))
        elapsed = time.perf_counter() - start
        lengths = np.asarray(out["metrics"]["returned_episode_lengths"])[0]
        episodes = np.asarray(out["metrics"]["returned_episode"])[0].astype(bool)
        length = float(lengths[-1, -1].mean())
        result = dict(agent=idx, training_seconds=elapsed, final_mean_returned_episode_length=length,
                      training_episodes=int(episodes.sum()),
                      sublimit_training_episodes=int((lengths[episodes] < env.max_steps).sum()), selected=False)
        if length < env.max_steps:
            params = jax.tree_util.tree_map(lambda x: x[0], out["runner_state"][0].params)
            result.update(candidate(env, network, params, task.seed))
        results.append(result)
        metrics["train_seconds"] = sum(r["training_seconds"] for r in results)
        scratch = args.output.with_suffix(".tmp")
        scratch.write_text(json.dumps(metrics, indent=2) + "\n")
        scratch.replace(args.output)
        print(json.dumps({k:v for k,v in result.items() if k not in ("gates", "independent_check")}), flush=True)


if __name__ == "__main__":
    main()
