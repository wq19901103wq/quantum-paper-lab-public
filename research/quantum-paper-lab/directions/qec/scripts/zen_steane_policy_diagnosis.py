"""Compare sampled decisions with greedy decisions on the archived Steane search streams."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

from flax import serialization
import jax
import jax.numpy as jnp
import numpy as np
import stim

from zen_steane_ppo import REVISION, TARGET, candidate, fault_table, steane_flag_score
from zen_table1 import accepted, evaluate_axis


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def decision(logits, action):
    """Use the author's softmax and first-maximum tie rule."""
    prob = jax.nn.softmax(logits, axis=-1)
    top = jnp.argmax(prob, axis=-1)
    chosen = jnp.take_along_axis(prob, action[..., None], axis=-1)[..., 0]
    return dict(action=action, top=top, rank=1 + (prob > chosen[..., None]).sum(axis=-1),
                p=chosen, p_top=prob.max(axis=-1))


def recover(run, traces, outdir, env, network, agents):
    """Log the original actions and their probabilities without changing the sampled stream."""
    cfg = run["config"]
    scan = jax.lax.scan

    def logged_scan(f, init, xs, *args, **kwargs):
        if getattr(f, "__name__", "") != "_env_step":
            return scan(f, init, xs, *args, **kwargs)

        def logged_step(carry, item):
            next_carry, t = f(carry, item)
            policy, _ = network.apply(carry[0].params, t.obs)
            info = dict(t.info, **decision(policy.logits, t.action))
            return next_carry, t._replace(info=info)
        return scan(logged_step, init, xs, *args, **kwargs)

    init_weight = agents.orthogonal
    keys = jax.random.split(jax.random.PRNGKey(run["seed"]), run["seed_split"])
    with patch.object(agents, "orthogonal", lambda _: init_weight(run["kernel_scale"])), \
            patch.object(jax.lax, "scan", logged_scan):
        train = jax.jit(jax.vmap(agents.make_train(cfg, env))).lower(keys[:1]).compile()
    names = env.action_string
    for trace in traces:
        idx = trace["agent"]
        result = jax.block_until_ready(train(keys[idx:idx+1]))
        params = jax.tree_util.tree_map(lambda v: v[0], result["runner_state"][0].params)
        metrics = {k: np.asarray(v).reshape(-1, cfg["NUM_ENVS"]) for k, v in result["metrics"].items()}
        done = metrics["returned_episode"].astype(bool)
        lengths = metrics["returned_episode_lengths"]
        short = np.argwhere(done & (lengths < run["max_steps"]))
        expected = next(r for r in run["results"] if r["agent"] == idx)
        if (int(done.sum()), len(short), float(lengths[-1].mean())) != (
                expected["training_episodes"], expected["sublimit_training_episodes"],
                expected["final_mean_returned_episode_length"]):
            raise ValueError("Episode statistics changed in replay")
        archived = {tuple(c["gates"]): c for c in trace["circuits"]}
        seen = Counter()
        hits = []
        for end, col in short:
            start = int(end + 1 - lengths[end, col])
            if start < 0 or (start and not done[start-1, col]) or done[start:end, col].any():
                raise ValueError("Bad rollout boundary")
            path = tuple(names[a] for a in metrics["action"][start:end+1, col])
            seen[path] += 1
            c = archived[path]
            if not (c["physics_pass"] and c["two_qubit_gates"] == 11 and c["used_flags"] == 1):
                continue
            decisions = []
            for t in range(start, end+1):
                decisions.append(dict(update=1+t//cfg["NUM_STEPS"], top=names[metrics["top"][t,col]],
                                      rank=int(metrics["rank"][t,col]), p=float(metrics["p"][t,col]),
                                      p_top=float(metrics["p_top"][t,col])))
            hits.append(dict(environment=int(col), start_step_per_env=start+1, gates=path, decisions=decisions))
        if seen != Counter({path: c["occurrences"] for path, c in archived.items()}):
            raise ValueError("Early-ending circuits changed in replay")
        greedy = candidate(env, network, params, run["seed"])
        if "gates" in expected and greedy["gates"] != expected["gates"]:
            raise ValueError("Final greedy circuit changed in replay")
        weights = outdir / f"agent-{idx}.msgpack"
        weights.write_bytes(serialization.to_bytes(params))
        report = dict(agent=idx, replay_steps=run["steps_per_agent"], additional_independent_trials=0,
                      same_archived_episodes=sum(seen.values()), final_lengths=lengths[-1].tolist(),
                      matched_resources=hits, final_greedy=greedy, weights_sha256=digest(weights))
        (outdir / f"replay-{idx}.json").write_text(json.dumps(report, indent=2) + "\n")
        print(f"Recovered agent {idx}: {len(short)} archived circuits, {len(hits)} resource matches", flush=True)


def follow_policy(env, logits_for, step, forced=None):
    """Evaluate the archived prefix on the real state, then let the frozen policy act."""
    forced = forced or {}
    key = jax.random.PRNGKey(0)
    obs, state = env.reset_env(key, None)
    rows = []
    for i in range(1, env.max_steps + 1):
        logits = logits_for(obs)
        action = (env.action_string.index(forced[i]) if i in forced
                  else int(jnp.argmax(jax.nn.softmax(logits))))
        choice = decision(logits, jnp.asarray(action))
        obs_hash = hashlib.sha256(np.asarray(obs).tobytes()).hexdigest()
        obs, state, _, done, _ = step(key, state, action, None)
        rows.append(dict(step=i, obs_sha256=obs_hash, gate=env.action_string[action],
                         top=env.action_string[int(choice["top"])], rank=int(choice["rank"]),
                         p=float(choice["p"]), p_top=float(choice["p_top"]),
                         distance=float(state.previous_distance), fault=float(state.previous_flagged_errors),
                         ancilla=float(state.previous_product_ancilla), done=bool(done)))
        if done:
            break
    return rows


def departures(gates, decisions):
    return [i for i, (gate, row) in enumerate(zip(gates, decisions, strict=True), 1) if gate != row["top"]]


def compare_paths(env, follow, replay):
    greedy = follow()
    if [r["gate"] for r in greedy] != replay["final_greedy"]["gates"]:
        raise ValueError("Restored policy differs from archived greedy rollout")
    paths = []
    for hit in replay["matched_resources"]:
        gates = hit["gates"]
        rows = follow(dict(enumerate(gates, 1)))
        if [r["gate"] for r in rows] != gates or not rows[-1]["done"] or len(rows) >= env.max_steps:
            raise ValueError("A forced successful path did not terminate at its archived length")
        paths.append(dict(environment=hit["environment"], start_step_per_env=hit["start_step_per_env"],
                          discovery_off_greedy_steps=departures(gates, hit["decisions"]),
                          frozen_off_greedy_steps=departures(gates, rows), frozen_path=rows))
    return greedy, paths


def sample_frozen(env, network, params, key, episodes=1024, batch=32):
    """Use only the first completed episode from each independent evaluation key."""
    def rollout(episode_key):
        obs, state = env.reset_env(episode_key, None)
        def sample_step(carry, action_key):
            obs, state = carry
            policy, _ = network.apply(params, obs)
            action = policy.sample(seed=action_key)
            obs, state, _, done, _ = env.step_env(action_key, state, action, None)
            return (obs, state), (action, done)
        _, result = jax.lax.scan(sample_step, (obs, state), jax.random.split(episode_key, env.max_steps))
        return result

    sample = jax.jit(jax.vmap(rollout))
    keys = jax.random.split(key, episodes)
    early = Counter()
    for start in range(0, episodes, batch):
        actions, done = map(np.asarray, sample(keys[start:start+batch]))
        if not done.any(axis=1).all():
            raise ValueError("Episode length cap did not terminate rollout")
        for row, length in zip(actions, done.argmax(axis=1) + 1):
            if length < env.max_steps:
                early[tuple(env.action_string[a] for a in row[:length])] += 1
    circuits = []
    for gates, count in early.items():
        ops = [stim.Circuit(g.replace("-", " ")) for g in gates]
        checks = evaluate_axis(ops, [s[1:] for s in TARGET[1:]], "0", "Z", css=True)
        circuits.append(dict(gates=gates, count=count, physics_pass=bool(accepted(checks)),
                             two_qubit_gates=sum(len(g.split("-")) == 3 for g in gates), flags=len(checks["flags"])))
    valid = [r for r in circuits if r["physics_pass"]]
    return dict(episodes=episodes, early=sum(early.values()), physics_pass=sum(r["count"] for r in valid),
                same_resources=sum(r["count"] for r in valid if (r["two_qubit_gates"], r["flags"]) == (11, 1)),
                circuits=circuits)


def evaluate(run, outdir, env, network):
    evaluation_seed = 20261211
    step = jax.jit(env.step_env)
    result = dict(evaluation_seed=evaluation_seed, max_steps=run["max_steps"], threshold=run["threshold"],
                  sampling_rule="one first episode per fresh key, categorical actions, frozen final weights",
                  agents=[])
    for idx in (3, 6):
        replay = json.loads((outdir / f"replay-{idx}.json").read_text())
        weights = outdir / f"agent-{idx}.msgpack"
        if digest(weights) != replay["weights_sha256"]:
            raise ValueError("Stored weights do not match replay")
        params = serialization.msgpack_restore(weights.read_bytes())
        logits_for = jax.jit(lambda obs: network.apply(params, obs)[0].logits)
        def follow(forced=None):
            return follow_policy(env, logits_for, step, forced)
        greedy, paths = compare_paths(env, follow, replay)
        nearest = max(paths, key=lambda p: p["frozen_off_greedy_steps"][0])
        overrides = {i: nearest["frozen_path"][i-1]["gate"] for i in nearest["frozen_off_greedy_steps"]}
        first, forced_gate = next(iter(overrides.items()))
        switched = follow({first: forced_gate})
        restored_path = follow(overrides)
        if restored_path != nearest["frozen_path"]:
            raise ValueError("Overriding the off-greedy actions did not recover the original path")
        key = jax.random.fold_in(jax.random.PRNGKey(evaluation_seed), idx)
        sampled = sample_frozen(env, network, params, key)
        result["agents"].append(dict(agent=idx, weights_sha256=digest(weights), greedy=greedy, paths=paths,
                                     switched_step=first, switched_gate=forced_gate, switched=switched,
                                     recovered_path_off_greedy_steps=list(overrides),
                                     recovered_path_length=len(restored_path),
                                     sampled=sampled))
        print(f"Frozen agent {idx}: {sampled['early']} early, {sampled['same_resources']} at table resources", flush=True)
    (outdir / "comparison.json").write_text(json.dumps(result, indent=2) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=["recover", "evaluate"])
    parser.add_argument("--upstream", type=Path, required=True)
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    tree = args.upstream.resolve()
    revision = subprocess.check_output(["git", "-C", str(tree), "rev-parse", "HEAD"], text=True).strip()
    run = json.loads((args.run_dir / "ppo.json").read_text())
    if run["upstream"] != revision or revision != REVISION or subprocess.run(
            ["git", "-C", str(tree), "diff", "--quiet", "HEAD", "--", "rlftqc"]).returncode:
        raise ValueError("The diagnosis requires the original upstream revision")
    sys.path.insert(0, str(tree))
    from rlftqc import agents
    from rlftqc.ft_logical_state_preparation import FTLogicalStatePreparation
    from rlftqc.simulators import CliffordGates
    gates = CliffordGates(8)
    env = FTLogicalStatePreparation(TARGET, gates=[gates.h, gates.s, gates.cz, gates.cx],
                                    ignore_z_errors=True, max_steps=run["max_steps"], threshold=run["threshold"]).env
    env.action_errors, _ = fault_table(env)
    env.count_flagged_errors = steane_flag_score
    network = agents.ActorCritic(env.num_actions, activation=run["config"]["ACTIVATION"])
    if args.stage == "recover":
        args.output.mkdir(parents=True, exist_ok=False)
        traces = json.loads((args.run_dir / "training-traces-3-6.json").read_text())["results"]
        recover(run, traces, args.output, env, network, agents)
    else:
        evaluate(run, args.output, env, network)


if __name__ == "__main__":
    main()
