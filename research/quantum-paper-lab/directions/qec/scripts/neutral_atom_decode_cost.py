"""固定作者 checkpoint 前缀，比较 LEPR、热推理耗时与模型存储。

复用 neutral_atom_decode 的作者统计；计时使用 PyTorch 官方 Timer。
每个配置/K/重复单独进程，防止已加载的大集成污染小集成的峰值内存。
MLE 只有缓存分数，因此不提供完整 Hybrid 或 MLE 在线延迟。
"""
import argparse
import json
import platform
from pathlib import Path
import resource
import subprocess
import sys
import time

import numpy as np
import torch
from torch.utils.benchmark import Timer

from neutral_atom_decode import ROOT, METHODS, aggregate, sha256

SIZES = (1, 2, 5, 10)
CASES = ("d5-X", "d3-X-ll")
BATCHES = (1, 64, 1024)


def save(path, value):
    """只在本次新目录写结果；拒绝静默输出 NaN/Infinity。"""
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+"\n")


def ensemble(predictions):
    """沿用作者 float64 数组、模型轴几何平均，包括零概率行为。"""
    with np.errstate(divide="ignore"):
        return np.exp(np.mean(np.log(predictions.T), axis=-1))


def fusion(ml, mle):
    """作者 NN:MLE=1:0.4 的加权几何平均，分数已按标签对齐。"""
    weights = np.tile([1, .4], (len(ml), 1))
    with np.errstate(divide="ignore"):
        return np.exp(np.mean(weights*np.log(np.stack((ml, mle), axis=-1)), axis=-1)
                      / np.mean(weights, axis=-1))


def accuracy(source):
    """全部配置重算效果；保留 bare 补充结果及与十模型配对的错例计数。"""
    original = json.loads((source/"metrics.json").read_text())
    inputs = {name: sha256(source/name) for name in ("metrics.json", "run.json")}
    loaded = []
    for group in original["groups"]:
        path = source/group["prediction_file"]
        inputs[path.name] = sha256(path)
        with np.load(path, allow_pickle=False) as data:
            loaded.append((group, {key: data[key] for key in data.files}))
    results, max_k10_difference = {}, 0.0
    for k in SIZES:
        groups = []
        for old, data in loaded:
            scores = {}
            for mode, suffix in enumerate(("", "bare")):
                ml = ensemble(data["model_predictions"][mode, :k])
                mle = data["MLE"+suffix]
                scores.update({"ML"+suffix: ml, "MLE"+suffix: mle,
                               "Hybrid"+suffix: fusion(ml, mle)})
            methods, paired = {}, {}
            for method in METHODS:
                score = scores[method]
                correct, reference = score < .5, data[method] < .5
                n = len(score)
                methods[method] = dict(errors=int(np.sum(~correct)), shots=n,
                    error_probability=float(1-np.mean(correct)),
                    standard_error=float(np.std(correct)/np.sqrt(n)),
                    ties_at_half=int(np.sum(score == .5)))
                paired[method] = dict(lost_correct=int(np.sum(~correct & reference)),
                    gained_correct=int(np.sum(correct & ~reference)))
                if k == 10:
                    max_k10_difference = max(max_k10_difference,
                                            float(np.max(np.abs(score-data[method]))))
                    assert np.array_equal(correct, reference), (old["id"], method)
            groups.append({**{key: old[key] for key in ("id", "distance", "basis", "quadrant", "shots")},
                           "methods": methods, "paired_vs_k10": paired})
        table, ratios = aggregate(groups)
        # 小 K 是新比较，不保留「是否与十模型归档相同」的误导性字段。
        for distance in table.values():
            for row in distance.values():
                row.pop("archive_percent")
                row.pop("matches_archive_4dp")
        results[str(k)] = dict(table=table, suppression_ratio=ratios, groups=groups)
        print("ACCURACY K="+str(k)+" "+" ".join(
            f"d{d} {m}={table[d][m]['lepr_percent']:.4f}%/round"
            for d in ("5", "3") for m in ("ML", "Hybrid")), flush=True)
    k10_table_equal = all(results["10"]["table"][d][m]["lepr"] == original["table"][d][m]["lepr"]
                          for d in ("5", "3") for m in METHODS)
    assert k10_table_equal and max_k10_difference < 1e-14
    return dict(selection="checkpoint prefixes 0..K-1; no test-based selection", sizes=results,
                source_files_sha256=inputs, k10_table_equal=k10_table_equal,
                k10_max_score_difference=max_k10_difference,
                config_records=sum(g["shots"] for g in original["groups"]))


def measurement(fn, batch):
    """中位数和 IQR 为一次 batch 调用；raw_times 为 number_per_run 次调用的块耗时。"""
    measured = Timer(stmt="fn()", globals={"fn": fn}, num_threads=4).blocked_autorange(min_run_time=.2)
    return dict(median_batch_seconds=measured.median, iqr_batch_seconds=measured.iqr,
                median_seconds_per_record=measured.median/batch,
                number_per_run=measured.number_per_run, raw_times_seconds=measured.raw_times)


def benchmark(args):
    """工作进程只加载所需 K 个模型；磁盘、加载和输入准备不在热计时区域。"""
    sys.path.insert(0, str(args.upstream/"ML_decoder"))
    from memory import MemorySimulator
    from noise_model import NoiseModel
    from data.memory_dataset import Preprocess
    from dense import DenseDecoder

    torch.set_num_threads(4)
    torch.set_float32_matmul_precision("medium")
    torch.manual_seed(0)
    np.random.seed(0)
    parts = args.worker.split("-")
    d, basis = int(parts[0][1:]), parts[1]
    quadrant = parts[2] if d == 3 else ""
    data_path = f"Data/Distance{d}/d{d}_{basis}_memory"+(f"_{quadrant}" if quadrant else "")+".npz"
    with np.load(args.upstream/data_path, allow_pickle=False) as data:
        # 只保留最大计时 batch，RSS 不含整个测试集的特征展开。
        raw_all = data["measurement_events"][:max(BATCHES)].copy()
    with np.load(args.source/f"{args.worker}-predictions.npz", allow_pickle=False) as old:
        reference_predictions = old["model_predictions"][0, :args.models, :max(BATCHES)].copy()
        mle_all = old["MLE"][:max(BATCHES)].copy()
    prep = Preprocess(basis=basis, d=d)
    sim = MemorySimulator(basis=basis, d=d, quadrant=quadrant,
                          noise_model=NoiseModel(NoiseModel.DEFAULT_NOISE_PARAMS))

    def preprocess(raw):
        detectors = sim.get_detectors(raw, randomise_loss=False, loss_state=0)
        return prep(raw, detectors, apply_flips=False, delete_loss=False)[0]

    paths = [args.upstream/f"ML_decoder/models/distance_{d}/mem-d{d}-{basis}-{quadrant}-{i}.ckpt"
             for i in range(args.models)]
    started = time.perf_counter()
    models = [DenseDecoder.load_from_checkpoint(str(path), mode="finetune",
              input_size=474 if d == 5 else 164, delete_loss=False, map_location="cpu").eval().cpu()
              for path in paths]
    load_seconds = time.perf_counter()-started

    def forward_ensemble(x):
        predictions = np.asarray([model(x).numpy().flatten() for model in models], dtype=np.float64)
        return ensemble(predictions)

    rows = []
    with torch.inference_mode():
        for batch in BATCHES:
            raw, mle = raw_all[:batch], mle_all[:batch]
            x = preprocess(raw)
            ml, ref = forward_ensemble(x), ensemble(reference_predictions[:, :batch])
            hybrid, ref_hybrid = fusion(ml, mle), fusion(ref, mle)
            consistency = dict(max_ml_score_difference=float(np.max(np.abs(ml-ref))),
                ml_classification_differences=int(np.sum((ml < .5) != (ref < .5))),
                hybrid_classification_differences=int(np.sum((hybrid < .5) != (ref_hybrid < .5))))
            stages = {
                "preprocess": lambda: preprocess(raw),
                "forward_ensemble": lambda: forward_ensemble(x),
                "cached_mle_fusion": lambda: fusion(ml, mle),
                "neural_pipeline": lambda: forward_ensemble(preprocess(raw)),
            }
            times = {name: measurement(fn, batch) for name, fn in stages.items()}
            rows.append(dict(batch=batch, consistency=consistency, timings=times))
            print(f"COST pass={args.repeat} {args.worker} K={args.models} batch={batch} "
                  f"pipeline={times['neural_pipeline']['median_batch_seconds']*1e3:.3f}ms "
                  f"amortized={times['neural_pipeline']['median_seconds_per_record']*1e6:.3f}us/record",
                  flush=True)
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return dict(case=args.worker, models=args.models, repeat=args.repeat, rows=rows,
        model_parameter_count=sum(p.numel() for model in models for p in model.parameters()),
        model_tensor_bytes=sum(t.numel()*t.element_size() for m in models
                               for t in list(m.parameters())+list(m.buffers())),
        checkpoint_bytes=sum(path.stat().st_size for path in paths),
        checkpoint_load_seconds=load_seconds,
        process_peak_rss_bytes=int(rss if sys.platform == "darwin" else rss*1024))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--source", type=Path, default=ROOT/"results/neutral-atom-decoding-20261101-r2")
    parser.add_argument("--upstream", type=Path, default=ROOT/".upstream/surface-code-15685795/Zenodo/SurfaceCodeData")
    parser.add_argument("--worker", choices=CASES)
    parser.add_argument("--models", type=int, choices=SIZES, default=1)
    parser.add_argument("--repeat", type=int, default=1)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Output already exists; choose a new path")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    if args.worker:
        save(args.output, benchmark(args))
        return

    started = time.perf_counter()
    manifest_path = ROOT/"references/zenodo-15685795-sha256.json"
    manifest = json.loads(manifest_path.read_text())
    for relative, expected in manifest["files"].items():
        if sha256(args.upstream/relative) != expected:
            raise ValueError(f"Author file differs: {relative}")
    effects = accuracy(args.source)
    save(args.output.parent/"accuracy.json", effects)
    # 顺序反转重复，避免只测一次或始终把 K=10 放在最后。工作进程绝不并行。
    jobs = [(case, k) for case in CASES for k in SIZES]
    costs = []
    for repeat in (1, 2):
        for case, k in (jobs if repeat == 1 else list(reversed(jobs))):
            path = args.output.parent/f"cost-{case}-k{k}-pass{repeat}.json"
            subprocess.run([sys.executable, str(Path(__file__).resolve()), "--worker", case,
                "--models", str(k), "--repeat", str(repeat), "--source", str(args.source.resolve()),
                "--upstream", str(args.upstream.resolve()), "--output", str(path.resolve())], check=True)
            costs.append(json.loads(path.read_text()))
    consistency_ok = all(row["consistency"]["ml_classification_differences"] == 0
                         and row["consistency"]["hybrid_classification_differences"] == 0
                         and row["consistency"]["max_ml_score_difference"] < 1e-5
                         for cost in costs for row in cost["rows"])
    cpu = subprocess.check_output(["sysctl", "-n", "machdep.cpu.brand_string"], text=True).strip() if sys.platform == "darwin" else platform.processor()
    result = dict(task="fixed_prefix_ensemble_cost", implementation_status="local_extension",
        paper_reproduced=False, training_steps=0, rounds=4, accuracy=effects, costs=costs,
        source_run=str(args.source.relative_to(ROOT)) if args.source.is_relative_to(ROOT) else str(args.source),
        protocol_sha256=sha256(ROOT/"NEUTRAL_ATOM_DECODING_COST_PROTOCOL.md"),
        input_manifest_sha256=sha256(manifest_path), batch_prefix_consistency_passed=consistency_ok,
        device="cpu", cpu=cpu, platform=platform.platform(), torch_version=torch.__version__,
        numpy_version=np.__version__, torch_threads=4, matmul_precision="medium",
        benchmark="Timer.blocked_autorange(min_run_time=0.2); 2 separate passes, reversed order",
        mle_solver_measured=False, elapsed_seconds=time.perf_counter()-started)
    save(args.output, result)
    print("DONE "+json.dumps(dict(batch_prefix_consistency_passed=consistency_ok,
                                 elapsed_seconds=result["elapsed_seconds"])), flush=True)
    if not consistency_ok:
        raise SystemExit("Batch-prefix predictions changed; retained results require review")


if __name__ == "__main__":
    main()
