"""Rescore the four published differentiator finalists per condition of revised Fig. 4."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import hashlib
from importlib.metadata import version
import json
import multiprocessing
from pathlib import Path
import platform
import sys
import time

import numpy as np

TOLERANCE = 1e-6
COMMIT = "ad938ca8c7643891f7e21e0e93caba17471b89c9"


def compare_test(policy, archive, previous, seeds):
    """Read held-out results only after matching the selected candidate to the policy."""
    fields = ("seeds", "retained", "energy20")
    with np.load(previous / (policy["id"] + ".npz")) as replay:
        original = [archive[policy["id"] + "/" + k] for k in fields]
        local = [replay[k] for k in fields]
    for record in (original, local):
        np.testing.assert_array_equal(record[0], seeds)
    result = {}
    for name, record in (("author", original), ("previous_simulation", local)):
        retained = record[1]
        result[name] = {"energy_uK": float(record[2][retained].mean()),
                        "retention_pct": 100 * float(retained.mean())}
    result["delta"] = {k: result["previous_simulation"][k] - v for k, v in result["author"].items()}
    return result


def readout_diagnostic(parameters):
    """Re-encode the same seven observed windows with each panel's calibration."""
    from src.evaluation.benchmark_controllers import BenchmarkEnv
    from src.evaluation.fig4 import SCENARIOS, load_controller
    calibrations = {}
    for name, options in SCENARIOS.items():
        env = BenchmarkEnv(**options)
        try:
            calibrations[name] = dict(axial_uK=env.temperature*1e6, radial_uK=env.radial_temperature*1e6,
                                      detuning_MHz=env.cavity_probe_atom_detuning/(2*np.pi*1e6),
                                      window_us=env.t_step*1e6, efficiency=env.photon_detection_efficiency,
                                      count_min=env.expected_min_photon_number,
                                      count_max=env.expected_max_photon_number,
                                      divisor=env.expected_max_photon_number-env.expected_min_photon_number)
        finally:
            env.close()
    policy = {"family": "differentiator", "parameters": parameters}
    controller = load_controller(policy)
    env = BenchmarkEnv(**SCENARIOS["nominal"])
    try:
        observation, _ = env.reset(seed=330001)
        for _ in range(14):
            action, _ = controller.predict(observation)
            observation, _, terminated, truncated, _ = env.step(action)
            if terminated or truncated:
                raise ValueError("Diagnostic episode ended before the fixed window")
        counts = np.array(env.total_count_list[-7:])
    finally:
        env.close()

    by_calibration = {}
    for name, calibration in calibrations.items():
        stacked = observation.copy()
        normalized = (counts-calibration["count_min"])/calibration["divisor"] - 0.5
        stacked[1::4] = normalized
        if name == "nominal":
            np.testing.assert_allclose(stacked[1::4], observation[1::4], atol=1e-6, rtol=0)
        action, _ = load_controller(policy).predict(stacked)
        by_calibration[name] = {"centered_counts": stacked[1::4].tolist(),
                                "requested_depth_fraction": ((float(action[0])+1)/2)**2}
    delta = by_calibration["hot_delta12p5"]["requested_depth_fraction"] - by_calibration["nominal"]["requested_depth_fraction"]
    return {"settings": calibrations, "seed": 330001, "source": "nominal trajectory, steps 8-14 (one-based)",
            "counts": counts.tolist(), "reset_filter_on_same_seven_bins": by_calibration,
            "hot_minus_nominal_requested_depth_fraction": delta}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--previous-evaluations", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    source = args.source.resolve()
    sys.path.insert(0, str(source))
    from scripts.tune_fig4 import CHUNK, STAGES, run_chunk
    from src.evaluation.fig4 import SCENARIOS, manifest
    from src.rl_env.noise_covariance import MODEL_VERSION
    started = time.monotonic()
    info = manifest()
    data = source / "data/source_data_fig4"
    tuning = json.loads((data / "tuning.json").read_text())
    if tuning["noise_model"] != MODEL_VERSION or info["noise_model"] != MODEL_VERSION:
        raise ValueError("Noise model mismatch")
    _, first, n = STAGES[-1]
    seeds = list(range(first, first+n))
    assert (first, n, tuning["searches"]) == (330001, 256, 4)
    previous_seeds = np.arange(info["seed_start"], info["seed_start"] + info["episodes"])
    assert not set(seeds).intersection(previous_seeds)
    args.output.mkdir(parents=True, exist_ok=False)
    tasks, owners = [], []
    rewards = {}
    for name in SCENARIOS:
        reference = tuning["selected"][name]["differentiator"]
        assert len(reference["search_parameters"]) == tuning["searches"]
        for i, params in enumerate(reference["search_parameters"]):
            rewards[name, i] = []
            for start in range(0, n, CHUNK):
                tasks.append(("differentiator", name, params, seeds[start:start+CHUNK]))
                owners.append((name, i))
    with ProcessPoolExecutor(args.workers, mp_context=multiprocessing.get_context("spawn")) as pool:
        for owner, chunk in zip(owners, pool.map(run_chunk, tasks)):
            rewards[owner].extend(chunk)
    np.savez_compressed(args.output/"validation-rewards.npz", seeds=seeds,
                        **{f"{name}_{i}": values for (name, i), values in rewards.items()})
    metrics = {}
    with np.load(data/"evaluations.npz") as archive:
        for name in SCENARIOS:
            reference = tuning["selected"][name]["differentiator"]
            candidates = []
            for i, original in enumerate(reference["search_rewards"]):
                values = rewards[name, i]
                assert len(values) == n and np.isfinite(values).all()
                mean = float(np.mean(values))
                candidates.append({"index": i, "parameters": reference["search_parameters"][i],
                                   "author_reward": original, "local_reward": mean, "delta": mean-original})
            selected = max(candidates, key=lambda c: c["local_reward"])
            policy = next(p for p in info["policies"] if p["scenario"] == name and p["family"] == "differentiator")
            matched = selected["parameters"] == policy["parameters"]
            passed = (selected["index"] == reference["search"] and matched
                      and all(abs(c["delta"]) <= TOLERANCE for c in candidates))
            metrics[name] = {"candidates": candidates, "author_index": reference["search"],
                             "local_index": selected["index"], "passed": passed,
                             "frozen_policy_id": policy["id"] if matched else None}
            if matched:
                metrics[name]["held_out"] = compare_test(policy, archive, args.previous_evaluations, previous_seeds)
    nominal = metrics["nominal"]
    diagnostic = readout_diagnostic(nominal["candidates"][nominal["local_index"]]["parameters"])
    files = ["data/source_data_fig4/tuning.json", "data/source_data_fig4/manifest.json",
             "data/source_data_fig4/evaluations.npz", "scripts/tune_fig4.py", "scripts/evaluate_fig4.py",
             "src/evaluation/fig4.py", "src/evaluation/benchmark_controllers.py",
             "src/rl_env/environment.py", "src/rl_env/noise_covariance.py"]
    run = {"status": "passed" if all(r["passed"] for r in metrics.values()) else "partial",
           "paper_reproduced": False, "source": f"https://github.com/math2peters/deep_RL_cavity_feedback_cooling/tree/{COMMIT}",
           "scope": "Final selection among four archived search winners in each revised Fig. 4 condition.",
           "command": ('python scripts/peters_differentiator_selection.py --source "$AUTHOR_REPO" '
                       '--previous-evaluations results/cavity-full-20261102/evaluations '
                       f'--output "$OUT" --workers {args.workers}'),
           "criterion": "All eight absolute mean reward differences <= 1e-6 and both selected indices match.",
           "episodes_per_candidate": n, "seed_range": [first, seeds[-1]], "episodes_simulated": len(rewards)*n,
           "prior_test_seed_range": [int(previous_seeds[0]), int(previous_seeds[-1])],
           "workers": args.workers, "noise_model": MODEL_VERSION, "python": platform.python_version(),
           "platform": platform.platform(), "elapsed_seconds": round(time.monotonic()-started, 3),
           "packages": {p: version(p) for p in ("numpy", "scipy", "numba", "sdeint", "gymnasium", "torch", "stable-baselines3")},
           "source_sha256": {k: hashlib.sha256((source/k).read_bytes()).hexdigest() for k in files}}
    for name, content in (("metrics", {"selection": metrics, "readout_diagnostic": diagnostic}), ("run", run)):
        (args.output/(name+".json")).write_text(json.dumps(content, indent=2, allow_nan=False)+"\n")
    print(run["status"], run["elapsed_seconds"], flush=True)


if __name__ == "__main__":
    main()
