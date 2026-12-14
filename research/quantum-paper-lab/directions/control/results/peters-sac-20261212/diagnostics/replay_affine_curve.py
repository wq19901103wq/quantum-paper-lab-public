"""Pair author and retrained trajectories at out-of-tolerance Fig. 4c time points."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import json
from pathlib import Path
import sys

import numpy as np

OUT = Path(__file__).resolve().parents[1]
SCENARIO = "hot_delta12p5"


def replay(name, *, source, seeds, indices):
    sys.path.insert(0, str(source))
    import torch
    from scripts.evaluate_fig4 import run_episode
    from src.evaluation.benchmark_controllers import BenchmarkEnv
    from src.evaluation.fig4 import DATA, SCENARIOS, WARMUP_BINS, FrozenActor, compact_record

    torch.set_num_threads(1)
    paired = {}
    for label, weights in (("author", DATA / "actors.npz"),
                           ("retrained", OUT / "training" / SCENARIO / name / "actor.npz")):
        controller = FrozenActor(name, weights)
        env = BenchmarkEnv(**SCENARIOS[SCENARIO])
        try:
            episodes = [run_episode(env, controller, seed) for seed in seeds]
        finally:
            env.close()
        retained = np.array([episode[1] for episode in episodes])
        energies = np.array([episode[2] for episode in episodes])
        record = compact_record(seeds, retained, energies)
        if label == "author":
            archive, prefix = DATA / "evaluations.npz", name + "/"
        else:
            archive, prefix = OUT / "evaluations" / (name + ".npz"), ""
        with np.load(archive, allow_pickle=False) as expected:
            for field, value in record.items():
                np.testing.assert_array_equal(value, expected[prefix + field], err_msg=f"{name}/{label}/{field}")
        paired[label] = retained, energies[:, WARMUP_BINS + indices]
        print(f"{name} {label}: {len(seeds)} episodes matched", flush=True)
    return paired


def cohort_counts(a, b):
    return {"both": int((a & b).sum()), "author_only": int((a & ~b).sum()),
            "retrained_only": int((~a & b).sum()), "neither": int((~a & ~b).sum())}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--jobs", type=int, default=2)
    args = parser.parse_args()
    source = args.source.resolve()
    sys.path.insert(0, str(source))
    from src.evaluation.fig4 import FIELDS, WARMUP_BINS, manifest

    info = manifest()
    seeds = np.arange(info["seed_start"], info["seed_start"] + info["episodes"])
    names = [p["id"] for p in info["policies"] if p["scenario"] == SCENARIO and p["family"] == "affine"]
    curve = json.loads((OUT / "metrics.json").read_text())["hot_curves"]["affine"]
    indices = np.flatnonzero(np.abs(curve["delta"]) > curve["tolerance"])
    worker = partial(replay, source=source, seeds=seeds, indices=indices)
    with ProcessPoolExecutor(args.jobs) as pool:
        runs = list(pool.map(worker, names))
    author, retrained = [np.concatenate([r[side][0] for r in runs]) for side in ("author", "retrained")]
    a_energy, r_energy = [np.concatenate([r[side][1] for r in runs]) for side in ("author", "retrained")]
    common = author & retrained
    result = {"scenario": SCENARIO, "family": "affine", "units": "microkelvin",
              "test_seed_range": [int(seeds[0]), int(seeds[-1])], "archive_fields_matched": list(FIELDS),
              "cohorts_by_policy": {name: cohort_counts(r["author"][0], r["retrained"][0])
                                    for name, r in zip(names, runs)},
              "paired_episodes": len(author), "cohorts": cohort_counts(author, retrained), "points": []}
    for col, idx in enumerate(indices):
        a, r = a_energy[:, col], r_energy[:, col]
        a_all, r_all = a[author].mean(), r[retrained].mean()
        a_common, r_common = a[common].mean(), r[common].mean()
        delta = r_all - a_all
        common_delta = r_common - a_common
        composition = (r_all - r_common) - (a_all - a_common)
        np.testing.assert_allclose([a_all, r_all, delta, common_delta + composition],
                                   [curve[key][idx] for key in ("author", "trained", "delta", "delta")],
                                   rtol=0, atol=1e-9)
        result["points"].append({
            "curve_index": int(idx), "energy_index": int(WARMUP_BINS + idx), "time_ms": curve["time_ms"][idx],
            "tolerance": curve["tolerance"][idx], "author_all": a_all, "retrained_all": r_all, "delta": delta,
            "author_common": a_common, "retrained_common": r_common, "common_delta": common_delta,
            "author_only_mean": a[author & ~retrained].mean(), "retrained_only_mean": r[~author & retrained].mean(),
            "cohort_composition_term": composition,
        })
    (OUT / "diagnostics/affine-hot-paired.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    print(result["cohorts"], flush=True)


if __name__ == "__main__":
    main()
