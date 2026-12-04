"""复用 localuf 的逐轮 Snowflake 与 FM(UF)，保存主指标、成本和短流输出。

直接调用作者方案的 run；此处只处理参数、随机种子、日志与结果汇总。
运行约定见 SNOWFLAKE_PROTOCOL.md。pilot 用 --groups 100 --seeds 999。
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import random
import resource
import statistics
import subprocess
import sys
import time

COMMIT = "daf81a10ed5d201c0bcaf6a1d5cdc6563a06b96c"
METHODS = ("Snowflake", "FM(UF)")


def write_json(path, value):
    """UTF-8 保存结果；同一运行内部仅最终汇总写一次。"""
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n")


def peak_rss_bytes():
    """macOS 的 ru_maxrss 已是 byte；Linux 为 KiB，且均为进程累计峰值。"""
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return int(rss if sys.platform == "darwin" else rss * 1024)


def make_decoder(method, d):
    """固定论文电路级 balanced 模型和两种方案的窗口。"""
    from localuf import Surface
    from localuf.decoders import Snowflake, UF

    snow = method == "Snowflake"
    code = Surface(d, noise="circuit-level", scheme="frugal" if snow else "forward",
                   commit_height=1 if snow else d,
                   buffer_height=2*(d//2) if snow else d,
                   parametrization="balanced", demolition=False, monolingual=False)
    decoder = (Snowflake(code, merger="slow", schedule="2:1", unrooter="full")
               if snow else UF(code, dynamic=False, inclination="default"))
    return code, decoder


def run_one(method, d, p, groups, seed):
    """计数包含作者边界处理；不把稳态 groups 误用作完整分母。"""
    random.seed(seed)
    wall, cpu = time.perf_counter(), time.process_time()
    code, decoder = make_decoder(method, d)
    setup_wall = time.perf_counter() - wall
    setup_cpu = time.process_time() - cpu
    wall, cpu = time.perf_counter(), time.process_time()
    kwargs = {"time_only": "all", "metrics": ()} if method == "Snowflake" else {}
    flips, denominator = code.SCHEME.run(decoder, p, groups, **kwargs)
    elapsed, cpu_seconds = time.perf_counter()-wall, time.process_time()-cpu
    assert denominator == groups + 2  # Only the fixed odd distances / windows here.
    result = dict(method=method, distance=d, p=p, seed=seed, steady_groups=groups,
                  logical_flips=flips, denominator_d_round_groups=denominator,
                  noisy_rounds=denominator*d, flip_frequency_per_d_rounds=flips/denominator,
                  setup_wall_seconds=setup_wall, setup_cpu_seconds=setup_cpu,
                  simulation_wall_seconds=elapsed, simulation_cpu_seconds=cpu_seconds,
                  process_peak_rss_bytes=peak_rss_bytes(),
                  wall_seconds_per_noisy_round=elapsed/(denominator*d))
    if method == "Snowflake":
        steps = code.SCHEME.step_counts
        result["author_returned_all_timesteps_per_d_rounds"] = dict(
            mean=statistics.mean(steps), min=min(steps), max=max(steps), count=len(steps))
        result["decode_calls_including_cleanse"] = (groups+4)*d
    print(json.dumps(result, ensure_ascii=False), flush=True)
    return result


def short_trace(output_dir):
    """包住作者 decode，仅记录输入/底层输出；仍由 Frugal.run 推进边界。

    短流从首次输入到 2h 清空全部保留。再用同一输入只重放 decoder，
    确认导出的修正不依赖模拟器的真实错误或 pairs 统计状态。
    """
    d, groups, seed, p = 3, 10, 4242, 0.005
    random.seed(seed)
    code, decoder = make_decoder("Snowflake", d)
    h = code.SCHEME.WINDOW_HEIGHT
    original = decoder.decode
    rows = []
    # _LOWEST_EDGES is the author's documented bit order; keep coordinates with it.
    edge_lookup = {id(edge): index for index, edge in decoder.EDGES.items()}
    edge_order = [edge_lookup[id(edge)] for edge in decoder._LOWEST_EDGES]

    def capture(syndrome, **kwargs):
        if not hasattr(decoder, "floor_history"):
            decoder.init_history()  # Frugal.run has already reset the decoder.
        i = len(rows)
        phase = ("warmup" if i < h else "steady" if i < h+groups*d
                 else "terminal_noisy" if i < h+(groups+1)*d else "cleanse")
        start = time.perf_counter()
        steps = original(syndrome, log_floor_history=True, **kwargs)
        rows.append(dict(input_index=i, phase=phase, input_defects=sorted(syndrome),
                         input_defect_count=len(syndrome), author_all_timesteps=steps,
                         decode_wall_seconds=time.perf_counter()-start,
                         floor_bits=decoder.floor_history[-1],
                         floor_ones=decoder.floor_history[-1].count("1"),
                         remaining_defects=len(decoder.syndrome)))
        return steps

    decoder.decode = capture
    flips, denominator = code.SCHEME.run(decoder, p, groups, time_only="all")
    assert len(rows) == (groups+4)*d and len(decoder.syndrome) == 0
    with (output_dir / "round-trace.jsonl").open("w") as file:
        for row in rows:
            file.write(json.dumps(row) + "\n")
    _, replay = make_decoder("Snowflake", d)
    replay.init_history()
    for row in rows:
        steps = replay.decode({tuple(v) for v in row["input_defects"]},
                              log_floor_history=True, time_only="all")
        assert replay.floor_history[-1] == row["floor_bits"]
        assert steps == row["author_all_timesteps"]
    # Record the actual all-vs-merging count difference, without treating it as
    # a calibrated device clock or silently correcting the author's return value.
    _, merging = make_decoder("Snowflake", d)
    merging_steps = [merging.decode({tuple(v) for v in row["input_defects"]},
                                    time_only="merging") for row in rows]
    deltas = sorted({row["author_all_timesteps"]-m
                     for row, m in zip(rows, merging_steps)})
    metadata = dict(distance=d, p=p, seed=seed, steady_groups=groups,
                    window_height=h, decode_calls=len(rows), logical_flips=flips,
                    denominator_d_round_groups=denominator, final_defects=len(decoder.syndrome),
                    nonzero_floor_outputs=sum(r["floor_ones"] > 0 for r in rows),
                    syndrome_only_replay_matches=True, floor_edge_order=edge_order,
                    floor_semantics="correction bits about to drop, before loading this input; graph edges, not physical gate commands",
                    all_minus_merging_per_call=deltas,
                    trace_path="round-trace.jsonl")
    write_json(output_dir / "trace-metadata.json", metadata)
    print("TRACE " + json.dumps({k:v for k,v in metadata.items() if k != "floor_edge_order"}), flush=True)
    return metadata


def main():
    """正式默认预算只在 pilot 后固定；所有种子均汇总，支持保存 pilot。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--upstream", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--groups", type=int, default=10000)
    parser.add_argument("--seeds", type=int, nargs="+", default=[101, 102, 103])
    args = parser.parse_args()
    if args.groups < 1:
        parser.error("groups must be positive")
    checkout = args.upstream.resolve()
    head = subprocess.check_output(["git", "-C", str(checkout), "rev-parse", "HEAD"], text=True).strip()
    assert head == COMMIT
    # Execute exactly the inspected checkout; no copied or patched decoder code.
    sys.path.insert(0, str(checkout))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    if args.output.exists() or (args.output.parent / "records.jsonl").exists():
        parser.error("Use a new output directory")
    for d in (3, 5):
        for method in METHODS:
            control = run_one(method, d, 0, 2, 0)
            assert control["logical_flips"] == 0
    trace = short_trace(args.output.parent)
    rows = []
    with (args.output.parent / "records.jsonl").open("x") as file:
        for d in (3, 5):
            for seed_label in args.seeds:
                for method_index, method in enumerate(METHODS):
                    # Distinct streams; same seed label is NOT a paired noise trial.
                    seed = seed_label + 10000*d + 1000000*method_index
                    row = run_one(method, d, 0.005, args.groups, seed)
                    row["seed_label"] = seed_label
                    rows.append(row)
                    file.write(json.dumps(row) + "\n")
                    file.flush()
    summaries = []
    for d in (3, 5):
        for method in METHODS:
            subset = [r for r in rows if r["distance"] == d and r["method"] == method]
            rates = [r["flip_frequency_per_d_rounds"] for r in subset]
            flips = sum(r["logical_flips"] for r in subset)
            denom = sum(r["denominator_d_round_groups"] for r in subset)
            summaries.append(dict(distance=d, p=0.005, method=method,
                                  logical_flips=flips, denominator_d_round_groups=denom,
                                  flip_frequency_per_d_rounds=flips/denom,
                                  between_stream_sd=statistics.stdev(rates) if len(rates)>1 else None,
                                  streams=len(rates), simulation_wall_seconds=sum(r["simulation_wall_seconds"] for r in subset),
                                  simulation_cpu_seconds=sum(r["simulation_cpu_seconds"] for r in subset)))
    write_json(args.output, dict(scope="author_code_small_grid_streaming", paper_reproduced=False,
        upstream_commit=head, script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        protocol_sha256=hashlib.sha256((Path(__file__).parents[1]/"SNOWFLAKE_PROTOCOL.md").read_bytes()).hexdigest(),
        python=platform.python_version(), platform=platform.platform(), pythonhashseed=os.getenv("PYTHONHASHSEED"),
        model="unrotated surface Z memory; circuit-level balanced; demolition=False; monolingual=False",
        snowflake=dict(schedule="2:1",merger="slow",unrooter="full",time_only="all"),
        main_metric="logical flips / (noisy measurement rounds / d)",
        steady_groups_per_stream=args.groups, seed_labels=args.seeds,
        statistical_scope="independent seeded streams; descriptive SD, no independent-shot confidence interval",
        timing_scope="Python simulation including sampling, decoding, counting, warmup and flush; excluding construction/import/install",
        records=rows, summaries=summaries, trace=trace, process_peak_rss_bytes=peak_rss_bytes()))
    print("SUMMARY " + json.dumps(summaries), flush=True)


if __name__ == "__main__":
    main()
