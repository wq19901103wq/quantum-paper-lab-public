"""Check the high-temperature affine decisions before and after SAC export."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import csv
from functools import partial
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
HOT = "hot_delta12p5"


def compare(name, source, training):
    sys.path.insert(0, str(source))
    import torch
    from scripts.evaluate_fig4 import run_episode
    from scripts.export_actors import completed
    from src.evaluation.benchmark_controllers import BenchmarkEnv
    from src.evaluation.fig4 import SCENARIOS, FrozenActor, compact_record, WARMUP_BINS
    from stable_baselines3 import SAC

    torch.set_num_threads(1)
    exported = FrozenActor(name, ROOT / "references/peters/retrained.npz")
    author = FrozenActor(name)
    if training:
        best = completed(training / HOT / name / "best_model.zip")
        model = SAC.load(best, device="cpu", custom_objects={"lr_schedule": lambda _: 1e-4})
    env = BenchmarkEnv(**SCENARIOS[HOT])
    if not env.frame_wait_mode or env.frame_stack_number != WARMUP_BINS + 1:
        raise ValueError("Unexpected feedback onset")

    class Controller:
        calls = 0
        active = 0

        def __init__(self):
            self.first = []

        def predict(self, observation, deterministic):
            predicted, _ = exported.predict(observation, deterministic=deterministic)
            action = model.predict(observation, deterministic=deterministic)[0] if training else predicted
            if (action.shape != predicted.shape or action.dtype != predicted.dtype or
                    action.tobytes() != predicted.tobytes()):
                raise ValueError(f"Action changed at {name} call {self.calls}")
            self.calls += 1
            if env.step_number >= env.frame_stack_number:
                self.active += 1
            # At this decision both policies have had exactly the same full-depth input.
            if env.step_number == env.frame_stack_number:
                ref, _ = author.predict(observation)
                self.first.append((ref[0], action[0]))
            return action, None

    controller = Controller()
    seeds = range(3_000_000, 3_001_000)
    try:
        episodes = [run_episode(env, controller, seed) for seed in seeds]
    finally:
        env.close()
    retained = np.array([e[1] for e in episodes])
    record = compact_record(seeds, retained, np.array([e[2] for e in episodes]))
    with np.load(ROOT / f"results/peters-sac-20261212/evaluations/{name}.npz") as saved:
        for key, value in record.items():
            np.testing.assert_array_equal(value, saved[key], err_msg=name+" "+key)
    first = np.asarray(controller.first, dtype=np.float64)
    depth = np.clip(((first + 1)/2)**2, .001, 1)
    diff = np.abs(depth[:, 0] - depth[:, 1])
    row = dict(policy=name, tests=len(seeds), retained=int(retained.sum()),
               calls=controller.calls, active=controller.active,
               matched_export_calls=controller.calls if training else None,
               first_decisions=len(first), changed_first_depth=int(np.count_nonzero(diff)),
               sum_abs_first_depth=float(diff.sum()), max_abs_first_depth=float(diff.max()))
    print(row, flush=True)
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--training", type=Path, help="Additionally drive the simulator with local SB3 checkpoints")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--jobs", type=int, default=2)
    args = parser.parse_args()
    fn = partial(compare, source=args.source.resolve(), training=args.training)
    names = [f"affine_{seed}_{HOT}" for seed in (11, 22, 33, 44, 55)]
    with ProcessPoolExecutor(args.jobs) as pool:
        rows = list(pool.map(fn, names))
    args.output.parent.mkdir(exist_ok=True, parents=True)
    with args.output.open("x", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
