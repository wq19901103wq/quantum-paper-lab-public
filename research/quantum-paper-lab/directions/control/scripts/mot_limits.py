"""Fig. 5a. Replay terminal episodes and bound N/(25 T) at fixed offsets and noise."""
import argparse
import csv
import hashlib
import json
import random
from collections import deque
from pathlib import Path

import numpy as np
from scipy.interpolate import CubicSpline

from mot import GAMMA_MHZ, MOT
from mot_fig5a_compare import FAST, WINDOW, load_paper

RESULTS = Path(__file__).resolve().parents[1] / "results"
LAST = 140000
TAIL = WINDOW // 2 + 1  # np.convolve(..., 'same') at the right edge of an even kernel
MODES = {"add": "mot-fig5a-r", "replace": "mot-fig5a-rep-r"}


def deployment(mode, rate):
    return RESULTS / f"{MODES[mode]}{rate}-20261224"


def write(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False) + "\n")


def extract(out):
    """Optional regeneration from the training checkpoint and original action replays."""
    import torch

    initial = RESULTS / "mot-fig5a-init-20261224/checkpoint.pt"
    state = torch.load(initial, map_location="cpu", weights_only=False)["environment_rng"]
    inputs = {}
    for mode in MODES:
        for rate in FAST:
            base = deployment(mode, rate)
            a = np.load(base / "replay/actions.npy", mmap_mode="r")[:, :, 0]
            rng = random.Random()
            rng.setstate(state)
            tail = []
            with (base / "deployment.jsonl").open() as f:
                for episode, line in enumerate(f, 30001):
                    row = json.loads(line)
                    rng.random()  # reset consumes N0, T0 and an offset even in replace mode
                    rng.random()
                    if row["episode"] != episode or row["random_offset_MHz"] != rng.uniform(-5, 10):
                        raise ValueError(f"random stream mismatch: {mode} {rate} {episode}")
                    actions = a[episode - 1].astype(float)
                    det = row["total_offset_MHz"] - 50 * actions.clip(0, 1)
                    if episode > LAST - TAIL:
                        # Look ahead without advancing the actual random stream.
                        copy = random.Random()
                        copy.setstate(rng.getstate())
                        tail.append([actions.tolist(), [copy.gauss(1, .2) for _ in range(25)]])
                    for _ in range(np.count_nonzero(det < -2.5)):
                        rng.gauss(1, .2)
            if episode != LAST:
                raise ValueError("incomplete deployment")
            inputs[base.name] = tail
    (out / "window.json").write_text(json.dumps(inputs, allow_nan=False) + "\n")


def terminal(mode, rate):
    base = deployment(mode, rate)
    with (base / "deployment.jsonl").open() as f:
        rows = list(map(json.loads, deque(f, maxlen=TAIL)))
    if [r["episode"] for r in rows] != list(range(LAST - TAIL + 1, LAST + 1)):
        raise ValueError("missing terminal samples")
    for row in rows:
        shift = np.sign(float(rate)) * 5 * GAMMA_MHZ
        expected = shift + (row["random_offset_MHz"] if mode == "add" else 0)
        if row["rate"] != float(rate) or row["total_offset_MHz"] != expected:
            raise ValueError("incorrect terminal offset")
    return rows


def reward_ceiling(env, offset, noise):
    """Relax simultaneous loading and cooling. Bound |L| including cubic undershoot."""
    low, high = offset - 50, min(offset, -2.5)
    if low >= high:
        return 0., 5., 0.
    left, right = max(low, min(env.det_L)), min(high, max(env.det_L))
    amplitude = 0.
    if left <= right:
        spline = CubicSpline(env.det_L[::-1], env.L_exp[::-1])
        roots = spline.derivative().roots(extrapolate=False)
        points = np.r_[left, right, roots[(roots > left) & (roots < right)]]
        amplitude = float(np.max(np.abs(spline(points))))
    # Log-linear temperature interpolation is monotone between adjacent knots.
    knots = env.det_T[(env.det_T > low) & (env.det_T < high)]
    temperature = min(env.temperature(x) for x in np.r_[low, high, knots])
    return amplitude, float(temperature), float(amplitude * np.mean(np.abs(noise)) / temperature)


def replay(env, offset, actions, noise):
    """Use the port's own step function with the original sequence of loading draws."""
    env.reset()
    env.det_off = offset
    draws = iter(noise)
    env.rng.gauss = lambda mean, sd: next(draws)
    for action in actions:
        env.step(action)
    return np.array([env.Natoms, env.Temp, env.reward])


def run(data, out):
    env = MOT(data, None)
    env.observe = lambda: None  # actions recorded, images and policy inference not required
    inputs = json.loads((out / "window.json").read_text())
    paper = load_paper(RESULTS / "mot-fig5a-20261211/drift-and-paper-curves.csv")
    summary, details, errors = [], [], []
    for mode in MODES:
        reference = np.mean([r["reward"] for r in terminal(mode, "0")])
        for rate in FAST:
            rows = terminal(mode, rate)
            ceilings = []
            for row, (actions, noise) in zip(rows, inputs[deployment(mode, rate).name], strict=True):
                offset = row["total_offset_MHz"]
                if len(actions) != 25 or len(noise) != 25:
                    raise ValueError("expected 25 steps")
                actual = replay(env, offset, actions, noise)
                expected = [row["N"], row["T"], row["reward"]]
                np.testing.assert_allclose(actual, expected, atol=1e-9, rtol=0)
                errors.append(abs(actual - expected))
                peak, temp, bound = reward_ceiling(env, offset, noise)
                if row["reward"] > bound + 1e-9:
                    raise ValueError("bound violated")
                ceilings.append(bound)
                details.append([mode, rate, row["episode"], offset, peak, temp, row["reward"], bound])
            target = paper[rate][LAST] / paper["0.0"][LAST]
            local = np.mean([r["reward"] for r in rows]) / reference
            upper = np.mean(ceilings) / reference
            summary.append(dict(mode=mode, rate=float(rate), reference=reference, paper=target,
                                local=local, difference=local-target, upper=upper,
                                upper_minus_paper=upper-target, upper_minus_zero_drift=upper-1))
    with (out / "episodes.csv").open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow("mode rate episode offset_MHz max_abs_load min_temperature reward upper".split())
        writer.writerows(details)
    hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(data.glob("*.npy"))}
    unit = {str(g): reward_ceiling(env, g * GAMMA_MHZ, np.ones(25)) for g in (-5, 0, 5)}
    write(out / "metrics.json", dict(last=LAST, episodes_per_rate=TAIL, replayed=len(details),
          max_error_N_T_reward=np.max(errors, axis=0).tolist(), data_sha256=hashes,
          unit_noise_load_temperature_upper=unit, ratios=summary, paper_reproduced=False))
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=RESULTS / "mot-limits-20261226")
    parser.add_argument("--extract", action="store_true", help="regenerate inputs from local training files")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    if args.extract:
        extract(args.output)
    data = args.source / "exp_MOT_dataset/FluoImgs7_results"
    for row in run(data, args.output):
        print(row["mode"], row["rate"], *(round(row[k], 6) for k in ("paper", "local", "upper")))
