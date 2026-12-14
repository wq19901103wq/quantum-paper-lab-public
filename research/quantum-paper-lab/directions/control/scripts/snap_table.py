"""Local equal-parameter SNAP Table 1 comparison; never an original-model reproduction."""
import argparse
import csv
import hashlib
import inspect
import json
import math
from pathlib import Path
import sys

SEED = 20261102
DATA = Path(__file__).resolve().parents[1] / "results/qudit-snap-learning-10000-20261102"
PAPER = {"mlp_514": (0.000101, 0.014049, 0.066427),
         "mlp_4308": (0.000034, 0.005083, 0.010809)}
METRICS = ("test_mse", "after_mean", "after_max")
LOSS = "squared_trace_infidelity"


def parameter_count(a, b):
    return a * b + 2 * a + 33 * b + 32


def candidates(total):
    # 1-a-b-32, every dense layer has a bias.
    return [(a, b) for a in range(1, total)
            if (total - 32 - 2 * a) > 0
            and (total - 32 - 2 * a) % (a + 33) == 0
            for b in [(total - 32 - 2 * a) // (a + 33)] if b > 0]


def widths(total):
    options = candidates(total)
    if not options:
        raise ValueError("No positive two-hidden-layer solution")
    return min(options, key=lambda ab: (abs(ab[0] - ab[1]), ab))


def finite(value):
    value = float(value)
    if not math.isfinite(value):
        raise ValueError("Nonfinite number")
    return value


def summarize(rows):
    if not rows:
        raise ValueError("Empty predictions")
    errors, seen, squares = [], set(), []
    for row in rows:
        index = int(row["index"])
        if index in seen:
            raise ValueError("Duplicate test index")
        seen.add(index)
        angle = finite(row["angle_rad"])
        if not -math.pi < angle < math.pi:
            raise ValueError("Angle outside open interval")
        for stage in ("before", "after"):
            error = finite(row[stage + "_error"])
            if not 0 <= error <= 1:
                raise ValueError("Infidelity outside [0,1]")
        errors.append(float(row["after_error"]))
        for k in range(32):
            label = finite(row[f"label_{k}"])
            before = finite(row[f"before_{k}"])
            finite(row[f"after_{k}"])
            squares.append((before - label) ** 2)
    return dict(test_mse=finite(math.fsum(squares) / len(squares)),
                after_mean=math.fsum(errors) / len(errors), after_max=max(errors))


def dump(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
                    encoding="utf-8", newline="\n")


def write_csv(path, fields, rows):
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def compare(predictions, output, archive):
    with predictions.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    if set(r["model"] for r in rows) != set(PAPER):
        raise ValueError("Expected both Table 1 models")
    result, table = {}, []
    for name, reference in PAPER.items():
        selected = [r for r in rows if r["model"] == name]
        if len(selected) != 1000:
            raise ValueError("Expected 1000 test angles per model")
        result[name] = summarize(selected)
        for metric, target in zip(METRICS, reference):
            actual = result[name][metric]
            tolerance = target * .05 + .0000005
            table.append(dict(model=name, metric=metric, paper=target, local=actual,
                              delta=actual-target, tolerance=tolerance,
                              within_tolerance=abs(actual-target) <= tolerance))
    first = [(r["index"], r["angle_rad"]) for r in rows if r["model"] == "mlp_514"]
    second = [(r["index"], r["angle_rad"]) for r in rows if r["model"] == "mlp_4308"]
    if first != second:
        raise ValueError("Models must use identical ordered test angles")
    output.parent.mkdir(parents=True, exist_ok=True)
    write_csv(output.with_name("comparison.csv"), list(table[0]), table)
    dump(output, dict(paper_reproduced=False, source="arXiv:2506.03323v1 Table 1",
         scope="Local equal-parameter models; original labels and architectures unknown",
         formulas=dict(test_mse="sum((before-label)^2)/(1000*32)",
                       physical="1-|Tr(U_target^dagger V)/5|^2; V retains leakage"),
         archive=archive, results=result, comparison=table))


def traced_train(train, *args):
    """Observe the existing trainer at its epoch comparison without replacing it."""
    lines, start = inspect.getsourcelines(train)
    target = start + next(i for i, line in enumerate(lines) if "if dev < best_dev:" in line)
    history = []
    previous = sys.gettrace()

    def trace(frame, event, arg):
        if frame.f_code is not train.__code__:
            return None
        if event == "line" and frame.f_lineno == target:
            history.append(dict(epoch=len(history)+1,
                                normalized_dev_mse=finite(frame.f_locals["dev"])))
        return trace

    try:
        sys.settrace(trace)
        result = train(*args)
    finally:
        sys.settrace(previous)
    if len(history) != 50:
        raise RuntimeError("Trainer changed: expected 50 epoch records")
    return result, history


def refit(data, dest):
    import jax
    import jax.numpy as jnp
    import numpy as np
    from flax import serialization
    from qudit_snap import Config
    from qudit_snap_distill import train, evaluation
    from qudit_snap_search_finetune import fine_tune

    run = json.loads((data / "run.json").read_text(encoding="utf-8"))
    config = Config(**run["physical_config"])
    with np.load(data / "dataset.npz", allow_pickle=False) as source:
        angles, labels = source["angles"], source["smoothed"]
        tr, dev, test = (source[k] for k in ("train", "dev", "test"))
    if angles.shape != (10000,) or labels.shape != (10000, 32):
        raise ValueError("Invalid data shapes")
    if not np.isfinite(angles).all() or not np.isfinite(labels).all():
        raise ValueError("Nonfinite dataset")
    if not ((angles > -np.pi) & (angles < np.pi)).all() or len(np.unique(angles)) != 10000:
        raise ValueError("Invalid or repeated angles")
    if any(x.dtype.kind not in "iu" or x.ndim != 1 for x in (tr, dev, test)):
        raise ValueError("Split indices must be integer vectors")
    if tuple(map(len, (tr, dev, test))) != (8000, 1000, 1000) or not np.array_equal(
            np.sort(np.concatenate((tr, dev, test))), np.arange(10000)):
        raise ValueError("Invalid split")

    def split(i):
        return jnp.asarray(angles[i] / np.pi)[:, None], jnp.asarray(labels[i])

    archive = dict(seed=SEED, epochs=50, batch=32,
        optimizer="Adam exponential 1e-3 to 1e-5; train internal label normalization",
        selection="minimum development MSE; final physical round, no test selection",
        rounds=10, batches_per_round=25, angles_per_batch=16, pool_size=512,
        fine_tune_optimizer="Adam 1e-3", pool_seed=SEED+2, sampling_seed=SEED+3,
        split_counts=dict(train=8000, dev=1000, test=1000),
        architecture="1-a-b-32 with biases; ReLU hidden layers; linear output",
        width_selection="all positive integer solutions of ab+2a+33b+32=N; min(abs(a-b),a,b)",
        paper_architecture_search="100 different depths/widths; exact widths unpublished; not repeated",
        limitations="Original labels and architectures unknown; local physical conventions retained; historical test split",
        physical_config=run["physical_config"], models={},
        versions={k: __import__(k).__version__ for k in ("jax", "jaxlib", "numpy", "flax", "optax", "scipy")},
        input_sha256={"dataset.npz": hashlib.sha256((data/"dataset.npz").read_bytes()).hexdigest(),
                      "physical_config": hashlib.sha256(json.dumps(run["physical_config"], sort_keys=True).encode()).hexdigest()},
        code_sha256={p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                     for p in (Path(__file__), *(Path(__file__).with_name(k) for k in
                     ("qudit_snap_distill.py", "qudit_snap_search_finetune.py",
                      "qudit_snap_learning.py", "qudit_snap.py")))})
    all_rows = []
    for name in PAPER:
        total = int(name.split("_")[1])
        ab = widths(total)
        (model, params, center, scale, dev_mse), history = traced_train(
            train, ab, *split(tr), *split(dev), SEED, 50, 32)
        count = sum(x.size for x in jax.tree_util.tree_leaves(params))
        if count != total or count != parameter_count(*ab):
            raise ValueError("Actual model parameter count mismatch")
        before, _, before_arrays = evaluation(model, params, center, scale, angles[test], config)
        (dest / (name + "-before.msgpack")).write_bytes(serialization.to_bytes(params))
        params, physical_history = fine_tune(model, params, center, scale, config, SEED, 10, 25, 512)
        after, _, after_arrays = evaluation(model, params, center, scale, angles[test], config)
        (dest / (name + "-after.msgpack")).write_bytes(serialization.to_bytes(params))
        np.savez(dest / (name + "-normalization.npz"), center=np.asarray(center), scale=np.asarray(scale))
        archive["models"][name] = dict(widths=list(ab), actual_parameters=count,
            candidate_widths=candidates(total), activation="ReLU",
            normalized_dev_mse=finite(dev_mse), supervised_history=history,
            physical_history=physical_history)
        for j, index in enumerate(test):
            row = dict(model=name, index=int(index), angle_rad=finite(angles[index]),
                       before_error=finite(before_arrays[LOSS][j]),
                       after_error=finite(after_arrays[LOSS][j]))
            for k in range(32):
                row.update({f"label_{k}": finite(labels[index, k]),
                            f"before_{k}": finite(before[j, k]),
                            f"after_{k}": finite(after[j, k])})
            all_rows.append(row)
    write_csv(dest / "predictions.csv", list(all_rows[0]), all_rows)
    dump(dest / "training.json", archive)
    return archive


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--data", type=Path, default=DATA)
    parser.add_argument("--recompute", type=Path, help="existing archive directory; standard library only")
    args = parser.parse_args()
    if args.output.name in ("predictions.csv", "comparison.csv", "training.json"):
        parser.error("output must use a separate metrics filename")
    if args.output.parent.exists() and any(args.output.parent.iterdir()):
        parser.error("choose a fresh output directory to preserve original results")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    if args.recompute:
        archive = json.loads((args.recompute / "training.json").read_text(encoding="utf-8"))
        predictions = args.recompute / "predictions.csv"
    else:
        archive = refit(args.data, args.output.parent)
        predictions = args.output.with_name("predictions.csv")
    compare(predictions, args.output, archive)


if __name__ == "__main__":
    main()
