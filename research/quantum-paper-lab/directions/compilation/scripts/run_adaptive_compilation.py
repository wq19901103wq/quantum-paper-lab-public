"""Train a small PPO/GINE pass selector and compare it with author compilers.

This is a bounded reference for arXiv:2601.21629, not its full reproduction.
Run through the research repository's run_experiment.py for source versions
and environment records. --smoke is a short direct profiling run.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import time

import numpy as np
import torch
from pytket import Circuit
from stable_baselines3 import PPO
from stable_baselines3.common.callbacks import BaseCallback

from adaptive_compilation import CompilationEnv, CircuitGINE, default_compiler, load_author, paper_actions
from circuit_tasks import make_dataset, two_qubit_count, unitary_error

PPO_SETTINGS = dict(learning_rate=3.36e-4, n_steps=128, batch_size=64, n_epochs=3,
                    gamma=.952, gae_lambda=.938, clip_range=.2, ent_coef=.01,
                    vf_coef=.5, max_grad_norm=.5)


class TrainingProgress(BaseCallback):
    """Keep sparse progress snapshots without logging circuits on every step."""

    def __init__(self):
        """Initialise elapsed-time and episode-return accumulation."""
        super().__init__()
        self.started = time.perf_counter()
        self.snapshots, self.returns = [], []
        self.current_return = 0.0

    def _on_step(self):
        """Record training rewards for the single CPU environment every 128 steps."""
        self.current_return += float(self.locals["rewards"][0])
        if self.locals["dones"][0]:
            self.returns.append(self.current_return)
            self.current_return = 0.0
        if self.num_timesteps % 128 == 0:
            snapshot = dict(steps=self.num_timesteps, episodes=len(self.returns),
                            recent_mean_return=float(np.mean(self.returns[-32:])) if self.returns else None,
                            seconds=time.perf_counter() - self.started)
            self.snapshots.append(snapshot)
            print(json.dumps(snapshot), flush=True)
        return True


def compile_policy(model, env, circuit):
    """Greedy policy rollout returning final circuit, actions and stopping reason."""
    observation, _ = env.reset(options={"circuit": circuit})
    if two_qubit_count(circuit) == 0:
        return env.circuit, [], "zero_gates"
    sequence = []
    while True:
        action, _ = model.predict(observation, deterministic=True)
        observation, _, terminated, truncated, info = env.step(action)
        sequence.append(env.actions[int(action)].name)
        if terminated or truncated:
            return env.circuit, sequence, info["stop_reason"]


def measure(record, method, compile_function):
    """Time compilation, then compute exact semantics and native two-qubit counts.

    get_unitary and JSON serialisation are outside compilation time. Zero-count
    inputs have a null removal fraction, so they do not change aggregate means.
    Every output circuit and negative reduction is retained.
    """
    circuit = Circuit.from_dict(record["circuit"])
    initial_unitary = circuit.get_unitary()
    before = two_qubit_count(circuit)
    start = time.perf_counter()
    if before:
        output, actions, reason = compile_function(circuit)
    else:
        output, actions, reason = circuit.copy(), [], "zero_gates"
    seconds = time.perf_counter() - start
    error = unitary_error(initial_unitary, output.get_unitary())
    if error > 1e-8:
        raise RuntimeError(f"{record['id']}/{method} changed the unitary: {error}")
    after = two_qubit_count(output)
    return dict(circuit_id=record["id"], split=record["split"], family=record["family"],
                method=method, gates_before=before, gates_after=after,
                fraction_removed=(before - after) / before if before else None,
                seconds=seconds, max_unitary_error=error, actions=actions,
                stop_reason=reason, output_circuit=output.to_dict())


def summarise(rows):
    """Aggregate each split/method equally over circuits; exclude zero denominators."""
    summaries = []
    for split, method in sorted({(r["split"], r["method"]) for r in rows}):
        group = [r for r in rows if r["split"] == split and r["method"] == method]
        fractions = [r["fraction_removed"] for r in group if r["fraction_removed"] is not None]
        summaries.append(dict(split=split, method=method, count=len(group),
                              mean_fraction_removed=float(np.mean(fractions)) if fractions else None,
                              median_fraction_removed=float(np.median(fractions)) if fractions else None,
                              regressions=sum(r["gates_after"] > r["gates_before"] for r in group),
                              median_seconds=float(np.median([r["seconds"] for r in group])),
                              total_seconds=sum(r["seconds"] for r in group),
                              max_unitary_error=max(r["max_unitary_error"] for r in group),
                              actions=dict(Counter(a for r in group for a in r["actions"]))))
    return summaries


def main():
    """Create disjoint data, run fixed baselines, train each seed and archive results.

    All seeds are reported; validation is diagnostic only and never selects a
    seed or checkpoint. OOD changes width and depth together. CPU threading is
    fixed at one to avoid small-graph thread overhead and improve repeatability.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--upstream", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args()
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    compilers, reward, search = load_author(args.upstream)
    actions = paper_actions(compilers)
    counts = dict(train=4, validation=4, test=4, ood=4) if args.smoke else dict(train=64, validation=16, test=32, ood=16)
    steps, seeds = (128, [7]) if args.smoke else (2048, [7, 19, 43])
    args.output.parent.mkdir(parents=True, exist_ok=True)
    if args.output.exists():
        raise FileExistsError(args.output)
    data = make_dataset(compilers.RLRebase(), counts)
    data.append(dict(id="edge-zero", split="edge", family="zero", seed=None,
                     n_qubits=3, circuit=Circuit(3).Rz(.3, 0).to_dict()))
    with (args.output.parent / "circuits.json").open("x") as stream:
        json.dump(data, stream, indent=2)
    training = [Circuit.from_dict(r["circuit"]) for r in data if r["split"] == "train"]
    evaluation = [r for r in data if r["split"] != "train"]
    fixed = {"full_peephole": compilers.RebaseFullPeephole(),
             "default_2": default_compiler(compilers, 2),
             "default_3": default_compiler(compilers, 3)}
    rows, training_runs = [], []
    for name, compiler in fixed.items():
        for record in evaluation:
            rows.append(measure(record, name, lambda c: (compiler.apply(c), [name], "fixed_pass")))
        print(f"Finished {name}", flush=True)
    for name, depth, width in [("greedy_depth1", 1, 1), ("beam_depth2_width2", 2, 2)]:
        def compile_search(circuit):
            """Author max_steps includes step zero; expose literal depth locally."""
            _, output, sequence = search(circuit, depth - 1, actions, width, reward)
            return output, [action.name for action in sequence], "search_depth"
        for record in evaluation:
            rows.append(measure(record, name, compile_search))
        print(f"Finished {name}", flush=True)
    for seed in seeds:
        train_env = CompilationEnv(training, actions, reward)
        eval_env = CompilationEnv(training, actions, reward, training=False)
        model = PPO("MultiInputPolicy", train_env, seed=seed, device="cpu", verbose=0,
                    policy_kwargs=dict(features_extractor_class=CircuitGINE,
                                       share_features_extractor=False,
                                       net_arch=dict(pi=[128], vf=[128])), **PPO_SETTINGS)
        for stage in ("untrained", "trained"):
            if stage == "trained":
                progress = TrainingProgress()
                start = time.perf_counter()
                model.learn(total_timesteps=steps, callback=progress)
                elapsed = time.perf_counter() - start
                model.save(args.output.parent / f"ppo-seed{seed}.zip")
                training_runs.append(dict(seed=seed, steps=model.num_timesteps, seconds=elapsed,
                                          episodes=len(progress.returns), snapshots=progress.snapshots))
            for record in evaluation:
                rows.append(measure(record, f"ppo_{stage}_{seed}", lambda c: compile_policy(model, eval_env, c)))
            print(f"Finished PPO {stage} seed {seed}", flush=True)
        train_env.close()
        eval_env.close()
    result = dict(scope="Author passes/reward/search plus local PPO/GINE on small generated circuits",
                  paper_reproduced=False, config=dict(counts=counts, seeds=seeds, training_steps=steps,
                  ppo=PPO_SETTINGS, graph_layers=4, hidden=128, max_steps=8, patience=3,
                  non_stop_penalty=.013, training_envs=1, threads=1, offline_device="H2-1",
                  default_compiler_layout="skip FlattenRelabelRegistersPass; keep input wires",
                  validation_usage="diagnostic only; no selection", inference="deterministic argmax"),
                  action_names=[a.name for a in actions], training=training_runs,
                  summary=summarise(rows), records=rows)
    with args.output.open("x") as stream:
        json.dump(result, stream, indent=2)
    print(json.dumps({"records": len(rows), "training_seconds": sum(r["seconds"] for r in training_runs)}), flush=True)


if __name__ == "__main__":
    main()
