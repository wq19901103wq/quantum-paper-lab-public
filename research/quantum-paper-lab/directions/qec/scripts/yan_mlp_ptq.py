#!/usr/bin/env python3
"""Post-hoc W8/W4 weight PTQ and magnitude-pruning diagnostic for Yan MLP.

The script loads already-trained author MLP weights (``best.pt``), never trains,
and evaluates the saved ``final.npz`` test split on CPU with one thread.  It is
a post-processing diagnostic on locally trained FP32 weights, not the paper's
W4A4 QAT training and not a reproduction of paper compression tables.

All torch/numpy imports are lazy so pure helpers and unit tests run with only
the Python standard library in an offline Git snapshot.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.metadata
import importlib.util
import json
import math
import os
import platform
import statistics
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAPER_URL = (
    "https://raw.githubusercontent.com/mlresearch/v306/main/assets/yan26g/yan26g.pdf"
)
PAPER_SECTIONS = (
    "3.2 Model Compression Pipeline (Quantization scheme; Layer mapping)",
    "4.2 Model Compression and Optimization",
    "D.2 Quantization and Pruning (PTQ implementation; QAT implementation)",
)
DEFAULT_SEEDS = (17, 29, 43)
DEFAULT_PRUNE_RATIO = 0.80

CSV_FIELDS = [
    "distance",
    "seed",
    "condition",
    "bits",
    "prune_ratio",
    "shots",
    "errors",
    "ler",
    "ler_pct",
    "wilson95_low",
    "wilson95_high",
    "mwpm_errors",
    "mwpm_ler",
    "mwpm_ler_pct",
    "delta_vs_mwpm_pp",
    "paper_value_pct",
    "delta_vs_paper_pp",
    "status",
    "source",
]


def recorded_command(args):
    """Record numerical options and path placeholders, never the caller's raw argv."""
    command = [
        "python", "-B", "scripts/yan_mlp_ptq.py",
        "--source", "<source>", "--archive", "<archive>", "--output", "<output>",
        "--distance", str(args.distance), "--seeds", *map(str, args.seeds),
        "--prune-ratio", str(args.prune_ratio), "--threads", str(args.threads),
        "--ratio", str(args.ratio), "--eval-batch", str(args.eval_batch),
    ]
    if args.no_protect_last:
        command.append("--no-protect-last")
    if args.paper_reference_json:
        command.extend(["--paper-reference-json", "<paper-reference-json>"])
    return command


def save_json(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    temp.replace(path)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def wilson(errors: int, shots: int, z: float = 1.959963984540054):
    """Wilson score interval for a binomial proportion (same convention as archives)."""
    if shots <= 0 or errors < 0 or errors > shots:
        raise ValueError("invalid errors/shots")
    p = errors / shots
    denom = 1.0 + z * z / shots
    center = (p + z * z / (2.0 * shots)) / denom
    half = z * math.sqrt(p * (1.0 - p) / shots + z * z / (4.0 * shots * shots)) / denom
    return [max(0.0, center - half), min(1.0, center + half)]


def symmetric_quantize_rows(rows, bits: int):
    """Symmetric per-output-channel fake quant in pure Python.

    Each row is one output channel.  ``scale = max|row|/(2**(bits-1)-1)`` and
    values are rounded to nearest, clamped to ``[-qmax, qmax]``.  This mirrors
    the torch implementation used by the script.
    """
    if bits < 2:
        raise ValueError("bits must be >= 2")
    qmax = 2 ** (bits - 1) - 1
    result = []
    for row in rows:
        values = [float(v) for v in row]
        peak = max((abs(v) for v in values), default=0.0)
        scale = max(peak, 1e-12) / qmax
        quantized = []
        for value in values:
            code = round(value / scale)
            code = max(-qmax, min(qmax, code))
            quantized.append(code * scale)
        result.append(quantized)
    return result


def global_magnitude_prune_rows(rows, ratio: float, protect_last: bool = True):
    """Global unstructured magnitude pruning in pure Python.

    Rows (or the flattened weights of all rows) are pooled; the smallest
    ``round(total * ratio)`` absolute values are zeroed.  ``protect_last``
    leaves the final row (output layer) untouched.  Returns
    ``(pruned_rows, removed_count, pooled_count)``.
    """
    if not 0.0 <= float(ratio) < 1.0:
        raise ValueError("ratio must be in [0, 1)")
    copied = [[float(v) for v in row] for row in rows]
    pool_count = len(copied) - 1 if protect_last and copied else len(copied)
    candidates = []
    for row_index in range(pool_count):
        for column_index, value in enumerate(copied[row_index]):
            candidates.append((abs(value), row_index, column_index))
    total = len(candidates)
    removed_count = int(round(total * ratio)) if ratio > 0 else 0
    order = sorted(candidates, key=lambda item: (item[0], item[1], item[2]))
    removed = {(row_index, col_index) for _, row_index, col_index in order[:removed_count]}
    for row_index, column_index in removed:
        copied[row_index][column_index] = 0.0
    return copied, removed_count, total


def per_shot_bad(pred, labels):
    """Boolean array marking shots where any logical observable differs."""
    import numpy as np

    pred = np.asarray(pred)
    labels = np.asarray(labels)
    if pred.ndim == 1:
        pred = pred[:, None]
    if labels.ndim == 1:
        labels = labels[:, None]
    if pred.shape != labels.shape:
        raise ValueError(f"prediction/label shape mismatch: {pred.shape} vs {labels.shape}")
    return np.any(pred != labels, axis=1)


def make_csv_row(
    distance,
    seed,
    condition,
    *,
    bits=None,
    prune_ratio=None,
    shots=None,
    errors=None,
    mwpm_errors=None,
    paper_value_pct=None,
    status="passed",
    source="recomputed",
):
    row = {name: "" for name in CSV_FIELDS}
    row.update(
        distance=distance,
        seed=seed,
        condition=condition,
        bits="" if bits is None else int(bits),
        prune_ratio="" if prune_ratio in (None, 0, 0.0) else float(prune_ratio),
        shots="" if shots is None else int(shots),
        paper_value_pct="" if paper_value_pct is None else float(paper_value_pct),
        status=status,
        source=source,
    )
    if shots is not None and errors is not None:
        errors = int(errors)
        ler = errors / shots
        ler_pct = 100.0 * ler
        low, high = wilson(errors, shots)
        row.update(
            errors=errors,
            ler=ler,
            ler_pct=ler_pct,
            wilson95_low=low,
            wilson95_high=high,
        )
        if mwpm_errors is not None:
            mwpm_errors = int(mwpm_errors)
            mwpm_ler = mwpm_errors / shots
            row.update(
                mwpm_errors=mwpm_errors,
                mwpm_ler=mwpm_ler,
                mwpm_ler_pct=100.0 * mwpm_ler,
                delta_vs_mwpm_pp=ler_pct - 100.0 * mwpm_ler,
            )
        if paper_value_pct is not None:
            row["delta_vs_paper_pp"] = ler_pct - float(paper_value_pct)
    return row


def condition_specs(prune_ratio: float):
    tag = f"prune{int(round(prune_ratio * 100))}"
    return [
        ("fp32", {"bits": None, "prune_ratio": 0.0}),
        ("w8", {"bits": 8, "prune_ratio": 0.0}),
        ("w4", {"bits": 4, "prune_ratio": 0.0}),
        (tag, {"bits": None, "prune_ratio": float(prune_ratio)}),
        (tag + "_w8", {"bits": 8, "prune_ratio": float(prune_ratio)}),
        (tag + "_w4", {"bits": 4, "prune_ratio": float(prune_ratio)}),
    ]


def missing_inputs(args):
    """Report every expected input absent from the current snapshot."""
    missing = []
    source = args.source
    if not (source / "qec_decoder" / "__init__.py").exists():
        missing.append("<source>/qec_decoder/__init__.py")
    archive = args.archive
    for relative in ("run.json", "metrics.json", "final.npz", "model.dem"):
        path = archive / relative
        if not path.exists():
            missing.append(f"<archive>/{path.relative_to(archive).as_posix()}")
    for seed in args.seeds:
        job = archive / f"mlp-seed{seed}"
        for relative in ("best.pt", "final-predictions.npz"):
            path = job / relative
            if not path.exists():
                missing.append(f"<archive>/{path.relative_to(archive).as_posix()}")
    for module in ("torch", "numpy", "stim", "pymatching"):
        if importlib.util.find_spec(module) is None:
            missing.append(f"python module: {module}")
    return missing


def archived_rows_for_blocked(archive: Path, seeds):
    """Read archived FP32/MWPM final counts without pretending to re-evaluate."""
    metrics_path = archive / "metrics.json"
    if not metrics_path.exists():
        return {}
    data = json.loads(metrics_path.read_text(encoding="utf-8"))
    out = {}
    for record in data.get("records", []):
        if record.get("model") == "mlp" and record.get("seed") in seeds:
            final = record.get("sets", {}).get("final")
            if final:
                out[int(record["seed"])] = dict(
                    best_epoch=record.get("best_epoch"),
                    shots=final["shots"],
                    errors=final["errors"],
                    ler=final["ler"],
                    mwpm_errors=final["mwpm_errors"],
                    mwpm_ler=final["mwpm_ler"],
                )
    return out


def write_blocked_outputs(args, missing, started):
    """Write explicit blocked artifacts; never invent numerical PTQ results."""
    output = args.output
    output.mkdir(parents=True, exist_ok=True)
    archive_data = archived_rows_for_blocked(args.archive, set(args.seeds))
    rows = []
    for seed in args.seeds:
        archived = archive_data.get(seed)
        for name, spec in condition_specs(args.prune_ratio):
            if name == "fp32" and archived:
                rows.append(
                    make_csv_row(
                        args.distance,
                        seed,
                        name,
                        bits=spec["bits"],
                        prune_ratio=spec["prune_ratio"],
                        shots=archived["shots"],
                        errors=archived["errors"],
                        mwpm_errors=archived["mwpm_errors"],
                        status="blocked_missing_artifacts",
                        source="archived_metrics_not_reevaluated",
                    )
                )
                rows.append(
                    make_csv_row(
                        args.distance,
                        seed,
                        "mwpm",
                        shots=archived["shots"],
                        errors=archived["mwpm_errors"],
                        mwpm_errors=archived["mwpm_errors"],
                        status="blocked_missing_artifacts",
                        source="archived_metrics_not_reevaluated",
                    )
                )
            else:
                rows.append(
                    make_csv_row(
                        args.distance,
                        seed,
                        name,
                        bits=spec["bits"],
                        prune_ratio=spec["prune_ratio"],
                        status="blocked_missing_artifacts",
                        source="not_run",
                    )
                )
    with (output / "comparison.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=CSV_FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)

    fp32_lers = [100.0 * item["ler"] for item in archive_data.values()]
    mwpm_lers = [100.0 * item["mwpm_ler"] for item in archive_data.values()]
    archive_summary = None
    if fp32_lers:
        archive_summary = {
            "seeds": sorted(archive_data),
            "fp32_mean_ler_pct": statistics.mean(fp32_lers),
            "fp32_sample_sd_pp": statistics.stdev(fp32_lers) if len(fp32_lers) > 1 else None,
            "fp32_range_pct": [min(fp32_lers), max(fp32_lers)],
            "mwpm_ler_pct": statistics.mean(mwpm_lers),
            "mean_delta_vs_mwpm_pp": statistics.mean(
                a - b for a, b in zip(fp32_lers, mwpm_lers)
            ),
        }
    metrics = {
        "paper_reproduced": False,
        "status": "blocked_missing_artifacts",
        "primary_metric": "per-shot LER",
        "scope": (
            "Post-hoc weight-only W8/W4 PTQ plus global magnitude pruning on locally "
            "trained Yan d=3/100k MLP weights; not paper W4A4 QAT and not a paper-table reproduction."
        ),
        "paper_reference": {
            "url": PAPER_URL,
            "sections": list(PAPER_SECTIONS),
            "transcribed": False,
            "mlp_rows_found": None,
            "note": (
                "Published PDF could not be fetched in the offline snapshot; original table "
                "values, bit widths, calibration size, pruning ratio and model coverage are "
                "unverified and left blank rather than invented."
            ),
        },
        "method": {
            "weights": "author best.pt loaded without training",
            "quantization": "per-output-channel symmetric weight fake-quant; bias/BN FP32; activations FP32",
            "pruning": "global unstructured magnitude, output layer protected",
            "default_prune_ratio": args.prune_ratio,
            "threads": args.threads,
        },
        "blocked": {
            "reason": "Required ignored/untracked artifacts and Python dependencies are absent from the private Git snapshot; network is disabled.",
            "missing": missing,
            "python_without_deps": sys.version.split()[0],
        },
        "archived_fp32_summary": archive_summary,
        "records": [],
        "conditions": [name for name, _ in condition_specs(args.prune_ratio)],
        "selection_caveat": (
            "Archived final split only; no selection was used for post-processing; "
            "three seeds share the same 50,000-shot test split."
        ),
    }
    save_json(output / "metrics.json", metrics)
    run = {
        "status": "blocked_missing_artifacts",
        "paper_reproduced": False,
        "command": recorded_command(args),
        "started_utc": started,
        "finished_utc": datetime.now(timezone.utc).isoformat(),
        "exit_code": 2,
        "scope": metrics["scope"],
        "blocked": metrics["blocked"],
        "archive": "<archive>",
        "source": "<source>",
        "requested_output": "<output>",
        "expected_conditions": metrics["conditions"],
    }
    save_json(output / "run.json", run)
    print(json.dumps({"status": run["status"], "missing_count": len(missing)}))
    return 2


def verify_author_source(source: Path, archive: Path):
    run_path = archive / "run.json"
    try:
        archive_run = json.loads(run_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    expected = archive_run.get("signature", {}).get("source_hashes", {})
    for name, digest in expected.items():
        path = source / "qec_decoder" / name
        if not path.exists():
            raise FileNotFoundError(f"missing author source file: {path}")
        observed = sha256_file(path)
        if observed != digest:
            raise ValueError(f"author source hash mismatch: {name}")
    return archive_run



def import_runtime():
    try:
        import numpy as np
        import torch
        from torch import nn
        from torch.utils.data import DataLoader
    except ImportError as exc:  # pragma: no cover - environment dependent
        raise RuntimeError(
            "torch/numpy are required to evaluate weights; use the project .venv"
        ) from exc
    return np, torch, nn, DataLoader


def make_model_and_loader(args, q, torch, nn, DataLoader):
    circuit = q.make_surface_code_circuit(args.distance, args.distance, 0.005)
    template = q.MLPDecoder(circuit.num_detectors, ratio=args.ratio)
    dataset = q.QECDataset(str(args.final_npz))
    loader = DataLoader(
        dataset, batch_size=args.eval_batch, shuffle=False, num_workers=0
    )
    return circuit, template, dataset, loader


def iter_weight_modules(model, nn):
    kinds = (nn.Linear, nn.Conv1d, nn.Conv2d, nn.Conv3d)
    return [(name, module) for name, module in model.named_modules() if isinstance(module, kinds)]


def fake_quantize_weight_(weight, bits: int, torch):
    if bits < 2:
        raise ValueError("bits must be >= 2")
    qmax = 2 ** (bits - 1) - 1
    reduce_dims = tuple(range(1, weight.ndim))
    peak = (
        weight.detach().abs().amax(dim=reduce_dims, keepdim=True)
        if reduce_dims
        else weight.detach().abs()
    )
    scale = peak.clamp(min=1e-12) / qmax
    with torch.no_grad():
        quantized = torch.clamp((weight / scale).round(), -qmax, qmax) * scale
        weight.copy_(quantized)


def quantize_model_weights_(model, bits: int, torch, nn):
    names = []
    with torch.no_grad():
        for name, module in iter_weight_modules(model, nn):
            fake_quantize_weight_(module.weight, bits, torch)
            names.append(name)
    return names


def apply_global_magnitude_pruning_(model, ratio: float, protect_last: bool, torch, nn):
    modules = iter_weight_modules(model, nn)
    if protect_last and modules:
        modules = modules[:-1]
    if not modules:
        raise ValueError("no prunable weight modules")
    sizes = [module.weight.numel() for _, module in modules]
    total = sum(sizes)
    removed = int(round(total * ratio)) if ratio > 0 else 0
    if not 0.0 <= ratio < 1.0:
        raise ValueError("prune ratio must be in [0, 1)")
    flat_abs = torch.cat([module.weight.detach().abs().reshape(-1) for _, module in modules])
    keep = torch.ones(total, dtype=torch.bool, device=flat_abs.device)
    if removed:
        indices = torch.topk(flat_abs, removed, largest=False, sorted=False).indices
        keep[indices] = False
    offset = 0
    with torch.no_grad():
        for (_, module), size in zip(modules, sizes):
            mask = keep[offset : offset + size].reshape(module.weight.shape)
            module.weight.mul_(mask.to(module.weight.dtype))
            offset += size
    return {
        "protected_output": bool(protect_last),
        "modules": [name for name, _ in modules],
        "pooled_weights": total,
        "removed_weights": removed,
        "retained_weights": total - removed,
        "actual_removed_fraction": removed / total if total else 0.0,
    }


def predict_bad(model, loader, labels, np, torch):
    model.eval()
    predictions = []
    with torch.no_grad():
        for batch_x, _ in loader:
            logits = model(batch_x)
            if logits.ndim == 1:
                logits = logits[:, None]
            predictions.append((logits > 0).cpu().numpy().astype(np.uint8))
    pred = np.concatenate(predictions, axis=0)
    return per_shot_bad(pred, labels)


def load_archive_baseline(args, seed, circuit, dataset, np, pymatching=None):
    """Load same-batch archive predictions, or fall back to PyMatching."""
    job = args.archive / f"mlp-seed{seed}"
    pred_path = job / "final-predictions.npz"
    if pred_path.exists():
        with np.load(pred_path, allow_pickle=False) as data:
            neural = data["neural"]
            mwpm = data["mwpm"]
            archived_y = data["Y"]
        labels_match = bool(np.array_equal(archived_y, dataset.targets))
        return {
            "source": f"<archive>/{pred_path.relative_to(args.archive).as_posix()}",
            "neural": neural,
            "mwpm": mwpm,
            "labels_match": labels_match,
        }
    if pymatching is None:
        raise RuntimeError("final-predictions.npz missing and pymatching unavailable")
    with np.load(args.final_npz, allow_pickle=False) as raw:
        detectors = raw["X"]
    dem = circuit.detector_error_model(decompose_errors=True)
    matcher = pymatching.Matching.from_detector_error_model(dem)
    mwpm = matcher.decode_batch(detectors)
    return {"source": "recomputed_from_model.dem", "neural": None, "mwpm": mwpm, "labels_match": True}


def paired_stats(neural_bad, mwpm_bad):
    return {
        "neural_only_wrong": int((neural_bad & ~mwpm_bad).sum()),
        "mwpm_only_wrong": int((~neural_bad & mwpm_bad).sum()),
        "both_wrong": int((neural_bad & mwpm_bad).sum()),
    }


def evaluate_seed(args, seed, runtime, q, circuit, template, dataset, loader, state, baseline_bad, baseline_errors, archive_neural_bad):
    np, torch, nn, _ = runtime
    specs = condition_specs(args.prune_ratio)
    results = {}
    pruning_record = None
    for name, spec in specs:
        started = time.monotonic()
        template.load_state_dict(state)
        template.eval()
        quantized_modules = []
        if spec["prune_ratio"] > 0:
            pruning_record = apply_global_magnitude_pruning_(
                template, spec["prune_ratio"], args.protect_last, torch, nn
            )
        if spec["bits"] is not None:
            quantized_modules = quantize_model_weights_(template, spec["bits"], torch, nn)
        bad = predict_bad(template, loader, dataset.targets, np, torch)
        errors = int(bad.sum())
        shots = int(len(bad))
        entry = {
            "bits": spec["bits"],
            "prune_ratio": spec["prune_ratio"],
            "shots": shots,
            "errors": errors,
            "ler": errors / shots,
            "ler_pct": 100.0 * errors / shots,
            "wilson95": wilson(errors, shots),
            "paired_vs_mwpm": paired_stats(bad, baseline_bad),
            "delta_vs_mwpm_pp": 100.0 * (errors - baseline_errors) / shots,
            "seconds": time.monotonic() - started,
        }
        if quantized_modules:
            entry["quantized_modules"] = quantized_modules
        if name == "fp32" and archive_neural_bad is not None:
            entry["archive_fp32_match"] = bool(np.array_equal(bad, archive_neural_bad))
            entry["archive_fp32_errors"] = int(archive_neural_bad.sum())
        results[name] = entry
    results["mwpm"] = {
        "bits": None,
        "prune_ratio": 0.0,
        "shots": int(len(baseline_bad)),
        "errors": baseline_errors,
        "ler": baseline_errors / len(baseline_bad),
        "ler_pct": 100.0 * baseline_errors / len(baseline_bad),
        "wilson95": wilson(baseline_errors, len(baseline_bad)),
        "paired_vs_mwpm": {
            "neural_only_wrong": 0,
            "mwpm_only_wrong": 0,
            "both_wrong": baseline_errors,
        },
        "delta_vs_mwpm_pp": 0.0,
    }
    return results, pruning_record


def summarize(records, condition_names):
    summary = {}
    for name in condition_names:
        values = []
        deltas = []
        for record in records:
            condition = record["conditions"].get(name)
            if condition is None:
                continue
            values.append(condition["ler_pct"])
            fp32 = record["conditions"]["fp32"]["ler_pct"]
            deltas.append(condition["ler_pct"] - fp32)
        if not values:
            continue
        summary[name] = {
            "seeds": len(values),
            "mean_ler_pct": statistics.mean(values),
            "sample_sd_pp": statistics.stdev(values) if len(values) > 1 else None,
            "min_ler_pct": min(values),
            "max_ler_pct": max(values),
            "mean_delta_vs_fp32_pp": statistics.mean(deltas),
        }
    return summary


def load_paper_reference(path):
    if not path:
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("paper reference JSON must be an object")
    return data


def csv_rows(records, distance, paper_reference):
    rows = []
    paper_for_distance = paper_reference.get(str(distance), {})
    for record in records:
        for condition_name, condition in record["conditions"].items():
            paper_value = paper_for_distance.get(condition_name)
            row = make_csv_row(
                distance,
                record["seed"],
                condition_name,
                bits=condition.get("bits"),
                prune_ratio=condition.get("prune_ratio"),
                shots=condition.get("shots"),
                errors=condition.get("errors"),
                mwpm_errors=record["conditions"]["mwpm"]["errors"],
                paper_value_pct=paper_value,
                status="passed",
                source="recomputed",
            )
            rows.append(row)
    return rows


def write_outputs(args, result, rows):
    save_json(args.output / "metrics.json", result)
    with (args.output / "comparison.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=CSV_FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True, help="Author repository checkout")
    parser.add_argument(
        "--archive",
        type=Path,
        default=ROOT / "results/author-neural-d3-100k-20261102",
        help="Training archive containing final.npz and mlp-seed*/best.pt",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=ROOT / "results/yan-mlp-ptq-20261217",
    )
    parser.add_argument("--distance", type=int, default=3)
    parser.add_argument("--ratio", type=float, default=0.5, help="Model width ratio")
    parser.add_argument("--seeds", nargs="+", type=int, default=list(DEFAULT_SEEDS))
    parser.add_argument("--prune-ratio", type=float, default=DEFAULT_PRUNE_RATIO)
    parser.add_argument("--eval-batch", type=int, default=1024)
    parser.add_argument("--threads", type=int, default=1)
    parser.add_argument("--no-protect-last", action="store_true", help="Also prune output layer")
    parser.add_argument("--paper-reference-json", type=Path, default=None)
    args = parser.parse_args(argv)
    args.source = args.source.resolve()
    args.archive = args.archive.resolve()
    args.output = args.output.resolve()
    args.final_npz = args.archive / "final.npz"
    args.protect_last = not args.no_protect_last
    if args.threads != 1:
        parser.error("this protocol fixes one CPU thread; use --threads 1")
    if not 0.0 < args.prune_ratio < 1.0:
        parser.error("--prune-ratio must be in (0, 1)")
    started = datetime.now(timezone.utc).isoformat()

    missing = missing_inputs(args)
    if missing:
        return write_blocked_outputs(args, missing, started)

    os.environ["OMP_NUM_THREADS"] = "1"
    os.environ["MKL_NUM_THREADS"] = "1"
    np, torch, nn, DataLoader = import_runtime()
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    sys.path.insert(0, str(args.source))
    import qec_decoder as q

    if Path(q.__file__).resolve().parent != args.source / "qec_decoder":
        raise RuntimeError("imported author package does not match --source")
    archive_run = verify_author_source(args.source, args.archive)
    circuit, template, dataset, loader = make_model_and_loader(
        args, q, torch, nn, DataLoader
    )
    parameter_count = sum(p.numel() for p in template.parameters())
    paper_reference = load_paper_reference(args.paper_reference_json)
    try:
        import pymatching
    except ImportError:  # pragma: no cover - fallback only
        pymatching = None

    records = []
    started_eval = time.monotonic()
    for seed in args.seeds:
        job = args.archive / f"mlp-seed{seed}"
        checkpoint = job / "best.pt"
        state = torch.load(checkpoint, map_location="cpu", weights_only=True)
        if isinstance(state, dict) and "state_dict" in state:
            state = state["state_dict"]
        baseline = load_archive_baseline(args, seed, circuit, dataset, np, pymatching)
        baseline_bad = per_shot_bad(baseline["mwpm"], dataset.targets)
        baseline_errors = int(baseline_bad.sum())
        archive_neural_bad = None
        if baseline["neural"] is not None:
            archive_neural_bad = per_shot_bad(baseline["neural"], dataset.targets)
        conditions, pruning_record = evaluate_seed(
            args,
            seed,
            (np, torch, nn, DataLoader),
            q,
            circuit,
            template,
            dataset,
            loader,
            state,
            baseline_bad,
            baseline_errors,
            archive_neural_bad,
        )
        records.append(
            {
                "model": "mlp",
                "distance": args.distance,
                "seed": seed,
                "parameters": parameter_count,
                "checkpoint": f"<archive>/{checkpoint.relative_to(args.archive).as_posix()}",
                "checkpoint_sha256": sha256_file(checkpoint),
                "baseline_source": baseline["source"],
                "baseline_labels_match": baseline["labels_match"],
                "pruning": pruning_record,
                "conditions": conditions,
            }
        )
        print(
            json.dumps(
                {
                    "seed": seed,
                    "fp32_ler_pct": conditions["fp32"]["ler_pct"],
                    "w8_ler_pct": conditions["w8"]["ler_pct"],
                    "w4_ler_pct": conditions["w4"]["ler_pct"],
                    "mwpm_ler_pct": conditions["mwpm"]["ler_pct"],
                }
            ),
            flush=True,
        )

    condition_names = [name for name, _ in condition_specs(args.prune_ratio)]
    summary = summarize(records, condition_names + ["mwpm"])
    result = {
        "paper_reproduced": False,
        "status": "passed",
        "primary_metric": "per-shot LER",
        "scope": (
            "Post-hoc weight-only W8/W4 PTQ plus global magnitude pruning on locally "
            "trained Yan d=3/100k MLP weights; not paper W4A4 QAT and not a paper-table reproduction."
        ),
        "paper_reference": {
            "url": PAPER_URL,
            "sections": list(PAPER_SECTIONS),
            "supplied_json": "<paper-reference-json>" if args.paper_reference_json else None,
            "values_by_distance_and_condition": paper_reference,
            "note": (
                "Paper table transcription must be checked against the published PDF; "
                "this script only evaluates local post-processing."
            ),
        },
        "method": {
            "model": "author MLPDecoder, best.pt loaded without training",
            "quantization": (
                "per-output-channel symmetric weight fake-quant; "
                "bias and BatchNorm parameters remain FP32; activations remain FP32"
            ),
            "pruning": (
                "global unstructured magnitude pruning over hidden Conv/Linear weights; "
                "output layer protected"
            ),
            "prune_order": "prune first, then fake-quantize remaining weights",
            "prune_ratio": args.prune_ratio,
            "ratio": args.ratio,
            "distance": args.distance,
            "seeds": args.seeds,
            "eval_batch": args.eval_batch,
            "threads": args.threads,
        },
        "environment": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "versions": {
                name: importlib.metadata.version(name)
                for name in ("torch", "numpy", "scipy", "stim", "pymatching", "brevitas")
                if importlib.util.find_spec(name) is not None
            },
        },
        "source": {
            "path": "<source>",
            "commit": archive_run.get("signature", {}).get("source_commit"),
            "source_hashes": archive_run.get("signature", {}).get("source_hashes"),
        },
        "inputs": {
            "final_npz": "<archive>/final.npz",
            "final_npz_sha256": sha256_file(args.final_npz),
            "archive": "<archive>",
        },
        "records": records,
        "summary": summary,
        "selection_caveat": (
            "Final split only; no selection used for post-processing; "
            "three seeds share the same 50,000-shot final split and are not independent data replicates."
        ),
    }
    rows = csv_rows(records, args.distance, paper_reference)
    write_outputs(args, result, rows)
    run = {
        "status": "passed",
        "paper_reproduced": False,
        "command": recorded_command(args),
        "started_utc": started,
        "finished_utc": datetime.now(timezone.utc).isoformat(),
        "elapsed_seconds": round(time.monotonic() - started_eval, 3),
        "exit_code": 0,
        "scope": result["scope"],
        "method": result["method"],
        "source": result["source"],
        "environment": result["environment"],
        "inputs": result["inputs"],
    }
    save_json(args.output / "run.json", run)
    print(json.dumps({"status": "passed", "records": len(records)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
