"""Compare completed measurement-feedback runs with saved CPL figure readouts.

Reads existing trajectories only. A running/partial run is rejected before any
output, since its evaluation.npz can still contain the 20-update timing run.
Fixed references reuse the already verified prefixes; no samples are added.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import time

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def read_json(path):
    return json.loads(path.read_text())


def source(path):
    return dict(path=str(path.resolve()), sha256=hashlib.sha256(path.read_bytes()).hexdigest())


def read_arrays(path, steps, count):
    with np.load(path, allow_pickle=False) as saved:
        arrays = {key: np.asarray(saved[key][:steps], dtype=np.float64)
                  for key in ("energy", "fidelity")}
    if any(a.shape != (steps, count) or not np.isfinite(a).all() for a in arrays.values()):
        raise ValueError(f"Invalid trajectory shape or values: {path}")
    return arrays


def summarize(arrays):
    result = dict(episodes=arrays["energy"].shape[1])
    for key, values in arrays.items():
        result[f"final_{key}_mean"] = float(values[-1].mean())
        result[f"final_{key}_sd"] = float(values[-1].std(ddof=1))
    return result


def fidelity_distribution(values, paper_fidelity):
    """Describe all final samples; thresholds never select the reported score."""
    groups = {}
    for name, mask in (("below_half", values < .5), ("at_least_half", values >= .5)):
        selected = values[mask]
        groups[name] = dict(count=int(mask.sum()),
            mean_fidelity=float(selected.mean()) if len(selected) else None,
            contribution_to_total_paper_gap_pp=float(100 * np.sum(paper_fidelity - selected) / len(values)))
    return dict(episodes=len(values),
        quantiles=dict(zip(("min", "p10", "p50", "p90", "max"),
                          map(float, np.quantile(values, [0, .1, .5, .9, 1])))),
        count_fidelity_below_half=groups["below_half"]["count"],
        count_fidelity_above_099=int((values > .99).sum()), groups=groups,
        interpretation="全部最终测试样本的算术分组，不删除轨迹，不代表原因已确定。")


def completed_run(root):
    run, metrics = read_json(root / "run.json"), read_json(root / "metrics.json")
    settings = run["settings"]
    budget = settings["ppo"]["updates"]
    if not (run["status"] == "passed" and
            run["completed_updates"] == metrics["completed_updates"] == budget):
        raise ValueError(f"Final evaluation unavailable: {root} ({run['status']}, "
                         f"{run['completed_updates']}/{budget})")
    physical = settings["physical"]
    steps = round(physical["gamma_time"] / (physical["strength"] * physical["dt"]))
    arrays = {key: read_arrays(root / f"{name}.npz", steps, settings["eval_episodes"])
              for key, name in (("final", "evaluation"), ("initial_policy", "initial"),
                                ("zero_feedback_local", "zero_feedback"))}
    for key, data in arrays.items():
        for field, value in summarize(data).items():
            if field != "episodes":
                np.testing.assert_allclose(value, metrics["comparisons"][key][field],
                                           rtol=2e-6, atol=1e-7)
    return run, metrics, arrays


def fixed_reference(path, settings):
    reference = read_json(path)
    physical = settings["physical"]
    steps = round(physical["gamma_time"] / (physical["strength"] * physical["dt"]))
    if (reference["physical"] != physical or
            reference["eval_seed"] != settings["seed"] + 100000 or
            reference["episodes_per_case"] != settings["eval_episodes"]):
        raise ValueError("Fixed reference conditions differ from trained policy")
    arrays, summaries = {}, []
    for row in reference["fixed"]:
        source_path = Path(__file__).resolve().parents[1] / row["source_file"]
        if source(source_path)["sha256"] != row["source_sha256"]:
            raise ValueError(f"Fixed reference changed: {source_path}")
        if row["endpoint_index"] + 1 != steps:
            raise ValueError("Fixed reference endpoint differs from trained policy")
        key = row["mode"], row["scale"]
        if key in arrays:
            raise ValueError(f"Duplicate fixed reference: {key}")
        arrays[key] = read_arrays(source_path, steps, settings["eval_episodes"])
        stats = summarize(arrays[key])
        for field, value in stats.items():
            np.testing.assert_allclose(value, row[field], rtol=2e-6, atol=1e-7)
        summaries.append(dict(mode=row["mode"], scale=row["scale"], **stats))
    if set(arrays) != {(mode, scale) for mode in ("bounded", "unbounded") for scale in (.25, 1., 4.)}:
        raise ValueError("All six preset fixed references must be reported")
    return reference, arrays, summaries


def save_plot(output, paper, physical, arrays, fixed):
    times = np.arange(1, arrays["final"]["energy"].shape[0] + 1) * physical["strength"] * physical["dt"]
    task = "BHM U=0" if physical["task"] == "bhm" else "GHZ4"
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.8))
    for ax, metric in zip(axes, ("energy", "fidelity")):
        paper_times = paper.get("curve_fidelity_gamma_t", paper["curve_gamma_t"]) if metric == "fidelity" else paper["curve_gamma_t"]
        ax.plot(paper_times, paper[f"curve_{metric}_mean_approx"], "o-", ms=3,
                color="#805096", label=f"CPL figure (T={paper['gamma_T']:g}, approximate)")
        for key, label, color, style in (("final", "Final PPO", "#147C9C", "-"),
                ("zero_feedback_local", "Zero feedback", "#64748B", "--")):
            ax.plot(times, arrays[key][metric].mean(1), style, color=color,
                    label=f"{label} (T={physical['gamma_time']:g})")
        ax.set(xlabel=r"Measurement time $\gamma t$", ylabel="Mean fidelity" if metric == "fidelity" else "Mean energy",
               xlim=(0, max(paper["gamma_T"], physical["gamma_time"])))
        if metric == "fidelity":
            ax.set_ylim(-.03, 1.03)
        ax.grid(alpha=.2)
        ax.spines[["top", "right"]].set_visible(False)
    fig.suptitle(f"{task}: final policy and CPL paper", y=.98)
    fig.legend(*axes[0].get_legend_handles_labels(), loc="lower center", ncol=3,
               bbox_to_anchor=(.5, .055), fontsize=8, frameon=False)
    fig.text(.5, .015, "Means of all 1,000 trajectories; no postselection. T denotes gamma*T; author configuration partly unresolved.",
             ha="center", fontsize=8)
    fig.subplots_adjust(left=.07, right=.98, top=.88, bottom=.25, wspace=.24)
    for suffix in ("png", "svg"):
        fig.savefig(output / f"paper-comparison.{suffix}", dpi=180)
    plt.close(fig)
    if not fixed:
        return
    fig, axes = plt.subplots(2, 2, figsize=(11, 7.6))
    for row, mode in enumerate(("bounded", "unbounded")):
        for col, metric in enumerate(("energy", "fidelity")):
            ax = axes[row, col]
            ax.plot(times, arrays["final"][metric].mean(1), color="#147C9C", label="Final PPO")
            ax.plot(times, arrays["zero_feedback_local"][metric].mean(1), "--", color="#64748B", label="Zero feedback")
            for scale, color in zip((.25, 1., 4.), ("#DAA520", "#A34D32", "#805096")):
                ax.plot(times, fixed[(mode, scale)][metric].mean(1), color=color, label=f"Fixed scale {scale:g}")
            ax.set(xlabel=r"Measurement time $\gamma t$", ylabel=f"Mean {metric}", xlim=(0, physical["gamma_time"]),
                   title="Shared executed bounds [-5, 5]" if mode == "bounded" else "Unbounded fixed feedback (sensitivity)")
            if metric == "fidelity":
                ax.set_ylim(-.03, 1.03)
            ax.grid(alpha=.2)
            ax.spines[["top", "right"]].set_visible(False)
    fig.suptitle("BHM U=0: local analytic fixed references, all preset scales", y=.98)
    fig.legend(*axes[0, 0].get_legend_handles_labels(), loc="lower center", ncol=5,
               bbox_to_anchor=(.5, .035), fontsize=8, frameon=False)
    fig.text(.5, .012, "Shared initial-state / noise streams; 1,000 trajectories per case, not 7,000 independent samples. No new sampling.",
             ha="center", fontsize=8)
    fig.subplots_adjust(left=.07, right=.98, top=.90, bottom=.15, hspace=.46, wspace=.24)
    for suffix in ("png", "svg"):
        fig.savefig(output / f"fixed-comparison.{suffix}", dpi=180)
    plt.close(fig)


def compare(root, paper_path, output, previous=None, fixed_path=None):
    run, metrics, arrays = completed_run(root)
    settings, physical = run["settings"], run["settings"]["physical"]
    paper_document = read_json(paper_path)
    paper_key = "paper_bhm_u0" if physical["task"] == "bhm" else "paper_ghz4"
    if physical["task"] not in ("ghz4", "bhm") or (physical["task"] == "bhm" and physical["interaction"] != 0):
        raise ValueError("Only the current GHZ4 and BHM U=0 comparisons are supported")
    paper = paper_document[paper_key]
    report = dict(status="completed_comparison", paper_reproduced=False,
        created_at=datetime.now(timezone.utc).isoformat(), run=source(root / "run.json"),
        evaluation=source(root / "evaluation.npz"), paper_source=source(paper_path),
        selection=run["selection"], completed_updates=run["completed_updates"], settings=settings,
        independent_new_test_samples=0, paper=dict(gamma_T=paper["gamma_T"],
            fidelity_mean_text=paper["fidelity_mean_text"], energy_mean_figure_approx=paper["energy_mean_figure_approx"],
            energy_sd_figure_approx=paper.get("energy_sd_figure_approx")),
        local={key: summarize(data) for key, data in arrays.items()},
        same_terminal_time=bool(np.isclose(physical["gamma_time"], paper["gamma_T"])),
        limitations=["作者 ensemble=32、动作映射、首步测量、初态混入、GHZ 独立配置与模型选择仍有缺项。",
            "单训练种子；SD 为轨迹样本标准差，不含训练种子波动。",
            "论文曲线为矢量图近似读数，最终保真度引用正文；不是作者原始逐点数据。"])
    report["fidelity_pp_below_paper"] = 100 * (paper["fidelity_mean_text"] - report["local"]["final"]["final_fidelity_mean"])
    report["fidelity_distribution"] = fidelity_distribution(arrays["final"]["fidelity"][-1], paper["fidelity_mean_text"])
    if previous:
        old_run, _, old_arrays = completed_run(previous)
        old_settings = old_run["settings"]
        aligned_settings = dict(old_settings, physical=dict(old_settings["physical"], gamma_time=physical["gamma_time"]))
        if aligned_settings != settings:
            raise ValueError("Previous run differs in settings other than terminal time")
        old = summarize(old_arrays["final"])
        report["previous_long_horizon"] = dict(run=source(previous / "run.json"),
            evaluation=source(previous / "evaluation.npz"), gamma_T=old_run["settings"]["physical"]["gamma_time"],
            matched_settings_except_gamma_time=True,
            **old, new_minus_old_fidelity_pp=100 * (report["local"]["final"]["final_fidelity_mean"] - old["final_fidelity_mean"]))
    fixed = {}
    if fixed_path:
        reference, fixed, report["fixed"] = fixed_reference(fixed_path, settings)
        report["fixed_source"] = source(fixed_path)
        report["limitations"] += reference["limitations"]
    output.mkdir(parents=True, exist_ok=True)
    save_plot(output, paper, physical, arrays, fixed)
    paper_energy_sd = paper.get("energy_sd_figure_approx")
    paper_energy_sd_text = "未取得" if paper_energy_sd is None else f"约 {paper_energy_sd:.4f}"
    lines = ["# 测量反馈最终对照", "", f"任务：{physical['task']}；最终第 {run['completed_updates']:,} 次更新；全部 {settings['eval_episodes']:,} 条测试，无轨迹后选择。", "",
        f"本地终点 γT={physical['gamma_time']:g}；CPL 终点 γT={paper['gamma_T']:g}。" +
        ("时限相同，但作者完整配置仍有缺项。" if report["same_terminal_time"] else "时限不同，不能称同条件对照。"), "",
        "| 对象 | 平均能量 | 能量 SD | 平均保真度 | 保真度 SD（百分点） |",
        "| --- | ---: | ---: | ---: | ---: |",
        f"| CPL 原文 | 约 {paper['energy_mean_figure_approx']:.4f} | {paper_energy_sd_text} | {100*paper['fidelity_mean_text']:.2f}% | 未取得 |"]
    labels = {"final": "最终 PPO", "initial_policy": "初始策略（本地）", "zero_feedback_local": "零反馈（本地）"}
    rows = [(labels[key], stats) for key, stats in report["local"].items()]
    rows += [(f"固定反馈 {r['scale']:g}，{'执行裁剪' if r['mode']=='bounded' else '不裁剪'}", r) for r in report.get("fixed", [])]
    for label, s in rows:
        lines.append(f"| {label} | {s['final_energy_mean']:.6f} | {s['final_energy_sd']:.6f} | {100*s['final_fidelity_mean']:.4f}% | {100*s['final_fidelity_sd']:.4f} |")
    lines += ["", f"最终 PPO 比论文低 {report['fidelity_pp_below_paper']:.4f} 个百分点。"]
    if previous:
        old = report["previous_long_horizon"]
        lines += [f"旧 γT={old['gamma_T']:g} 策略终点保真度 {100*old['final_fidelity_mean']:.4f}%；本批变化 {old['new_minus_old_fidelity_pp']:+.4f} 个百分点。保存设置除终止时刻外相同；两者各自按指定终点训练，旧策略中点不代替短时限训练。单训练种子的变化不能确定跨种子的时限效应。"]
    distribution = report["fidelity_distribution"]
    quantiles = distribution["quantiles"]
    lines += ["", "补充分布分析（不用于选模型或筛选轨迹）：", "",
        f"最终保真度中位数为 {100*quantiles['p50']:.4f}%，第 10/90 百分位为 {100*quantiles['p10']:.4f}% / {100*quantiles['p90']:.4f}%。",
        f"全部 {distribution['episodes']:,} 条中，{distribution['count_fidelity_below_half']:,} 条低于 50%，{distribution['count_fidelity_above_099']:,} 条高于 99%。", "",
        "| 最终保真度分组 | 轨迹数 | 组内平均保真度 | 对总体论文差距的贡献（百分点） |",
        "| --- | ---: | ---: | ---: |"]
    for key, label in (("below_half", "低于 50%"), ("at_least_half", "至少 50%")):
        group = distribution["groups"][key]
        mean_text = "—" if group["mean_fidelity"] is None else f"{100*group['mean_fidelity']:.4f}%"
        lines.append(f"| {label} | {group['count']} | {mean_text} | {group['contribution_to_total_paper_gap_pp']:.4f} |")
    lines += ["", "两组贡献相加等于总体保真度差距；这是同一测试集的算术分解，不是删除失败轨迹后的成绩，也不能单独确定失败原因。"]
    lines += ["", "![论文与最终策略](paper-comparison.png)", ""]
    if fixed:
        lines += ["![本地固定反馈对照](fixed-comparison.png)", "", "三尺度预先固定并全部报告；不是作者选定基线。各组共用初态与噪声流，固定参照复用已确认的前十步，没有增加独立样本。", ""]
    lines += ["仍需保留的限制：", ""] + [f"- {item}" for item in report["limitations"]]
    (output / "comparison.md").write_text("\n".join(lines) + "\n")
    (output / "comparison.json").write_text(json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False) + "\n")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_directory", type=Path)
    parser.add_argument("--paper-data", type=Path, required=True)
    parser.add_argument("--previous-run", type=Path)
    parser.add_argument("--fixed-reference", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--wait", action="store_true", help="Wait up to 24 hours for this existing run to finish; never start or resume training")
    args = parser.parse_args()
    if args.wait:
        deadline = time.monotonic() + 24 * 3600
        print(f"Waiting for final training and evaluation: {args.run_directory}", flush=True)
        while True:
            try:
                run = read_json(args.run_directory / "run.json")
            except json.JSONDecodeError:
                # The existing trainer rewrites run.json at checkpoints.
                run = {}
            if run.get("status") == "passed":
                break
            if run.get("status") not in (None, "running", "partial"):
                raise ValueError(f"Training did not finish: {run.get('status')}")
            if time.monotonic() >= deadline:
                raise TimeoutError("Training still incomplete after 24 hours; no final comparison written")
            time.sleep(30)
    report = compare(args.run_directory, args.paper_data,
        args.output or args.run_directory / "final-comparison", args.previous_run, args.fixed_reference)
    print(json.dumps(dict(status=report["status"], local=report["local"],
                         fidelity_pp_below_paper=report["fidelity_pp_below_paper"]), ensure_ascii=False))


if __name__ == "__main__":
    main()
