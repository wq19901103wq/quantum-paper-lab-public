"""复用 Zenodo 15685795 作者模型，重算四轮存储的解码表格。

不训练、不改模型；MLE 从作者保存的预测读取。模型、预处理、混合权重、
阈值和统计均沿用 SurfaceCodeAnalysis.ipynb cells 13–21。
先按 NEUTRAL_ATOM_DECODING_PROTOCOL.md 准备官方归档，再运行本入口。
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time

import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[1]
METHODS = ("MLE", "ML", "Hybrid", "MLEbare", "MLbare", "Hybridbare")
# 作者 Notebook 已存表格；仅用于事后并列，不参与任何模型或样本选择。
ARCHIVE_TABLE = {
    "5": dict(zip(METHODS, (1.0790, .7041, .6228, 2.1042, 1.7074, 1.6147))),
    "3": dict(zip(METHODS, (1.8232, 1.3317, 1.3346, 2.6080, 2.5198, 2.4314))),
}


def sha256(path):
    """分块记录输入文件身份，避免把大权重同时放入内存。"""
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def lepr(p, se):
    """作者四轮奇偶翻转换算及一阶标准误传播；返回概率/轮。"""
    return .5 * (1 - (1 - 2*p)**.25), .25 * (1 - 2*p)**(-.75) * se


def aggregate(groups):
    """表格先等权平均错误概率；抑制比另按原 Notebook 先换算象限。"""
    table, ratios = {}, {}
    for d in (5, 3):
        selected = [g for g in groups if g["distance"] == d]
        if len(selected) != (2 if d == 5 else 8):
            continue
        table[str(d)] = {}
        for method in METHODS:
            p = np.mean([g["methods"][method]["error_probability"] for g in selected])
            se = np.sqrt(sum(g["methods"][method]["standard_error"]**2 for g in selected))/len(selected)
            eps, eps_se = lepr(p, se)
            target = ARCHIVE_TABLE[str(d)][method]
            table[str(d)][method] = dict(error_probability=float(p), lepr=float(eps),
                lepr_standard_error=float(eps_se), lepr_percent=float(100*eps),
                lepr_standard_error_percent=float(100*eps_se), archive_percent=target,
                matches_archive_4dp=bool(round(100*eps, 4) == target))
    if len(table) == 2:
        for method in METHODS:
            corners = []
            for quadrant in ("ll", "lr", "ul", "ur"):
                pair = [g["methods"][method] for g in groups
                        if g["distance"] == 3 and g["quadrant"] == quadrant]
                p = np.mean([x["error_probability"] for x in pair])
                se = np.sqrt(sum(x["standard_error"]**2 for x in pair))/2
                corners.append(lepr(p, se))
            numerator = np.mean([x[0] for x in corners])
            numerator_se = np.sqrt(sum(x[1]**2 for x in corners))/4
            denom = table["5"][method]
            ratio = numerator/denom["lepr"]
            se = ratio*np.sqrt((numerator_se/numerator)**2 +
                               (denom["lepr_standard_error"]/denom["lepr"])**2)
            ratios[method] = dict(value=float(ratio), standard_error=float(se),
                                  d3_mean_corner_lepr=float(numerator))
    return table, ratios


def main():
    """运行十配置全部十模型；保存逐 shot 概率、分组计数与原指标。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--upstream", type=Path,
        default=ROOT/".upstream/surface-code-15685795/Zenodo/SurfaceCodeData")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--only", choices=["d5-X"], help="完整 d5 X 试运行，不挑样本或模型")
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Output already exists; choose a new file")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    started = time.perf_counter()
    manifest = json.loads((ROOT/"references/zenodo-15685795-sha256.json").read_text())
    for relative, expected in manifest["files"].items():
        if sha256(args.upstream/relative) != expected:
            raise ValueError(f"Author archive file differs: {relative}")
    sys.path.insert(0, str(args.upstream/"ML_decoder"))
    from memory import MemorySimulator
    from noise_model import NoiseModel
    from data.memory_dataset import Preprocess
    from dense import DenseDecoder

    torch.set_num_threads(4)
    torch.set_float32_matmul_precision("medium")  # Notebook cell 2
    torch.manual_seed(0)
    np.random.seed(0)
    groups = []
    for distance in (5, 3):
        for basis in ("X", "Z"):
            for quadrant in ([""] if distance == 5 else ["ll", "lr", "ul", "ur"]):
                group_id = f"d{distance}-{basis}" + (f"-{quadrant}" if quadrant else "")
                if args.only and args.only != group_id:
                    continue
                tick = time.perf_counter()
                data_path = f"Data/Distance{distance}/d{distance}_{basis}_memory" + (f"_{quadrant}" if quadrant else "") + ".npz"
                with np.load(args.upstream/data_path, allow_pickle=False) as data:
                    values = {k: data[k] for k in data.files}
                meas = values["measurement_events"]
                n = len(meas)
                prep = Preprocess(basis=basis, d=distance)
                sim = MemorySimulator(basis=basis, d=distance, quadrant=quadrant,
                    noise_model=NoiseModel(NoiseModel.DEFAULT_NOISE_PARAMS))
                inputs = []
                for raw in (meas, np.where(meas == 2, 0, meas)):
                    detectors = sim.get_detectors(raw, randomise_loss=False, loss_state=0)
                    x, y = prep(raw, detectors, apply_flips=False, delete_loss=False)
                    assert not torch.any(y)  # 原 Notebook 的逻辑零目标，不另造标签。
                    inputs.append(x)
                predictions = np.zeros((2, 10, n), dtype=np.float64)
                equivalence = []
                print(f"START {group_id} shots={n} features={inputs[0].shape[1]}", flush=True)
                for i in range(10):
                    model_path = args.upstream/f"ML_decoder/models/distance_{distance}/mem-d{distance}-{basis}-{quadrant}-{i}.ckpt"
                    model = DenseDecoder.load_from_checkpoint(str(model_path), mode="finetune",
                        input_size=inputs[0].shape[1], delete_loss=False, map_location="cpu").eval().cpu()
                    for mode, x in enumerate(inputs):
                        with torch.inference_mode():
                            pred = model(x).numpy().flatten()
                        predictions[mode, i] = pred
                        # 整批前向不分批；只在首个模型比对关闭梯度是否影响原计算。
                        if group_id == "d5-X" and i == 0:
                            original = model(x).detach().numpy().flatten()
                            equivalence.append(dict(bare=bool(mode),
                                max_abs_difference=float(np.max(np.abs(original-pred))),
                                classification_differences=int(np.sum((original < .5) != (pred < .5)))))
                    print(f"  model {i+1}/10 elapsed={time.perf_counter()-tick:.1f}s", flush=True)
                    del model
                probabilities = {}
                # float32 模型输出写入 float64 数组后再取几何均值，和原代码相同。
                with np.errstate(divide="ignore"):
                    for mode, suffix in enumerate(("", "bare")):
                        ml = np.exp(np.mean(np.log(predictions[mode].T), axis=-1))
                        field = "_lossto0" if mode else ""
                        mle_predictions = 1-np.logical_xor(values["predictions"+field], values["observable_flips"+field])
                        mle = np.where(mle_predictions == 0, values["gaps"+field], 1-values["gaps"+field])
                        weights = np.tile([1, .4], (n, 1))
                        hybrid = np.exp(np.mean(weights*np.log(np.stack((ml, mle), axis=-1)), axis=-1)/np.mean(weights, axis=-1))
                        probabilities.update({"ML"+suffix: ml, "MLE"+suffix: mle, "Hybrid"+suffix: hybrid})
                methods = {}
                for method in METHODS:
                    prob = probabilities[method]
                    assert np.all(np.isfinite(prob)) and np.all((prob >= 0) & (prob <= 1))
                    correct = prob < .5  # tables 15/18; 0.5 算错，不沿用 helper 的打印条件。
                    methods[method] = dict(errors=int(np.sum(~correct)), shots=n,
                        error_probability=float(1-np.mean(correct)),
                        standard_error=float(np.std(correct)/np.sqrt(n)), ties_at_half=int(np.sum(prob == .5)))
                paired = {}
                for method in ("ML", "Hybrid"):
                    a, b = probabilities[method] < .5, probabilities["MLE"] < .5
                    paired[method+"_vs_MLE"] = dict(method_only_correct=int(np.sum(a & ~b)),
                        mle_only_correct=int(np.sum(~a & b)), both_wrong=int(np.sum(~a & ~b)))
                prediction_file = f"{group_id}-predictions.npz"
                np.savez_compressed(args.output.parent/prediction_file,
                    **probabilities, model_predictions=predictions, num_losses=np.sum(meas == 2, axis=1))
                group = dict(id=group_id, distance=distance, basis=basis, quadrant=quadrant,
                    shots=n, input_features=int(inputs[0].shape[1]), data_path=data_path,
                    prediction_file=prediction_file, methods=methods, paired_supplement=paired,
                    inference_mode_comparison=equivalence, elapsed_seconds=time.perf_counter()-tick)
                groups.append(group)
                # 中断时保留已完成分组；完整结果不覆盖旧运行目录。
                (args.output.parent/f"{group_id}.json").write_text(json.dumps(group, indent=2)+"\n")
                print("RESULT " + group_id + " " + " ".join(f"{m}={methods[m]['errors']}/{n}" for m in METHODS), flush=True)
    table, ratios = aggregate(groups)
    result = dict(task="author_archive_inference", paper_reproduced=False,
        archive_record="https://zenodo.org/records/15685795", archive_md5=manifest["archive_md5"],
        input_manifest_sha256=sha256(ROOT/"references/zenodo-15685795-sha256.json"),
        manifest_path="references/zenodo-15685795-sha256.json", rounds=4, models_per_config=10,
        device="cpu", torch_threads=4, model_forward="full_batch_inference_mode",
        mle_mode="cached_author_predictions", threshold="success iff probability < 0.5",
        training_steps=0, groups=groups, table=table, suppression_ratio=ratios,
        elapsed_seconds=time.perf_counter()-started)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2)+"\n")
    print(json.dumps({"table": table, "suppression_ratio": ratios}, indent=2), flush=True)


if __name__ == "__main__":
    main()
