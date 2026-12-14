"""Compare the final release-budget MOT policy with the two Fig. 4b simulation curves."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import platform
import sys
import time

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.interpolate import CubicSpline
import torch

from mot import GAMMA_MHZ, ImageGenerator, MOT, Network
from run_mot import act, episode, write_json

CONDITIONS = ("no_shift", "with_shift")
PAPER_FIGURE = "https://www.nature.com/articles/s41467-024-52775-8/figures/4"


class FixedOffsetMOT(MOT):
    """Give both members of a seed pair identical RNG state at reset."""
    def __init__(self, data, generator, seed, shift):
        super().__init__(data, generator, seed)
        self.shift = shift

    def reset(self, evalshot_idx=1):
        super().reset(1)  # disable the release's random-sign jump
        self.det_off = 4.
        return self.observe()

    def step(self, raw_action):
        if self.t == 14:
            self.det_off += self.shift
        return super().step(raw_action)


def simulate(checkpoint, data, repeats):
    state = torch.load(checkpoint, map_location="cpu", weights_only=False)
    config = state["config"]
    if (config["seed"], state["completed"], state["learner"]["updates"]) != (42, 61000, 60000):
        raise ValueError("Expected the final seed-42 release-budget checkpoint")
    if sha256(data / "MOT_fluo_img_generator.h5") != config["generator_sha256"]:
        raise ValueError("Generator disagrees with training data")
    actor = Network().eval()
    actor.load_state_dict(state["learner"]["actor"])
    generator = ImageGenerator(data / "MOT_fluo_img_generator.h5")
    traces = np.empty((2, repeats, 25, 8))
    for condition, shift in enumerate([0., 5.]):
        for seed in range(repeats):
            env = FixedOffsetMOT(data, generator, seed, shift)
            episode(env, lambda frames, m, step: act(actor, frames, m))
            traces[condition, seed] = env.history
    # The action at step 15 is chosen before the first shifted image exists.
    np.testing.assert_array_equal(traces[0, :, :15, :3], traces[1, :, :15, :3])
    np.testing.assert_array_equal(traces[0, :, :, 3], 4.)
    np.testing.assert_array_equal(traces[1, :, :14, 3], 4.)
    np.testing.assert_array_equal(traces[1, :, 14:, 3], 9.)
    # The independently computable loading reference is the peak of the release LUT.
    order = np.argsort(env.det_L)
    curve = CubicSpline(env.det_L[order], env.L_exp[order])
    candidates = np.r_[env.det_L.min(), env.det_L.max(), curve.derivative().roots(extrapolate=False)]
    peak = float(candidates[np.argmax(curve(candidates))])
    return traces, (np.array([4., 9.]) - peak) / GAMMA_MHZ


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def compare(args):
    start = time.perf_counter()
    args.output.mkdir(exist_ok=True, parents=True)
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    if args.repeats < 2:
        raise ValueError("At least two episodes per condition are needed for sample SD")
    ref = np.genfromtxt(args.reference, names=True, delimiter=",")
    steps = np.arange(1, 26)
    np.testing.assert_array_equal(ref["step"], steps)
    traces, optimum = simulate(args.checkpoint, args.data, args.repeats)
    np.savez_compressed(args.output / "trajectories.npz", traces=traces, seeds=np.arange(args.repeats),
                        conditions=CONDITIONS, columns=["step", "raw_action", "set_MHz", "offset_MHz",
                                                        "actual_MHz", "N", "T", "reward"])
    detuning = -traces[:, :, :, 2] / GAMMA_MHZ
    mean, sd = detuning.mean(axis=1), detuning.std(axis=1, ddof=1)
    paper = np.stack([ref[key] for key in CONDITIONS])
    if not np.isfinite(paper).all() or not np.isfinite(traces).all():
        raise ValueError("Non-finite data in comparison")
    delta = mean - paper
    with (args.output / "comparison.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["condition", "step", "paper_approx_Gamma", "local_mean_Gamma",
                         "local_minus_paper_Gamma", "local_sample_sd_Gamma"])
        for i, name in enumerate(CONDITIONS):
            for j, step in enumerate(steps):
                writer.writerow([name, step, f"{paper[i,j]:.3f}", f"{mean[i,j]:.6f}",
                                 f"{delta[i,j]:.6f}", f"{sd[i,j]:.6f}"])
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.3), sharey=True, layout="constrained")
    for i, (ax, title) in enumerate(zip(axes, ["Constant offset", "Offset increases at step 15"])):
        ax.fill_between(steps, mean[i]-sd[i], mean[i]+sd[i], color="#e88936", alpha=.19,
                        label="Local ±1 SD over episodes")
        ax.plot(steps, paper[i], "o-", color="#26588a", ms=3.2, label="Paper (digitized)")
        ax.plot(steps, mean[i], "s--", color="#ab470c", ms=3, label="Local mean")
        ref_opt = np.where((steps >= 15) & (i == 1), ref["shifted_optimum"], ref["initial_optimum"])
        ax.step(steps, ref_opt, where="post", ls=":", color=".35", label="Paper loading optimum")
        if i == 1:
            ax.axvline(15, color=".6", lw=.8)
        ax.set(title=title, xlabel="Control step", xticks=[1, 5, 10, 15, 20, 25], xlim=(.5, 25.5))
        ax.grid(axis="y", alpha=.18)
    axes[0].set_ylabel(r"Commanded red detuning $\Delta_C/\Gamma$")
    axes[0].legend(fontsize=8, loc="upper left")
    fig.savefig(args.output / "comparison.png", dpi=165)
    plt.close(fig)
    effect_paper, effect_local = paper[1]-paper[0], mean[1]-mean[0]
    metrics = {
        "unit": "Gamma", "paper_figure": PAPER_FIGURE, "figure_panel": "4b, simulation (left)",
        "episodes_per_condition": args.repeats, "conditions": list(CONDITIONS),
        "full_trajectory_mae": np.mean(abs(delta), axis=1).tolist(),
        "terminal_paper_approx": paper[:, -1].tolist(), "terminal_local": mean[:, -1].tolist(),
        "terminal_delta": delta[:, -1].tolist(),
        "offset_effect_shifted_minus_constant": {
            "step16": {"paper": float(effect_paper[15]), "local": float(effect_local[15])},
            "mean_steps16_to_24": {"paper": float(effect_paper[15:24].mean()),
                                   "local": float(effect_local[15:24].mean())}},
        "optimal_loading_before_after": {"paper_approx": [ref["initial_optimum"][0], ref["shifted_optimum"][0]],
                                        "local_cubic_lut": optimum.tolist()},
        "elapsed_seconds": time.perf_counter()-start,
    }
    write_json(args.output / "metrics.json", metrics)
    write_json(args.output / "run.json", {
        "status": "passed", "exit_code": 0, "paper_reproduced": False,
        "scope": "Fresh paired Fig. 4b evaluation of previously independently trained final DDPG; both simulation conditions.",
        "command": [sys.executable, *sys.argv], "training_run": "control-mot-full", "training_seed": 42,
        "evaluation_seeds": [0, args.repeats-1], "selection": "final checkpoint, all episodes",
        "offset_MHz": 4, "offset_jump_MHz": 5, "jump_step": 15, "linewidth_MHz": GAMMA_MHZ,
        "author_commit": "f2ba16c5e97fbd3dad724815a82908116dfba8bf",
        "checkpoint_sha256": sha256(args.checkpoint), "reference_sha256": sha256(args.reference),
        "data_sha256": {p.name: sha256(p) for p in sorted(args.data.iterdir()) if p.suffix in (".npy", ".h5")},
        "python": platform.python_version(), "torch": torch.__version__, "numpy": np.__version__,
    })
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("checkpoint", "data", "reference", "output"):
        parser.add_argument("--"+name, type=Path, required=True)
    parser.add_argument("--repeats", type=int, default=200)
    compare(parser.parse_args())
