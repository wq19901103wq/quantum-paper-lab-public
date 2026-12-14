"""Compare newly trained SAC policies with the Peters revised Fig. 4 source data."""
import argparse
import fcntl
from importlib.metadata import version
import json
from pathlib import Path
import platform
import sys

import numpy as np


DRAW_COUNT = 2000
BOOTSTRAP_SEED = 4026
HOT = "hot_delta12p5"
SOURCE = "https://github.com/math2peters/deep_RL_cavity_feedback_cooling/tree/ad938ca8c7643891f7e21e0e93caba17471b89c9"
FAMILY = {"mlp": "小 MLP", "mlp_large": "大 MLP", "affine": "仿射策略"}


def read_json(path):
    return json.loads(path.read_text())


def write_atomic(path, content):
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(content)
    temp.replace(path)


def metric_array(records, metric):
    if metric == "energy":
        return np.stack([np.where(r["retained"], r["energy20"], np.nan) for r in records])
    return np.stack([100. * r["retained"] for r in records])


def compare_bar(author, local, metric, reference):
    from src.evaluation.fig4 import metric_mean

    mean_a, se_a = metric_mean(author, metric)
    mean_b, se_b = metric_mean(local, metric)
    np.testing.assert_allclose([mean_a, se_a], [reference["mean"], reference["bootstrap_se"]],
                               atol=1e-11, rtol=1e-13)
    a, b = (metric_array(records, metric) for records in (author, local))
    n, episodes = a.shape
    rng = np.random.default_rng(BOOTSTRAP_SEED)
    paired = []
    for _ in range(DRAW_COUNT):
        rows = rng.integers(n, size=(n, 1))
        cols = rng.integers(episodes, size=episodes)
        paired.append(np.nanmean(np.nanmean(b[rows, cols], axis=1)) -
                      np.nanmean(np.nanmean(a[rows, cols], axis=1)))
    delta = mean_b - mean_a
    threshold = 1.96 * float(np.std(paired))
    return dict(author=mean_a, trained=mean_b, delta=delta, author_se=se_a, trained_se=se_b,
                tolerance=threshold, passed=bool(abs(delta) <= threshold + np.spacing(max(abs(mean_a), abs(mean_b)))))


def compare_curve(author, local):
    from src.evaluation.fig4 import cooling_curve

    t, a, se_a = cooling_curve(author)
    t_b, b, se_b = cooling_curve(local)
    np.testing.assert_array_equal(t, t_b)
    assert len(t) == 100
    rng = np.random.default_rng(BOOTSTRAP_SEED)
    n = len(author)
    indices = rng.integers(n, size=(DRAW_COUNT, n))

    def pooled_curves(records):
        counts = np.asarray([int(r["curve_n"]) for r in records])
        sums = np.stack([r["curve_mean"] for r in records]) * counts[:, None]
        return sums[indices].sum(axis=1) / counts[indices].sum(axis=1)[:, None]

    delta = b - a
    paired = pooled_curves(local) - pooled_curves(author)
    sd = paired.std(axis=0)
    spacing = np.spacing(np.maximum(np.abs(a), np.abs(b)))
    standardized = np.divide(np.abs(paired - delta), sd, out=np.zeros_like(paired), where=sd > spacing)
    critical = float(np.quantile(standardized.max(axis=1), 0.95))
    threshold = critical * sd
    valid = np.abs(delta) <= threshold + spacing
    return dict(time_ms=t.tolist(), author=a.tolist(), trained=b.tolist(), delta=delta.tolist(),
                author_sem=se_a.tolist(), trained_sem=se_b.tolist(), tolerance=threshold.tolist(),
                max_abs_delta=float(np.abs(delta).max()), points_passing=int(valid.sum()),
                outside_band_times_ms=t[~valid].tolist(), passed=bool(valid.all()))


def load_seed(policy, output, archive, paper_weights, seeds, noise):
    from src.evaluation.fig4 import FIELDS, sha256, validate_record

    name = policy["id"]
    folder = output / "training" / policy["scenario"] / name
    log = read_json(folder / "result.json")
    config = read_json(folder / "config.json")
    assert (config["noise_model"], config["actor"], config["seed"], config["scenario"]) == (
        noise, policy["family"], policy["training_seed"], policy["scenario"])
    assert config["total_timesteps"] == policy["training_steps"]
    assert log["policy"] == name and log["test_episodes"] == len(seeds)
    assert log["best_sha256"] == config["checkpoints_sha256"]["best_model.zip"] == sha256(folder / "best_model.zip")
    with np.load(folder / "evaluations.npz") as history:
        times = history["timesteps"]
        rewards = history["results"].mean(axis=1)
        np.testing.assert_array_equal(times, np.arange(100000, 1000001, 100000))
        assert history["results"].shape == (10, 100)
        assert int(times[np.argmax(rewards)]) == log["selected_step"]
        assert rewards.max() == log["mean_validation_reward"]
    path = output / "evaluations" / f"{name}.npz"
    author = {k: archive[f"{name}/{k}"] for k in FIELDS}
    with np.load(path) as record:
        assert record["noise_model"].item() == noise
        local = {k: record[k] for k in FIELDS}
    for record in (author, local):
        validate_record(record, seeds)
    details = dict(**log, training_steps=config["total_timesteps"], updates=config["gradient_updates"],
                   evaluation_sha256=sha256(path), validation_mean_rewards=rewards.tolist())
    assert config["gradient_updates"] == (506880 if policy["family"] == "mlp_large" else 126720)
    with np.load(folder / "actor.npz") as fresh:
        keys = [k for k in paper_weights.files if k.startswith(name + "/")]
        assert set(keys) == set(fresh.files) and keys
        details["actor_tensors_identical"] = all(np.array_equal(fresh[k], paper_weights[k]) for k in keys)
    details["test_arrays_identical"] = all(np.array_equal(local[k], author[k], equal_nan=True) for k in FIELDS)
    for metric in ("energy", "retention"):
        a, b = [float(np.nanmean(metric_array([r], metric))) for r in (author, local)]
        details[metric] = dict(author=a, trained=b, delta=b - a)
    assert int(local["curve_n"]) == log["survived"]
    np.testing.assert_allclose(details["energy"]["trained"], log["survivor_energy_546us_uK"], rtol=1e-14)
    return author, local, details


def report(result, published):
    bars = result["bars"]
    count = len(result["seeds"])
    lines = ["# Peters 修订图 4 · SAC 从头训练", "",
             f"已完成 {count}/30 个完整预算的训练和测试，每个策略测试 1,000 回合。"
             f"已形成 {len(bars)}/6 组五种子对照。", "",
             "## 图 4a、4b", "",
             "能量是最终幸存原子在反馈开始后 546 μs 的平均轴向能量。存活率的分母为所有测试回合。"
             "每组五个训练种子等权。差值为重训减论文，容限是配对重抽样所得差值标准差的 1.96 倍。", "",
             "| 工况 | 策略 | 论文能量（μK） | 重训能量（μK） | 差 / 容限（μK） | 论文存活率 | 重训存活率 | 差 / 容限（百分点） | 能量／存活率达标 |",
             "|---|---|---:|---:|---:|---:|---:|---:|---|"]
    for scenario, label in [("nominal", "标准"), (HOT, "高温")]:
        for family, family_label in FAMILY.items():
            ref = published[scenario][family]
            item = bars.get(f"{scenario}/{family}", {})
            energy, retention = item.get("energy"), item.get("retention")
            row = [label, family_label, f'{ref["energy"]["mean"]:.3f}',
                   f'{energy["trained"]:.3f}' if energy else "待齐",
                   f'{energy["delta"]:+.3f} / ±{energy["tolerance"]:.3f}' if energy else "—",
                   f'{ref["retention"]["mean"]:.2f}%',
                   f'{retention["trained"]:.2f}%' if retention else "待齐",
                   f'{retention["delta"]:+.2f} / ±{retention["tolerance"]:.2f}' if retention else "—",
                   "／".join("是" if item[m]["passed"] else "否" for m in ("energy", "retention")) if item else "待齐"]
            lines.append("| " + " | ".join(row) + " |")
    if result["seeds"]:
        lines.extend(["", "## 各种子的配对测试", "",
                      "每项都已完成全部训练。表内论文单种子值由同版作图轨迹计算，验证奖励只用于选择检查点。", "",
                      "| 策略编号 | 入选步数 | 存活数 | 论文能量（μK） | 重训能量（μK） | 差（μK） | 论文存活率 | 重训存活率 | 差（百分点） |",
                      "|---|---:|---:|---:|---:|---:|---:|---:|---:|"])
        for name, item in result["seeds"].items():
            e, r = item["energy"], item["retention"]
            lines.append(f'| {name} | {item["selected_step"]:,} | {item["survived"]:,} | '
                         f'{e["author"]:.3f} | {e["trained"]:.3f} | {e["delta"]:+.3f} | '
                         f'{r["author"]:.1f}% | {r["trained"]:.1f}% | {r["delta"]:+.1f} |')
    if result["hot_curves"]:
        lines.extend(["", "## 图 4c", "",
                      "高温工况下合并五个种子的最终幸存轨迹。下表列出 2.7027 ms 的能量，以及整条曲线与原图的最大偏差。", "",
                      "| 策略 | 论文末点（μK） | 重训末点（μK） | 末点差（μK） | 最大绝对差（μK） | 同时容限内时点 |",
                      "|---|---:|---:|---:|---:|---:|"])
        for family, c in result["hot_curves"].items():
            lines.append(f'| {FAMILY[family]} | {c["author"][-1]:.3f} | {c["trained"][-1]:.3f} | '
                         f'{c["delta"][-1]:+.3f} | {c["max_abs_delta"]:.3f} | {c["points_passing"]}/100 |')
        lines.extend(["", "![高温工况逐点能量与相对原图的差值](hot-curves.png)"])
    lines.extend(["", "## 结论", ""])
    if result["passed"] is None:
        lines.append("全部组合完成后，按开跑前约定的标准判断 SAC 重训是否复现图 4。")
    else:
        passed_bars = sum(m["passed"] for bar in bars.values() for m in bar.values())
        passed_curves = sum(c["passed"] for c in result["hot_curves"].values())
        lines.append(f"12 项柱图指标中 {passed_bars} 项在容限内，3 条高温冷却曲线中 {passed_curves} 条整条在容限内。"
                     "下表比较六种反馈控制器在高温工况的 546 μs 能量，按本次能量从低到高排列。"
                     "三种传统控制器沿用[此前的独立测试结果](../cavity-full-20261102/Fig4.json)。")
        names = {**FAMILY, "differentiator": "微分反馈", "kalman": "Kalman 滤波", "particle": "粒子滤波"}
        lines.extend(["", "| 控制器 | 论文（μK） | 本次（μK） | 本次减论文（μK） |",
                      "|---|---:|---:|---:|"])
        for family, energy in sorted(result["hot_energy_uK"].items(), key=lambda pair: pair[1]):
            reference = published[HOT][family]["energy"]["mean"]
            lines.append(f"| {names[family]} | {reference:.3f} | {energy:.3f} | {energy-reference:+.3f} |")
        lines.extend(["", f'论文中能量最低的是大 MLP，本次最低的是{names[result["lowest_hot_controller"]]}。'])
        lines.append("SAC 重训达到预定标准。" if result["passed"] else "SAC 重训与原图仍有差异，未达到预定标准。")
    lines.extend(["", "[作者作图数据](" + SOURCE.replace("/tree/", "/blob/") +
                  "/outputs/Fig4.json) · [训练及判据](protocol.json) · [逐项标准误、容限和曲线](metrics.json)", ""])
    return "\n".join(lines)


def plot_curves(curves, output):
    from matplotlib.figure import Figure

    fig = Figure(figsize=(8, 2.7 * len(curves)), layout="constrained")
    axes = fig.subplots(len(curves), 2, squeeze=False)
    labels = {"mlp": "16 × 16 MLP", "mlp_large": "64 × 64 MLP", "affine": "Affine"}
    for (family, c), (energy, difference) in zip(curves.items(), axes):
        t = np.asarray(c["time_ms"])
        energy.plot(t, c["trained"], color="#007766", label="Retrained")
        energy.plot(t, c["author"], "o", mfc="white", mec="#292f5b", markevery=5, ms=4,
                    label="Paper (every 5th point)")
        energy.set_ylabel("Axial energy (µK)")
        energy.set_title(labels[family])
        threshold = np.asarray(c["tolerance"])
        difference.fill_between(t, -threshold, threshold, color="#d2e5f1", label="Simultaneous tolerance")
        difference.axhline(0, lw=.7, color="#555555")
        difference.plot(t, c["delta"], color="#a64b29", label="Retrained − paper")
        difference.set_ylabel("Energy difference (µK)")
        for ax in (energy, difference):
            ax.legend(frameon=False, fontsize=8)
            ax.spines[["top", "right"]].set_visible(False)
            ax.set_xlim(t[0], t[-1])
    for ax in axes[-1]:
        ax.set_xlabel("Time after feedback starts (ms)")
    fig.savefig(output / "hot-curves.png", dpi=170)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--partial", action="store_true", help="Include completed seeds while the other jobs run")
    args = parser.parse_args()
    sys.path.insert(0, str(args.source.resolve()))
    with (args.output / "comparison.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        compare(args)


def compare(args):
    from src.evaluation.fig4 import DATA, LEARNED, SCENARIOS, manifest, sha256
    info = manifest()
    assert info["noise_model"] == "domokos-corrected-v5"
    seeds = np.arange(3000000, 3001000)
    assert (info["seed_start"], info["episodes"]) == (seeds[0], len(seeds))
    published = read_json(args.source / "outputs/Fig4.json")
    output = args.output
    bars, curves, details = {}, {}, {}
    with np.load(DATA / "evaluations.npz") as archive, np.load(DATA / "actors.npz") as paper_weights:
        for scenario in SCENARIOS:
            for family in LEARNED:
                policies = [p for p in info["policies"] if (p["scenario"], p["family"]) == (scenario, family)]
                assert [p["training_seed"] for p in policies] == [11, 22, 33, 44, 55]
                author, local = [], []
                for p in policies:
                    if args.partial and not (output / "training" / scenario / p["id"] / "result.json").exists():
                        continue
                    a, b, details[p["id"]] = load_seed(p, output, archive, paper_weights, seeds, info["noise_model"])
                    author.append(a)
                    local.append(b)
                if len(local) == 5:
                    bars[f"{scenario}/{family}"] = {
                        m: compare_bar(author, local, m, published[scenario][family][m]) for m in ("energy", "retention")}
                    if scenario == HOT:
                        curves[family] = compare_curve(author, local)
    passed, winner, hot_energy = None, None, {}
    if len(details) == 30:
        previous = Path(__file__).resolve().parents[1] / "results/cavity-full-20261102/Fig4.json"
        traditional = read_json(previous)[HOT]
        hot_energy = {f: traditional[f]["energy"]["mean"] for f in ("differentiator", "particle", "kalman")}
        hot_energy.update({f: bars[f"{HOT}/{f}"]["energy"]["trained"] for f in LEARNED})
        winner = min(hot_energy, key=hot_energy.get)
        passed = (all(m["passed"] for row in bars.values() for m in row.values())
                  and all(c["passed"] for c in curves.values())
                  and all(hot_energy["mlp_large"] < v for f, v in hot_energy.items() if f != "mlp_large"))
    result = dict(bars=bars, hot_curves=curves, hot_energy_uK=hot_energy,
                  lowest_hot_controller=winner, passed=passed, seeds=details)
    run = dict(status="in_progress" if passed is None else ("passed" if passed else "outside_tolerance"),
               paper_reproduced=False, scope="Independent SAC training and testing, revised Fig. 4a–c.",
               command='python "$CONTROL/scripts/peters_sac.py" --source "$AUTHOR_REPO" --output "$OUT" --jobs 2',
               noise_model=info["noise_model"], test_seed_range=[int(seeds[0]), int(seeds[-1])],
               source=SOURCE, protocol_sha256=sha256(output / "protocol.json"), reference_sha256=info["files_sha256"],
               training_steps_completed_seeds=sum(d["training_steps"] for d in details.values()),
               gradient_updates_completed_seeds=sum(d["updates"] for d in details.values()),
               policies_trained_and_tested=len(details), new_test_episodes=len(details)*len(seeds),
               python=platform.python_version(), platform=platform.platform(),
               packages={p: version(p) for p in ("torch", "stable-baselines3", "numpy", "scipy", "gymnasium", "numba", "sdeint")})
    for name, data in [("metrics.json", result), ("run.json", run)]:
        write_atomic(output / name, json.dumps(data, indent=2, allow_nan=False) + "\n")
    if curves:
        plot_curves(curves, output)
    write_atomic(output / "comparison.md", report(result, published))
    print(run["status"], len(details), "of 30 policies trained and tested")
    if passed is False and not args.partial:
        sys.exit(1)


if __name__ == "__main__":
    main()
