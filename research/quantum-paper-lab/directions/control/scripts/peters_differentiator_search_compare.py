"""Compare from-scratch classical controller searches and held-out tests to revised Fig. 4."""
import argparse
import hashlib
from importlib.metadata import version
import json
import os
from pathlib import Path
import platform
import subprocess
import sys

import numpy as np
from scipy.stats import qmc

COMMIT = "ad938ca8c7643891f7e21e0e93caba17471b89c9"
STAGES = (("coarse", 256, 320001, 24), ("refined1", 80, 325001, 64),
          ("refined2", 64, 325001, 64), ("refined3", 64, 325001, 64),
          ("validation", 12, 330001, 256))
TOLERANCE = 1e-6


def read_json(path):
    return json.loads(path.read_text())


def check_candidates(stages, repeat, controller):
    dimension = 6 if controller == "kalman" else 4
    phase = {"kalman": 2, "particle": 0}.get(controller)
    sobol = qmc.Sobol(dimension, scramble=True, seed=83126 + repeat).random_base2(8)
    np.testing.assert_array_equal([r["unit"] for r in stages["coarse"]], sobol)
    rng = np.random.default_rng(93126 + repeat)
    ranked_pool = stages["coarse"]
    refined = []
    phase_wraps = 0
    for i, width in enumerate((0.06, 0.03, 0.015), 1):
        leaders = sorted(ranked_pool, key=lambda r: -r["reward"])[:16]
        expected = [r["unit"] for r in leaders] if i == 1 else []
        for leader in leaders:
            for _ in range(4):
                u = leader["unit"] + rng.normal(0, width, dimension)
                if phase is not None:
                    phase_wraps += int(not 0 <= u[phase] < 1)
                    u[phase] %= 1
                expected.append(np.clip(u, 0, 1))
        rows = stages[f"refined{i}"]
        np.testing.assert_array_equal([r["unit"] for r in rows], expected)
        refined.extend(rows)
        ranked_pool = refined
    return refined, phase_wraps


def search_result(folder, repeat, noise_model, controller):
    from scripts.tune_fig4 import decode

    stages, counts = {}, {}
    for name, n, seed, episodes in STAGES:
        records = [json.loads(line) for line in (folder / f"{name}.jsonl").read_text().splitlines()]
        assert len(records) == n, f"{folder}/{name}: incomplete stage"
        for row in records:
            assert (row["episodes"], row["seed_start"], row["noise_model"]) == (episodes, seed, noise_model)
            assert row["parameters"] == decode(row["unit"], controller, folder.parent.parent.name)
            rewards = row["rewards"]
            assert len(rewards) == episodes and np.isfinite(rewards).all()
            assert row["reward"] == np.mean(rewards)
        stages[name] = records
        counts[name] = sum(len(r["rewards"]) for r in records)
    refined, phase_wraps = check_candidates(stages, repeat, controller)
    top12 = sorted(refined, key=lambda r: -r["reward"])[:12]
    validation = stages["validation"]
    assert [r["unit"] for r in top12] == [r["unit"] for r in validation]
    winner = max(validation, key=lambda r: r["reward"])
    assert winner == read_json(folder / "summary.json")["selected"]
    return winner, validation.index(winner) + 1, validation[0]["reward"], counts, phase_wraps


def test_result(directory, reference, policies, expected_seeds, noise_model):
    from src.evaluation.fig4 import FIELDS, metric_mean, validate_record

    groups = {"author": [], "local": []}
    by_policy = {}
    for policy in policies:
        policy_id = policy["id"]
        path = directory / f"{policy_id}.npz"
        author = {k: reference[f"{policy_id}/{k}"] for k in FIELDS}
        with np.load(path) as record:
            assert record["noise_model"].item() == noise_model
            local = {k: record[k] for k in FIELDS}
        for label, record in (("author", author), ("local", local)):
            validate_record(record, expected_seeds)
            groups[label].append(record)
        by_policy[policy_id] = {
            "parameters": policy["parameters"], "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "episodes": len(expected_seeds), "retained": int(local["curve_n"]),
            "arrays_equal_including_nan": {k: bool(np.array_equal(author[k], local[k], equal_nan=True)) for k in FIELDS}}
    result = {}
    for label, records in groups.items():
        energy, energy_se = metric_mean(records, "energy")
        retention, retention_se = metric_mean(records, "retention")
        result[label] = {"retained": sum(int(r["curve_n"]) for r in records), "episodes": len(records)*len(expected_seeds),
                         "retention_pct": retention, "retention_se_pp": retention_se,
                         "energy_uK": energy, "energy_se_uK": energy_se}
    result["local_minus_author"] = {k: result["local"][k] - v for k, v in result["author"].items()}
    result["arrays_equal_including_nan"] = {k: all(p["arrays_equal_including_nan"][k] for p in by_policy.values())
                                            for k in FIELDS}
    if len(policies) > 1:
        result["by_filter"] = by_policy
    return result, groups


def compare_hot_curve(output, groups, controller):
    from matplotlib.figure import Figure
    from src.evaluation.fig4 import cooling_curve

    t, paper_mean, paper_se = cooling_curve(groups["author"])
    rerun_t, mean, se = cooling_curve(groups["local"])
    np.testing.assert_array_equal(t, rerun_t)
    assert len(t) == 100
    fig = Figure(figsize=(7.0, 3.7), layout="constrained")
    ax = fig.subplots()
    ax.fill_between(t, paper_mean - paper_se, paper_mean + paper_se,
                    color="#c7dced", label="Paper ±1 SE")
    ax.plot(t, mean, color="#156c58", lw=1.8, label="Selected controller")
    ax.plot(t, paper_mean, ls="none", marker="o", ms=4, markevery=5, mfc="white",
            mec="#204567", label="Paper mean (every 5th point)")
    ax.set(xlabel="Time after feedback starts (ms)", ylabel="Mean axial energy (µK)",
           title=f"Fig. 4c · {controller.capitalize()} at 800 µK and +12.5 MHz", xlim=(0, t[-1]))
    ax.spines[["right", "top"]].set_visible(False)
    ax.legend(frameon=False)
    fig.savefig(output / "hot-cooling-curve.png", dpi=180)
    comparison = {"points": len(t), "time_ms": [float(t[0]), float(t[-1])],
                  "max_abs_mean_delta_uK": float(np.max(np.abs(mean - paper_mean))),
                  "max_abs_se_delta_uK": float(np.max(np.abs(se - paper_se)))}
    if controller == "particle":
        comparison["pointwise"] = {
            "time_ms": t.tolist(),
            "author_mean_uK": paper_mean.tolist(), "local_mean_uK": mean.tolist(),
            "author_se_uK": paper_se.tolist(), "local_se_uK": se.tolist(),
            "local_minus_author_mean_uK": (mean - paper_mean).tolist(),
            "local_minus_author_se_uK": (se - paper_se).tolist(),
        }
    return comparison


def particle_evaluations(source, output, previous, scenario, frozen, selected, seeds, noise_model):
    from src.evaluation.fig4 import validate_record

    filter_seeds = [41026, 51026, 61026, 71026, 81026]
    assert [p["parameters"]["filter_seed"] for p in selected] == filter_seeds
    script = source / "scripts/evaluate_fig4.py"
    if previous and selected == frozen:
        run = read_json(previous / "run.json")
        array_log = read_json(previous / "array-comparison.json")
        assert run["source"]["commit"] == array_log["source_commit"] == COMMIT
        assert run["script_sha256"] == hashlib.sha256(script.read_bytes()).hexdigest()
        assert run["status"] == "passed" and run["exit_code"] == 0 and "--tuning" not in run["command"]
        checksums = {r["id"]: r["sha256"] for r in array_log["records"]}
        directory = previous / "evaluations"
        for policy in selected:
            path = directory / (policy["id"] + ".npz")
            assert hashlib.sha256(path.read_bytes()).hexdigest() == checksums[policy["id"]]
            with np.load(path) as record:
                assert record["noise_model"].item() == noise_model
                validate_record(record, seeds)
        return directory, {"kind": "reused_independent_frozen_test", "run": os.path.relpath(previous, output)}

    directory = output / "evaluations"
    command = [sys.executable, str(script), "--scenario", scenario, "--controller", "particle",
               "--tuning", str(output / "tuning.json"), "--episodes", str(len(seeds)), "--seed-start", str(seeds[0]),
               "--workers", "5", "--output-dir", str(directory)]
    subprocess.run(command, check=True)
    return directory, {"kind": "new_test", "command": command}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path, help="Author repository at the pinned commit")
    parser.add_argument("--output", required=True, type=Path, help="Completed tuning and evaluation directory")
    parser.add_argument("--controller", choices=("differentiator", "kalman", "particle"), default="differentiator")
    parser.add_argument("--previous-particle-run", type=Path, help="Use a verified frozen test only when selected parameters match")
    args = parser.parse_args()
    controller = args.controller
    sys.path.insert(0, str(args.source.resolve()))
    from src.evaluation.fig4 import selected_policies

    data = args.source / "data/source_data_fig4"
    manifest = read_json(data / "manifest.json")
    for name in ("evaluations.npz", "tuning.json"):
        assert hashlib.sha256((data / name).read_bytes()).hexdigest() == manifest["files_sha256"][name]
    tuning = args.output / "tuning.json"
    reference, local = read_json(data / "tuning.json"), read_json(tuning)
    test_policies = selected_policies(tuning, families=[controller])
    plotted = read_json(args.source / "outputs/Fig4.json")
    for key in ("noise_model", "stages", "objective", "searches", "candidates"):
        assert reference[key] == local[key], key
    noise_model = local["noise_model"]
    assert local["searches"] == 4 and manifest["noise_model"] == noise_model
    assert (manifest["seed_start"], manifest["episodes"]) == (3000000, 1000)
    seeds = np.arange(manifest["seed_start"], manifest["seed_start"] + manifest["episodes"])
    conditions = {}
    search_episodes = 0
    new_tests = reused_tests = 0
    with np.load(data / "evaluations.npz") as archive:
        for scenario in ("nominal", "hot_delta12p5"):
            target = reference["selected"][scenario][controller]
            selection = local["selected"][scenario][controller]
            rows = []
            for i in range(local["searches"]):
                folder = args.output / scenario / controller / f"search{i}"
                winner, rank, leader_reward, counts, wraps = search_result(folder, i, noise_model, controller)
                assert winner["parameters"] == selection["search_parameters"][i]
                assert winner["reward"] == selection["search_rewards"][i]
                params, original = winner["parameters"], target["search_parameters"][i]
                assert params.keys() == original.keys()
                if "scenario" in params:
                    assert original["scenario"] == params["scenario"] == scenario
                original_reward = target["search_rewards"][i]
                rows.append({"repeat": i+1, "author_parameters": original, "local_parameters": params,
                             "parameter_delta": {k: params[k] - v for k, v in original.items() if k != "scenario"},
                             "author_reward": original_reward, "local_reward": winner["reward"],
                             "reward_delta": winner["reward"] - original_reward,
                             "refinement_rank_before_validation": rank,
                             "validation_reward_of_refinement_leader": leader_reward,
                             "validation_gain_over_refinement_leader": winner["reward"] - leader_reward,
                             "episodes_by_stage": counts})
                if controller in ("kalman", "particle"):
                    rows[-1]["wrapped_phase_proposals"] = wraps
                search_episodes += sum(counts.values())
            best = max(rows, key=lambda r: r["local_reward"])
            assert (selection["search"]+1, selection["parameters"], selection["validation_reward"]) == (
                best["repeat"], best["local_parameters"], best["local_reward"])
            frozen = [p for p in manifest["policies"] if p["family"] == controller and p["scenario"] == scenario]
            policies = [p for p in test_policies if p["scenario"] == scenario]
            assert [p["id"] for p in policies] == [p["id"] for p in frozen]
            assert frozen[0]["parameters"] == target["parameters"]
            assert policies[0]["parameters"] == best["local_parameters"]
            directory, origin = args.output / "evaluations", {"kind": "new_test"}
            if controller == "particle":
                directory, origin = particle_evaluations(args.source, args.output, args.previous_particle_run,
                                                         scenario, frozen, policies, seeds, noise_model)
            n_test = len(policies) * len(seeds)
            if origin["kind"] == "new_test":
                new_tests += n_test
            else:
                reused_tests += n_test
            held_out, groups = test_result(directory, archive, policies, seeds, noise_model)
            bars = plotted[scenario][controller]
            for name, mean, se in (("energy", "energy_uK", "energy_se_uK"),
                                   ("retention", "retention_pct", "retention_se_pp")):
                np.testing.assert_allclose([held_out["author"][mean], held_out["author"][se]],
                                           [bars[name]["mean"], bars[name]["bootstrap_se"]], rtol=0, atol=1e-12)
            passed = (all(r["author_parameters"] == r["local_parameters"] and abs(r["reward_delta"]) <= TOLERANCE
                          for r in rows) and best["repeat"] == target["search"]+1
                      and policies == frozen)
            conditions[scenario] = {"searches": rows, "author_repeat": target["search"]+1,
                                    "local_repeat": best["repeat"], "search_passed": passed, "test": held_out}
            if scenario == "hot_delta12p5":
                conditions[scenario]["figure4c"] = compare_hot_curve(args.output, groups, controller)
            if controller == "particle":
                held_out["origin"] = origin
    assert search_episodes == 180224
    search_passed = all(c["search_passed"] for c in conditions.values())
    tests_equal = all(all(c["test"]["arrays_equal_including_nan"].values()) for c in conditions.values())
    passed = search_passed and tests_equal
    run = {"status": "passed" if passed else "failed", "search_passed": search_passed, "held_out_arrays_equal": tests_equal,
           "paper_reproduced": False, "scope": f"From-scratch {controller} tuning and held-out evaluation, revised Fig. 4.",
           "criterion": "All eight winning parameter sets equal, eight absolute reward deltas <= 1e-6, both repeat IDs equal, and held-out source arrays equal.",
           "source": f"https://github.com/math2peters/deep_RL_cavity_feedback_cooling/tree/{COMMIT}",
           "new_tuning_sha256": hashlib.sha256(tuning.read_bytes()).hexdigest(),
           "reference_sha256": {f: manifest["files_sha256"][f] for f in ("evaluations.npz", "tuning.json")},
           "author_script_sha256": {f: hashlib.sha256((args.source / "scripts" / f).read_bytes()).hexdigest()
                                    for f in ("tune_fig4.py", "evaluate_fig4.py")},
           "command": (f'python "$AUTHOR_REPO/scripts/tune_fig4.py" --kinds {controller} --scenarios nominal hot_delta12p5 '
                       '--replicates 4 --workers 10 --output-dir "$OUT" && '
                       f'python "$AUTHOR_REPO/scripts/evaluate_fig4.py" --controller {controller} --tuning "$OUT/tuning.json" '
                       '--episodes 1000 --seed-start 3000000 --workers 2 --output-dir "$OUT/evaluations" && '
                       f'python "$CONTROL/scripts/peters_differentiator_search_compare.py" --controller {controller} --source "$AUTHOR_REPO" --output "$OUT"'),
           "noise_model": noise_model, "objective": local["objective"], "stages": local["stages"],
           "sobol_seeds": list(range(83126, 83130)), "perturbation_seeds": list(range(93126, 93130)),
           "new_search_episodes": search_episodes, "new_test_episodes": new_tests,
           "test_seed_range": [int(seeds[0]), int(seeds[-1])], "python": platform.python_version(),
           "platform": platform.platform(),
           "packages": {p: version(p) for p in ("numpy", "scipy", "numba", "sdeint", "gymnasium", "torch", "stable-baselines3")}}
    if controller == "particle":
        run["reused_test_episodes"] = reused_tests
        run["command"] = ('python "$CONTROL/scripts/peters_particle_search.py" --source "$AUTHOR_REPO" --output "$OUT" && '
                          'python "$CONTROL/scripts/peters_differentiator_search_compare.py" --controller particle '
                          '--source "$AUTHOR_REPO" --output "$OUT"'
                          + (' --previous-particle-run "$PREVIOUS_RUN"' if args.previous_particle_run else ""))
    for name, content in (("metrics", conditions), ("run", run)):
        (args.output / f"{name}.json").write_text(json.dumps(content, indent=2, allow_nan=False) + "\n")
    print(f"Search passed: {search_passed}. Held-out arrays exactly equal: {tests_equal}.")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
