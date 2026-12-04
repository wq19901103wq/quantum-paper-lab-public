"""Plot saved final-policy and local-reference energies; no new sampling."""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def plot_comparison(output, physical, saved, fixed, ground):
    """Plot all preset scales; bands describe trajectories, not uncertainty of means."""
    times = np.arange(1, round(physical['gamma_time'] / (physical['strength'] * physical['dt'])) + 1) * physical['strength'] * physical['dt']
    fig, axes = plt.subplots(1, 2, figsize=(12, 5.2), sharey=True)
    for ax, mode, title in zip(axes, ('bounded', 'unbounded'),
            ('Shared executed bounds [-5, 5]', 'Unbounded fixed feedback (sensitivity)')):
        curves = [('Final PPO (reused)', saved['ppo_final'], '#146C94', '-'),
                  ('Zero control (reused)', saved['zero_feedback_local'], '#64748B', '--')]
        curves += [(f'Fixed scale {scale:g}', fixed[(mode, scale)], color, '-')
                   for scale, color in zip((.25, 1., 4.), ('#DAA520', '#A34D32', '#75569B'))]
        for label, arrays, color, style in curves:
            values = np.asarray(arrays['energy'], dtype=np.float64)
            mean, sd = values.mean(1), values.std(1, ddof=1)
            ax.plot(times, mean, color=color, ls=style, label=label, lw=1.8)
            ax.fill_between(times, mean-sd, mean+sd, color=color, alpha=.09, lw=0)
        ax.axhline(ground, color='#303030', ls=':', label='Exact ground energy')
        ax.set(title=title, xlabel=r'Measurement time $\gamma t$', xlim=(0, physical['gamma_time']))
        ax.grid(alpha=.2)
        ax.spines[['top', 'right']].set_visible(False)
    axes[0].set_ylabel(r'Mean energy $\langle H\rangle$ (J = 1)')
    fig.suptitle('BHM U=0 · 4 sites / 4 bosons · PPO and analytic fixed feedback', y=.97)
    fig.legend(*axes[0].get_legend_handles_labels(), loc='lower center', ncol=3,
               bbox_to_anchor=(.5, .045), frameon=False, fontsize=9)
    fig.text(.5, .015, '1,000 trajectories per curve; bands: ±1 trajectory SD; no postselection; shared initial states / innovations',
             ha='center', fontsize=9)
    fig.subplots_adjust(left=.07, right=.98, top=.83, bottom=.25, wspace=.13)
    for suffix in ('.png', '.svg'):
        fig.savefig(output.with_suffix(suffix), dpi=180)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_directory", type=Path)
    parser.add_argument("--output", type=Path, help="Output stem; defaults to RUN/energy-comparison")
    parser.add_argument("--fixed-run", type=Path, help="Add the preset-scale fixed-feedback comparison")
    args = parser.parse_args()
    root = args.run_directory
    if args.fixed_run:
        fixed_run = json.loads((args.fixed_run / "run.json").read_text())
        fixed_metrics = json.loads((args.fixed_run / "metrics.json").read_text())
        assert fixed_run["status"] == "passed"
        assert Path(fixed_run["source_run"]).resolve() == root.resolve()
        saved, fixed = {}, {}
        for label, name in [("ppo_final", "evaluation"), ("zero_feedback_local", "zero_feedback")]:
            with np.load(root / f"{name}.npz", allow_pickle=False) as data:
                saved[label] = {"energy": data["energy"]}
        for row in fixed_metrics["fixed"]:
            with np.load(args.fixed_run / row["file"], allow_pickle=False) as data:
                fixed[(row["mode"], row["scale"])] = {"energy": data["energy"]}
        plot_comparison(args.output or args.fixed_run / "energy-comparison",
                        fixed_run["source_settings"]["physical"], saved, fixed, fixed_metrics["ground_energy"])
        return
    run = json.loads((root / "run.json").read_text())
    metrics = json.loads((root / "metrics.json").read_text())
    settings = run["settings"]
    assert run["status"] == "passed"
    assert run["completed_updates"] == metrics["completed_updates"] == settings["ppo"]["updates"]
    physical = settings["physical"]
    count = settings["eval_episodes"]
    steps = round(physical["gamma_time"] / (physical["strength"] * physical["dt"]))
    times = np.arange(1, steps + 1) * physical["strength"] * physical["dt"]
    fig, ax = plt.subplots(figsize=(8, 5.5))
    fig.subplots_adjust(left=.11, right=.97, bottom=.18, top=.77)
    summaries = {}
    for key, filename, label, color, style in [
        ("initial_policy", "initial", "Initial policy", "#D08B23", "-"),
        ("zero_feedback_local", "zero_feedback", "Zero feedback (local reference)", "#64748B", "--"),
        ("final", "evaluation", "Final PPO policy", "#146C94", "-"),
    ]:
        with np.load(root / f"{filename}.npz", allow_pickle=False) as data:
            energy = np.asarray(data["energy"], dtype=np.float64)
            fidelity = np.asarray(data["fidelity"], dtype=np.float64)
        assert energy.shape == fidelity.shape == (steps, count)
        assert np.isfinite(energy).all() and np.isfinite(fidelity).all()
        summary = {}
        for name, values in [("energy", energy), ("fidelity", fidelity)]:
            summary[f"final_{name}_mean"] = float(values[-1].mean())
            summary[f"final_{name}_sd"] = float(values[-1].std(ddof=1))
        for name, value in summary.items():
            np.testing.assert_allclose(value, metrics["comparisons"][key][name], rtol=2e-6, atol=1e-7)
        summaries[key] = summary
        mean, sd = energy.mean(axis=1), energy.std(axis=1, ddof=1)
        ax.plot(times, mean, label=label, color=color, linestyle=style, linewidth=2)
        ax.fill_between(times, mean - sd, mean + sd, color=color, alpha=.13, linewidth=0)
    ax.axhline(metrics["ground_energy"], color="#303030", linestyle=":", label="Exact ground energy")
    task = physical["task"].upper()
    if task == "BHM":
        task += f" · U/J = {physical['interaction']:g}"
    fig.suptitle(f"{task} · {run['completed_updates']:,} updates · single policy", y=.97)
    ax.set_xlabel(r"Measurement time $\gamma t$")
    ax.set_ylabel(r"Mean energy $\langle H\rangle$ (J = 1)" if physical["task"] == "bhm" else "Mean parent-Hamiltonian energy")
    ax.set_xlim(0, physical["gamma_time"])
    ax.grid(alpha=.2)
    ax.spines[["top", "right"]].set_visible(False)
    fig.legend(*ax.get_legend_handles_labels(), loc="upper center", bbox_to_anchor=(.5, .92),
               ncol=2, fontsize=9, frameon=False)
    fig.text(.5, .025, f"{count:,} evaluation trajectories; bands: ±1 trajectory SD; no postselection",
             ha="center", fontsize=9)
    target = args.output or root / "energy-comparison"
    for extension in (".png", ".svg"):
        fig.savefig(target.with_suffix(extension), dpi=180)
    plt.close(fig)
    print(json.dumps(summaries, indent=2))


if __name__ == "__main__":
    main()
