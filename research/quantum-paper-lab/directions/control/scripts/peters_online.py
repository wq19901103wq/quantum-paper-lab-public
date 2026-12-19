"""Reconstruct Fig. 7 online rewards from the legacy Peters MLP trainer's monitors."""
import argparse
import csv
from hashlib import sha256
import json
from math import isfinite, sqrt
from pathlib import Path
from statistics import mean, variance
from zipfile import ZipFile

from peters_training import LOG, DIGITIZED, bin_log, load_points, save

ROOT = Path(__file__).resolve().parents[1] / "results/peters-online-20261219"
SOURCE = "3a8945ca5f5a372594f2c5f412664e9cde1b9b28"
FIELDS = ("time/episodes", "time/total_timesteps", "rollout/ep_rew_mean")


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def read_monitor(path):
    with path.open() as stream:
        require(next(stream).startswith("#"), "missing Monitor metadata")
        return [(int(r["l"]), float(r["r"])) for r in csv.DictReader(stream)]


def extract(source, dest):
    """Copy only the learning measurements. Do not load serialized model code."""
    logdir = source / "outputs/training/mlp/sample"
    with ZipFile(logdir / "trained_model.zip") as z:
        state = json.loads(z.read("data"))
    config = {k: state[k] for k in ("num_timesteps", "_n_updates", "_episode_num",
                                    "learning_starts", "n_envs", "seed", "gradient_steps", "batch_size")}
    expected = json.loads((ROOT / "source.json").read_text())
    require(expected["commit"] == SOURCE, "legacy training revision")
    config["source_sha256"] = {f: sha256((source / f).read_bytes()).hexdigest()
                               for f in expected["sha256"]}
    require(config["source_sha256"] == expected["sha256"], "wrong 3a8945c training inputs")
    config["source_commit"] = SOURCE
    logs = source / "logs"
    events = [(i, length, reward) for i in range(8) for length, reward in
              read_monitor(logs / f"monsample_train_{i}.monitor.csv")]
    with (logdir / "logs/progress.csv").open() as stream:
        rows = list(csv.DictReader(stream))
    online = [[r[k] for k in FIELDS] for r in rows if r["time/episodes"]]
    checks = [r for r in rows if r["eval/mean_reward"]]
    validation = read_monitor(logs / "monsample_eval_0.monitor.csv")
    require(len(checks) == 10 and len(validation) == 1000, "validation budget")
    for i, row in enumerate(checks):
        subset = validation[100*i:100*i+100]
        require(int(row["time/total_timesteps"]) == (i+1)*100000
                and abs(mean(r for _, r in subset)-float(row["eval/mean_reward"])) < 1e-9,
                "validation window")
    config["validation_means"] = [float(r["eval/mean_reward"]) for r in checks]
    save(dest / "episodes.csv", "env length reward", events)
    save(dest / "online.csv", " ".join(FIELDS), online)
    (dest / "budget.json").write_text(json.dumps(config, indent=2, allow_nan=False) + "\n")


def reconstruct(events, total):
    """SB3 stores every simultaneous completion before logging each fourth episode."""
    ticks = [0] * 8
    ends = []
    for env, length, reward in events:
        require(0 <= env < 8 and 0 < length <= 106 and isfinite(reward), "episode data")
        ticks[env] += length
        ends.append((ticks[env]*8, env, reward))
    require(all(0 <= total - n*8 < 106*8 for n in ticks), "unfinished environments")
    ends.sort()
    result = []
    for i in range(4, len(ends)+1, 4):
        step = ends[i-1][0]
        j = i
        while j < len(ends) and ends[j][0] == step:
            j += 1
        result.append((step, i, mean(r for _, _, r in ends[max(0, j-100):j])))
    return result


def crossing(groups, window=1):
    values = sorted((x, mean(v)) for (phase, x), v in groups.items() if phase == "train")
    final = mean(y for _, y in values[-window:])
    first = next((x for x, y in values if y >= .9*final), None)
    return dict(final=final, threshold=.9*final, first=first,
                delta=None if first is None else first-2250,
                within_half_bin=first is not None and abs(first-2250) <= 50)


def compare(folder, output):
    cfg = json.loads((folder / "budget.json").read_text())
    require(cfg["source_sha256"] == json.loads((ROOT / "source.json").read_text())["sha256"],
            "wrong 3a8945c training inputs")
    require([cfg[k] for k in ("num_timesteps", "_n_updates", "learning_starts", "n_envs",
            "seed", "gradient_steps", "batch_size", "source_commit")] ==
            [1021952, 126720, 10000, 8, 27, 256, 256, SOURCE], "unexpected run")
    require(len(cfg["validation_means"]) == 10, "validation count")
    with (folder / "episodes.csv").open() as stream:
        events = [(int(r["env"]), int(r["length"]), float(r["reward"])) for r in csv.DictReader(stream)]
    require(len(events) == cfg["_episode_num"], "episode count")
    recovered = reconstruct(events, cfg["num_timesteps"])
    with (folder / "online.csv").open() as stream:
        logged = [(int(r[FIELDS[1]]), int(r[FIELDS[0]]), float(r[FIELDS[2]])) for r in csv.DictReader(stream)]
    require([(t, e) for t, e, _ in logged] == [(t, e) for t, e, _ in recovered], "logging order")
    diff = max(abs(a[2]-b[2]) for a, b in zip(recovered, logged))
    require(diff < 1e-9, "wrong online rewards")
    groups, _ = bin_log(folder / "online.csv")
    author, _ = bin_log(LOG)
    points = load_points(DIGITIZED)
    require(author.keys() == points.keys(), "source bins")
    rows = []
    for key in sorted(author.keys() | groups.keys()):
        phase, center = key
        x, y, error = points.get(key, (None, None, None))
        values = groups.get(key, [])
        m = mean(values) if values else None
        # Explicit square root keeps 3.10 and 3.11 on the same rounding path.
        se = sqrt(variance(values))/sqrt(len(values)) if len(values)>1 else 0.0 if values else None
        delta = m-y if m is not None and y is not None else None
        de = se-error if delta is not None else None
        ok = delta is not None and abs(center-x) <= .5 and max(abs(delta), abs(de)) <= .05
        rows.append((phase, center, len(values), x, y, m, delta, error, se, de, ok))
    save(output.with_name("comparison.csv"),
         "phase center n pdf_episode pdf_mean trained_mean delta_mean pdf_sem trained_sem delta_sem same_drawing_precision", rows)
    result = dict(episodes=len(events), logged=len(logged), max_logging_difference=diff,
                  original_points=len(points), trained_points=len(groups), shared=len(groups.keys() & points.keys()),
                  only_original=sorted(points.keys()-groups.keys()), only_trained=sorted(groups.keys()-points.keys()),
                  matched_at_drawing_precision=sum(r[-1] for r in rows),
                  original=crossing(author), trained=crossing(groups),
                  original_last_ten=crossing(author, 10), trained_last_ten=crossing(groups, 10))
    output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    return result


def plot(output, result):
    """Plot the same bins as the CSV, including the two points around warm-up."""
    from matplotlib.figure import Figure
    with output.with_name("comparison.csv").open() as stream:
        rows = list(csv.DictReader(stream))
    fig = Figure(figsize=(8.4, 5.2), layout="constrained")
    axes = fig.subplots(2, 1, sharex=True, sharey=True)
    for ax, key, mean_key, sem_key, title, color in (
            (axes[0], "original", "pdf_mean", "pdf_sem", "Paper Fig. 7", "#215487"),
            (axes[1], "trained", "trained_mean", "trained_sem", "Independent training", "#006a5d")):
        for phase in ("pre", "train"):
            subset = [r for r in rows if r["phase"] == phase and r[mean_key]]
            ax.errorbar([int(r["center"]) for r in subset], [float(r[mean_key]) for r in subset],
                        yerr=[float(r[sem_key]) for r in subset], color=color if phase == "train" else "#888888",
                        linewidth=1.1, marker=".", markersize=3, elinewidth=.8)
        hit = result[key]
        ax.axhline(hit["threshold"], color="#6a7e90", ls="--", lw=.9)
        ax.axvspan(2200, 2300, color="#f0c566", alpha=.45)
        if hit["first"] is not None:
            ax.axvline(hit["first"], color="#ad3c1f", lw=1.25)
        ax.set_title(f'{title}     First bin at 90% of final reward: {hit["first"]}', loc="left", size=11)
        ax.spines[["top", "right"]].set_visible(False)
        ax.set_ylabel("Mean reward")
        ax.margins(x=.01)
    axes[1].set_xlabel("Completed episodes")
    fig.savefig(output.with_name("online.png"), dpi=155)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, help="Author 3a8945c tree after running the trainer as sample")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--plot", action="store_true", help="Draw online.png with Matplotlib")
    args = parser.parse_args()
    folder = ROOT
    if args.source:
        folder = args.output.parent
        extract(args.source, folder)
    result = compare(folder, args.output)
    if args.plot:
        plot(args.output, result)
    print(result["trained"])
