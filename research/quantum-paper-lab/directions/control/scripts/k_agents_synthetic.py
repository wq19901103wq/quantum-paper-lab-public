#!/usr/bin/env python3
"""Capture the paper's synthetic inputs and original inspection request templates.

No model is called. Pending-response references are dependency markers, never
predictions. Run each task/label in a fresh process, as in the upstream CLI.
"""
import argparse
import base64
import copy
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
import time
import traceback

CONTROL = Path(__file__).resolve().parents[1]
THIRD_PARTY = CONTROL / "third_party"
TASKS = {
    "rabi": "run_single_benchmark_rabi",
    "resonator_spec": "run_benchmark_res_spec",
    "gmm": "run_single_benchmark_gmm",
    "drag": "run_single_benchmark_drag",
}
PENDING = "__PENDING_MODEL_RESPONSE__"


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n")


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--samples", type=int, default=100, help="Indices per task and label, starting at 0")
    parser.add_argument("--task", choices=TASKS)
    parser.add_argument("--label", choices=("success", "failure"))
    args = parser.parse_args()
    if not 1 <= args.samples <= 100 or bool(args.task) != bool(args.label):
        parser.error("Use 1–100 samples; --task and --label must be supplied together")
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    if args.task:
        return generate_group(output, args.task, args.label, args.samples)

    started = time.time()
    (output / "generator.py").write_bytes(Path(__file__).read_bytes())
    os.environ.setdefault("MPLCONFIGDIR", str(output / "matplotlib-cache"))
    run = {
        "experiment": "control-k-agents-synthetic", "status": "generating",
        "scope": "Author synthetic input generation and inspection request capture; no model evaluation",
        "command": sys.argv, "python": sys.version, "platform": platform.platform(),
        "started_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "samples_per_task_label": args.samples, "model": None,
        "model_calls": 0, "paper_reproduced": False,
        "seed_rule": "np.random.seed(i), i=0..samples-1; fresh process per task/label",
        "source_versions": {p.parent.name: json.loads(p.read_text())
                            for p in sorted(THIRD_PARTY.glob("*-patterns/UPSTREAM.json"))},
        "script_sha256": sha256(Path(__file__).read_bytes()),
        "packages": {d.metadata['Name']: d.version for d in importlib.metadata.distributions()},
        "adaptation": "Intercept Chat.complete into request templates; omit visual-result GUI display; preserve original extractor order; no actual LLM result or retry random draws",
    }
    write_json(output / "run.json", run)
    groups = []
    for task in TASKS:
        for label in ("success", "failure"):
            group = output / f"{task}-{label}"
            command = [sys.executable, str(Path(__file__).resolve()), "--output", str(group),
                       "--samples", str(args.samples), "--task", task, "--label", label]
            with (output / f"{task}-{label}.log").open("w") as log:
                proc = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT)
            summary_path = group / "generation.json"
            result = json.loads(summary_path.read_text()) if summary_path.exists() else {
                "task": task, "label": label, "generated": 0, "attempted": 0,
                "error": "Group failed before writing summary; read group log",
            }
            result["exit_code"] = proc.returncode
            groups.append(result)
            print(f"{task}/{label}: {result['generated']}/{args.samples} generated, exit={proc.returncode}", flush=True)
            write_json(output / "generation-progress.json", groups)
    generated = sum(g["generated"] for g in groups)
    expected = len(TASKS) * 2 * args.samples
    branches = sum(g.get("branches_generated", 0) for g in groups)
    complete = (generated == expected and branches == 2 * expected
                and all(g["exit_code"] == 0 for g in groups))
    run.update(status="evaluation_pending" if complete else "generation_incomplete",
               exit_code=0 if complete else 1,
               elapsed_seconds=time.time() - started)
    metrics = {
        "status": run["status"], "primary_metric": "success/failure classification accuracy",
        "accuracy": None, "evaluated_predictions": 0, "model_calls": 0,
        "expected_case_indices": expected, "generated_case_indices": generated,
        "expected_branches": 2 * expected,
        "generated_branches": branches,
        "groups": groups, "paper_reproduced": False,
        "note": "Generation counts are not classification results. Zero/few-shot branches are separately generated, not identical inputs.",
    }
    write_json(output / "metrics.json", metrics)
    write_json(output / "run.json", run)
    return run["exit_code"]


def generate_group(output, task, label, samples):
    os.environ["MPLBACKEND"] = "Agg"
    os.environ.setdefault("MPLCONFIGDIR", str(output / "matplotlib-cache"))
    os.environ["LAB_CHRONICLE_HANDLER"] = "memory"
    os.chdir(output)  # Keep relative upstream log paths inside this run.
    sys.path.insert(0, str(THIRD_PARTY / "LeeQ-patterns/benchmark/inspection"))
    import numpy as np
    import mllm
    from mllm.cache.cache_service import caching
    from mllm.config import default_options

    caching.set_root_path(str(output))
    write_json(output / "model-defaults.json", default_options.get_dict())

    def forbid_model(*_args, **_kwargs):
        raise RuntimeError("Model invocation forbidden in offline input generation")

    mllm.Chat.complete = forbid_model
    mllm.Chat._complete_chat_impl = forbid_model
    import benchmarks
    import experiments
    from k_agents.inspection.agents import VisualInspectionAgent
    from k_agents.inspection.vlms import matplotlib_plotly_to_pil, run_visual_inspection

    original_extract = experiments.extract_results_from_experiment
    original_partial = experiments.get_partial_ai_inspection_results
    context = {}
    (output / "images").mkdir()

    def capture_visual(agent, exp):
        # Same upstream plot conversion and prompt builder. Only omit the GUI
        # colour selection, which requires a real prediction's `success` key.
        image = matplotlib_plotly_to_pil(agent.plot_func(exp))
        return run_visual_inspection(image, agent.prompt, agent.calling_path)

    def capture_chat(chat, *positional, **options):
        if positional or not context.get("branch"):
            raise RuntimeError("Unexpected model call outside captured inspection")
        messages = copy.deepcopy(chat.get_messages_to_api())
        has_image = False
        for message in messages:
            if not isinstance(message["content"], list):
                continue
            for part in message["content"]:
                if part.get("type") != "image_url":
                    continue
                has_image = True
                url = part["image_url"]["url"]
                header, payload = url.split(",", 1)
                if not header.startswith("data:image/") or ";base64" not in header:
                    raise ValueError("Only captured inline images are supported")
                data = base64.b64decode(payload, validate=True)
                image_path = Path("images") / f"{sha256(data)}.{header.split('/')[1].split(';')[0]}"
                if not (output / image_path).exists():
                    (output / image_path).write_bytes(data)
                part["image_url"]["url"] = "artifact:" + image_path.as_posix()
        request = {"messages": messages, "options": options}
        request_id = sha256(json.dumps(request, sort_keys=True).encode())
        request.update(id=request_id, method=context["method"],
                       kind="visual" if has_image else "summary",
                       depends_on=sorted(set(re.findall(PENDING + r": ([0-9a-f]{64})", json.dumps(messages)))))
        context["requests"].append(request)
        # Deliberately contains no success/analysis prediction. Upstream summary
        # formatting incorporates this marker for a later real visual response.
        return {PENDING: request_id}

    def capture_partial(exp, inspection_method="full", ignore_cache=False):
        context["method"] = inspection_method
        return original_partial(exp, inspection_method, ignore_cache)

    def capture_experiment(exp):
        branch = "zero_shot" if context["branch_number"] == 0 else "few_shot"
        context.update(branch=branch, requests=[])
        branch_dir = context["case_dir"] / branch
        branch_dir.mkdir()
        arrays = {k: v for k, v in vars(exp).items()
                  if not k.startswith("_") and isinstance(v, np.ndarray) and v.dtype.kind != "O"}
        if not arrays:
            raise RuntimeError("No numeric sample arrays captured")
        np.savez_compressed(branch_dir / "sample.npz", **arrays)
        sample = {"experiment_class": type(exp).__name__,
                  "arrays": {k: {"shape": list(v.shape), "dtype": str(v.dtype),
                                 "sha256": sha256(v.tobytes())} for k, v in arrays.items()}}
        write_json(branch_dir / "sample.json", sample)
        try:
            results = original_extract(exp)
            plots = {}
            for name, img in exp._plot_function_images.items():
                filename = name.replace("/", "_") + ".png"
                img.save(branch_dir / filename)
                plots[name] = filename
            write_json(branch_dir / "plots.json", plots)
            write_json(branch_dir / "pending_results.json", results)
            context["branches_generated"] += 1
        finally:
            write_json(branch_dir / "request_templates.json", context["requests"])
            context["branch_number"] += 1
            context["branch"] = None
        return results

    mllm.Chat.complete = capture_chat
    VisualInspectionAgent.run = capture_visual
    experiments.get_partial_ai_inspection_results = capture_partial
    benchmarks.extract_results_from_experiment = capture_experiment
    func = getattr(benchmarks, TASKS[task])
    records = []
    started = time.time()
    for i in range(samples):
        case_dir = output / f"{i:03d}"
        case_dir.mkdir()
        context.update(case_dir=case_dir, branch_number=0, branch=None, branches_generated=0)
        np.random.seed(i)
        record = {"task": task, "label": label, "index": i, "seed": i}
        try:
            func(i, copy.deepcopy(benchmarks.EXPERIMENT_CONFIGS[func.__name__][label]), {})
            record["status"] = "generated"
        except Exception:
            record.update(status="generation_failed", error=traceback.format_exc())
        record["branches_generated"] = context["branches_generated"]
        records.append(record)
        write_json(case_dir / "generation.json", record)
        with (output / "manifest.jsonl").open("a") as file:
            file.write(json.dumps(record) + "\n")
        print(f"{task}/{label}/{i}: {record['status']}", flush=True)
    summary = {"task": task, "label": label, "attempted": len(records),
               "generated": sum(r["status"] == "generated" for r in records),
               "branches_generated": sum(r["branches_generated"] for r in records),
               "elapsed_seconds": time.time() - started}
    write_json(output / "generation.json", summary)
    return 0 if summary["generated"] == samples else 1


if __name__ == "__main__":
    raise SystemExit(main())
