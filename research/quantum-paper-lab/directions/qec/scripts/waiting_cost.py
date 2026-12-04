"""复用延迟丢失样本，解析扫描假设下游存储代价；不是新增量子电路。"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import platform
import resource
import sys
import time

import numpy as np

FLIPS = [0, 0.00001, 0.0001, 0.0005, 0.001, 0.01]
LOSSES = [0, 0.0001, 0.0005, 0.001]
SEEDS = [101, 102, 103]


def channel(p, loss, hold):
    """独立逐间隔通道合成：翻转按奇偶，丢失为吸收事件。"""
    if not (0 <= p <= 0.5 and 0 <= loss <= 1 and hold >= 0):
        raise ValueError("invalid channel")
    return (1 - (1 - 2*p)**hold)/2, 1 - (1-loss)**hold


def risk(error, q, loss):
    """返回幸存条件错误与不后选择失败；支持逐 shot 的 0/1 错误。"""
    conditional = error + (1-2*error)*q
    return conditional, loss + (1-loss)*conditional


def paired_reduction(before, after):
    """新通道已边缘化；区间仅描述旧独立 shots 的抽样波动。"""
    diff = np.asarray(before) - np.asarray(after)
    mean = float(diff.mean())
    se = float(diff.std(ddof=1) / np.sqrt(diff.size))
    return dict(mean=mean, normal95=[mean-1.96*se, mean+1.96*se])


def break_even(a, b):
    """累计额外翻转/丢失分别单独存在时的平衡点；不裁掉负点估计。"""
    return dict(flip_probability=(a-b)/(1-2*b), loss_probability=(a-b)/(1-b))


def source_data(folder):
    """读取已保存的配对预测及精确联合分布，核对与旧统计一致。"""
    metrics = json.loads((folder / "metrics.json").read_text())
    batches = []
    for seed in SEEDS:
        with np.load(folder / f"shots-{seed}.npz", allow_pickle=False) as data:
            a = (data["no_herald"] != data["truth"]).astype(float)
            b = (data["offline"] != data["truth"]).astype(float)
            assert len(a) == 20000
            batches.append((a, b))
    a, b = [np.concatenate([batch[i] for batch in batches]) for i in range(2)]
    assert int(a.sum()) == metrics["no_herald"]["errors"]
    assert int(b.sum()) == metrics["herald"]["errors"]
    with np.load(folder / "model.npz", allow_pickle=False) as model:
        weighted = model["priors"][:, None, None] * model["joints"]
    exact_a = float(weighted.sum(0).min(1).sum())
    exact_b = float(weighted[0].min(1).sum() + weighted[1:].sum(0).min(1).sum())
    assert np.isclose(exact_a, metrics["exact_expected_ler"]["no_herald"], rtol=0, atol=1e-14)
    assert np.isclose(exact_b, metrics["exact_expected_ler"]["herald"], rtol=0, atol=1e-14)
    return a, b, exact_a, exact_b, batches


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=Path("results/delayed-loss-20261101"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    start, cpu = time.perf_counter(), time.process_time()
    a, b, exact_a, exact_b, batches = source_data(args.input)
    args.output.mkdir(parents=True, exist_ok=False)
    files = [args.input / n for n in ["run.json", "metrics.json", "model.npz",
                                      *[f"shots-{s}.npz" for s in SEEDS]]]
    script = Path(__file__)
    protocol = script.parent.parent / "WAITING_COST_PROTOCOL.md"
    sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
    run = dict(status="running", paper_reproduced=False,
               scope="local_downstream_wait_sensitivity", command=sys.argv,
               started_utc=datetime.now(timezone.utc).isoformat(),
               reused_shots=len(a), new_shots=0, seeds=SEEDS,
               channel_method="analytic_marginalization", selection="full_fixed_grid",
               grid=dict(p=FLIPS, loss=LOSSES, delay=[0, 1, 2], hold=[0, 1, 2]),
               platform=platform.platform(), python=sys.version, numpy=np.__version__,
               input_sha256={str(path): sha(path) for path in files},
               script_sha256=sha(script), protocol_sha256=sha(protocol))
    (args.output / "run.json").write_text(json.dumps(run, indent=2)+"\n")

    def emit(row):
        line = json.dumps(row)
        print(line, flush=True)
        with (args.output / "run.log").open("a") as f:
            f.write(line+"\n")

    baseline = dict(sample=dict(no_herald=float(a.mean()), herald=float(b.mean()),
                                paired=paired_reduction(a, b)),
                    exact=dict(no_herald=exact_a, herald=exact_b))
    thresholds = dict(exact=break_even(exact_a, exact_b),
                      sample_point=break_even(float(a.mean()), float(b.mean())),
                      per_seed=[dict(seed=s, **break_even(float(x.mean()), float(y.mean())))
                                for s, (x, y) in zip(SEEDS, batches)])
    emit(dict(stage="baseline_and_break_even", baseline=baseline, thresholds=thresholds))
    rows = []
    for delay in range(3):
        early, early_exact = (b, exact_b) if delay == 0 else (a, exact_a)
        for hold in range(3):
            initial, initial_exact = (b, exact_b) if hold >= delay else (a, exact_a)
            for p in FLIPS:
                for loss in LOSSES:
                    q, cumulative_loss = channel(p, loss, hold)
                    cond, fail = risk(initial, q, cumulative_loss)
                    cond_exact, fail_exact = risk(initial_exact, q, cumulative_loss)
                    _, common_early = risk(early, q, cumulative_loss)
                    _, common_exact = risk(early_exact, q, cumulative_loss)
                    rows.append(dict(delay=delay, hold=hold, p_per_interval=p,
                                     loss_per_interval=loss, cumulative_flip=q,
                                     cumulative_loss=cumulative_loss, herald_available=hold >= delay,
                                     sample=dict(conditional_error=float(cond.mean()),
                                                 failure=float(fail.mean()),
                                                 early_release_failure=float(early.mean()),
                                                 common_deadline_early_failure=float(common_early.mean()),
                                                 vs_early_release=paired_reduction(early, fail),
                                                 vs_common_deadline=paired_reduction(common_early, fail)),
                                     exact=dict(conditional_error=cond_exact, failure=fail_exact,
                                                early_release_failure=early_exact,
                                                common_deadline_early_failure=common_exact,
                                                reduction_vs_early_release=early_exact-fail_exact,
                                                reduction_vs_common_deadline=common_exact-fail_exact)))
        selected = [r for r in rows if r["delay"] == delay and r["hold"] == delay
                    and r["loss_per_interval"] == 0 and r["p_per_interval"] in (0, 0.0001, 0.0005, 0.001)]
        emit(dict(stage="wait_until_herald", delay=delay,
                  examples=[dict(p_per_interval=r["p_per_interval"],
                                 sample_failure=r["sample"]["failure"],
                                 exact_failure=r["exact"]["failure"]) for r in selected]))
    times = []
    for gamma in [0.01, 0.1, 1.0]:
        times.append(dict(assumed_effective_flip_hazard_per_second=gamma,
                          extra_loss=0,
                          exact_break_even_seconds=-math.log1p(-2*thresholds["exact"]["flip_probability"])/(2*gamma),
                          sample_point_break_even_seconds=-math.log1p(-2*thresholds["sample_point"]["flip_probability"])/(2*gamma)))
    summary = dict(primary_metric="downstream_conditional_error_probability",
                   supplementary_metric="downstream_loss_or_error_probability",
                   probability_units="[0,1]", reused_shots=len(a), baseline=baseline,
                   thresholds=thresholds, hypothetical_time_budgets=times, conditions=rows,
                   uncertainty="paired normal95 over reused shots after analytic channel marginalization; fixed parameters only",
                   costs=dict(main_wall_seconds=time.perf_counter()-start,
                              main_cpu_seconds=time.process_time()-cpu,
                              process_peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
                              * (1 if sys.platform == "darwin" else 1024)))
    (args.output / "metrics.json").write_text(json.dumps(summary, indent=2)+"\n")
    run.update(status="passed", condition_count=len(rows), costs=summary["costs"])
    (args.output / "run.json").write_text(json.dumps(run, indent=2)+"\n")
    emit(dict(stage="complete", conditions=len(rows), time_budgets=times, costs=summary["costs"]))


if __name__ == "__main__":
    main()
