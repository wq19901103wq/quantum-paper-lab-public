"""Compare the complete row-blocked hot affine group to Peters revised Fig. 4."""
import argparse
import json
from pathlib import Path
import shutil
import sys

import numpy as np

import peters_selection as p

FOLDER = p.ROOT / "peters-blocks-20261219"
NAMES = tuple(f"affine_{seed}_{p.HOT}" for seed in p.SEEDS)
KEY = p.HOT + "/affine"


def archive(raw, source, dest):
    """Keep test records, validation rewards and hashes, without any model objects."""
    expected = p.read(FOLDER / "source.json")
    for path, digest in expected["sha256"].items():
        p.require(p.digest(source / path) == digest, f"wrong ad938ca input: {path}")
    sys.path.insert(0, str(source.resolve()))
    from src.evaluation.fig4 import DATA, manifest
    from peters_sac_compare import load_seed
    info = manifest()
    policies = {item["id"]: item for item in info["policies"]}
    logs = {}
    (dest / "evaluations").mkdir(exist_ok=True, parents=True)
    with np.load(DATA / "evaluations.npz") as published, np.load(DATA / "actors.npz") as actors:
        for name in NAMES:
            folder = raw / "training" / p.HOT / name
            config = p.read(folder / "config.json")
            p.require(config["steps"] == 1020000 and config["noise_model"] == "domokos-corrected-v5"
                      and p.digest(folder / "final.zip") == config["checkpoints_sha256"]["final.zip"], name)
            _, _, log = load_seed(policies[name], raw, published, actors,
                                  np.arange(3000000, 3001000), info["noise_model"])
            log["final_sha256"] = config["checkpoints_sha256"]["final.zip"]
            log["validation_sha256"] = p.digest(folder / "evaluations.npz")
            logs[name] = log
            shutil.copyfile(raw / "evaluations" / (name + ".npz"), dest / "evaluations" / (name + ".npz"))
            shutil.copyfile(folder / "evaluations.npz", dest / (name + "_validation.npz"))
    (dest / "seeds.json").write_text(json.dumps(logs, indent=2, allow_nan=False) + "\n")


def validate(folder):
    logs = p.read(folder / "seeds.json")
    p.require(set(logs) == set(NAMES), "expected the five hot affine policies")
    for name in NAMES:
        log = logs[name]
        step = p.selection(log, name, "affine")
        path = folder / (name + "_validation.npz")
        p.require(p.digest(path) == log["validation_sha256"], name)
        with np.load(path, allow_pickle=False) as history:
            np.testing.assert_array_equal(history["timesteps"], np.arange(100000, 1000001, 100000))
            scores = history["results"]
            p.require(scores.shape == (10, 100) and np.isfinite(scores).all(), name)
            np.testing.assert_array_equal(scores.mean(axis=1), log["validation_mean_rewards"])
            p.require(history["timesteps"][scores.mean(axis=1).argmax()] == step, name)
    return logs


def prefix_check(folder):
    """Compare the nine validations before interruption, without selecting on them."""
    from hashlib import sha256
    previous = p.read(FOLDER / "interrupted.json")
    p.require(set(previous) == set(NAMES), "interrupted group")
    comparisons = {}
    for name in NAMES:
        with np.load(folder / (name + "_validation.npz"), allow_pickle=False) as data:
            same = {}
            for k, meta in previous[name]["raw_arrays"].items():
                first = np.ascontiguousarray(data[k][:9])
                same[k] = (str(first.dtype) == meta["dtype"] and list(first.shape) == meta["shape"]
                           and sha256(first.tobytes()).hexdigest() == meta["sha256"])
            comparisons[name] = same
    return comparisons


def rebuild(folder=FOLDER):
    logs = validate(folder)
    result = p.rebuild()
    result["same_validation_prefix"] = prefix_check(folder)
    previous = result["hot_curves"]["affine"]
    result["original_affine"] = dict(bars=result["bars"][KEY],
                                     outside_band_times_ms=previous["outside_band_times_ms"])
    hashes = {r["id"]: r["sha256"] for r in p.read(p.FROZEN / "array-comparison.json")["records"]}
    pairs = []
    for name in NAMES:
        log = logs[name]
        a = p.record(p.FROZEN, name, hashes[name])
        b = p.record(folder, name, log["evaluation_sha256"])
        p.require(b[0].sum() == log["survived"], name)
        np.testing.assert_allclose(np.nanmean(b[1]), log["survivor_energy_546us_uK"], rtol=0, atol=1e-10)
        second, first = sorted(log["validation_mean_rewards"])[-2:]
        result["selection"][name] = dict(step=log["selected_step"], validation_gap=first-second,
            author=int(a[0].sum()), trained=int(b[0].sum()), both=int((a[0] & b[0]).sum()),
            actor_equal_recorded=log["actor_tensors_identical"])
        pairs.append((a, b))
    arrays = [np.array([[pair[side][i] for pair in pairs] for side in range(2)]) for i in range(4)]
    keep, energy, means, m2 = arrays
    result["bars"][KEY] = p.bars(keep, energy)
    result["hot_curves"]["affine"] = p.curve(keep.sum(axis=2), means, m2, p.source_curves(None, None)["affine"])
    # Separate a change in absolute errors from a change in the bootstrap width.
    new = result["hot_curves"]["affine"]["points"]
    old = previous["points"]
    result["affine_diagnostic"] = {
        "old_mae_uK": float(np.mean([abs(x["delta"]) for x in old])),
        "new_mae_uK": float(np.mean([abs(x["delta"]) for x in new])),
        "new_inside_old_band": sum(abs(x["delta"]) <= y["tolerance"]
                                   for x, y in zip(new, old)),
    }
    ranking = result["ranking"]
    row, = (r for r in ranking if r["family"] == "affine")
    row["trained"] = result["bars"][KEY]["energy"]["trained"]
    row["delta"] = row["trained"] - row["author"]
    ranking.sort(key=lambda r: r["trained"])
    for i, item in enumerate(ranking, 1):
        item["trained_rank"] = i
    result["winner_passed"] = ranking[0]["family"] == "mlp_large" and ranking[0]["trained"] < ranking[1]["trained"]
    result["passed"] = (result["winner_passed"] and all(m["passed"] for g in result["bars"].values()
                         for m in g.values()) and all(c["passed"] for c in result["hot_curves"].values()))
    return result


def plot(result, output):
    """Render both affine comparisons with their own paired simultaneous bands."""
    from matplotlib.figure import Figure
    old = p.read(p.ROOT / "peters-selection-20261219/metrics.json")
    fig = Figure(figsize=(8.2, 5.6), layout="constrained")
    axes = fig.subplots(2, 1, sharex=True, sharey=True)
    for ax, label, data in zip(axes, ("Original training", "Row-blocked training"), (old, result)):
        pts = data["hot_curves"]["affine"]["points"]
        t = np.array([r["time_ms"] for r in pts])
        diff = np.array([r["delta"] for r in pts])
        width = np.array([r["tolerance"] for r in pts])
        miss = np.array([not r["passed"] for r in pts])
        ax.fill_between(t, -width, width, color="#d8e6f2", label="95% simultaneous band")
        ax.axhline(0, color="#607789", lw=.7)
        ax.plot(t, diff, color="#03685f", lw=1.6, label="Trained minus author")
        if np.any(miss):
            ax.scatter(t[miss], diff[miss], s=30, color="#bc4019", zorder=3, label="Outside band")
        ax.set_title(f"{label}    {sum(~miss)}/100 within band", loc="left", size=11)
        ax.spines[["top", "right"]].set_visible(False)
        ax.set_ylabel("Energy difference (µK)")
        ax.margins(x=.025, y=.12)
    axes[1].set_xlabel("Time after feedback starts (ms)")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="outside lower center", ncol=3, frameon=False, fontsize=9)
    fig.suptitle("Peters Fig. 4c   |   Hot affine controller", fontsize=15)
    fig.savefig(output, dpi=155)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--raw", type=Path, help="Fresh directory of five training and test runs")
    parser.add_argument("--source", type=Path, help="Author ad938ca checkout for importing raw files")
    parser.add_argument("--plot", action="store_true", help="Also save affine.png using Matplotlib 3.7+")
    args = parser.parse_args()
    if bool(args.raw) != bool(args.source):
        parser.error("provide both --raw and --source or neither")
    folder = FOLDER
    if args.raw:
        folder = args.output.parent
        archive(args.raw, args.source, folder)
    result = rebuild(folder)
    p.write(result, args.output)
    if args.plot:
        plot(result, args.output.with_name("affine.png"))
    print("passed" if result["passed"] else "outside_tolerance")
