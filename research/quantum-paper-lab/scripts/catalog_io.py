"""为文档与看板共用论文、源码和运行记录，只依赖 Python 标准库。

从原文档生成器迁移读取逻辑，保留原有引用和运行状态检查。
不会抓取、运行实验或更改文件。
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BIBLIOGRAPHY_TOPICS = ("ai-quantum-papers", "ai-quantum-context")
# 九条阅读脉络的锚点组：与书目共用同一 records 结构，但按线名而不是任务检索。
THREAD_TOPICS = ("reading-threads",)
NAMES = {
    "rearrangement": "原子重排",
    "imaging-readout": "成像、光镊生成与读出",
    "control": "实验控制与自动优化",
    "qec": "纠错与神经解码",
    "compilation": "编译与调度",
}
KINDS = {"author": "作者源码", "tool": "可借用工具", "independent_demo": "独立示例"}
STATUSES = {
    "baseline_run": "配套基线已运行",
    "author_partial": "作者工程部分已运行",
    "reference_run": "参考实现已运行",
    "blocked": "尚缺实现条件",
    "background": "背景与综述",
    "reproduced": "论文复现已核对",
}


STATUS_FIELDS = {"id", "paper_id", "status", "exit_code", "paper_reproduced",
                 "local_checks_passed", "passed", "note"}


def check_run_claim(run, metrics, record):
    """Execution success alone cannot override the archived comparison."""
    claim = run.get("paper_reproduced")
    if not isinstance(claim, bool):
        raise ValueError(f"Invalid reproduction flag: {run['id']}")
    for label, source in (("metrics", metrics), ("run", record)):
        if isinstance(source, dict) and "paper_reproduced" in source:
            if source["paper_reproduced"] is not claim:
                raise ValueError(f"Conflicting {label} reproduction flag: {run['id']}")
    if claim:
        if not isinstance(metrics, dict) or not metrics or metrics.get("passed") is False:
            raise ValueError(f"Missing or failed comparison: {run['id']}")
        if not metrics.keys() - STATUS_FIELDS:
            raise ValueError(f"No measured results: {run['id']}")
        # Some early archives only provide the measured arrays and no run record.
        if record is not None and not (metrics.get("paper_reproduced") is True
                                       or metrics.get("passed") is True
                                       or record.get("paper_reproduced") is True):
            raise ValueError(f"No positive comparison: {run['id']}")
        for source in (metrics, record or {}):
            pending = ("incomplete_main_targets", "incomplete_targets", "pending",
                       "unchecked", "unchecked_paper_targets")
            if (source.get("local_checks_passed") is False or any(source.get(k) for k in pending)
                    or source.get("status") in ("evaluation_pending", "outside_tolerance")):
                raise ValueError(f"Unresolved targets: {run['id']}")
            for key in ("checks", "local_checks", "coverage", "milestones"):
                checks = source.get(key)
                if isinstance(checks, dict) and any(v is False for v in checks.values()):
                    raise ValueError(f"Failed {key}: {run['id']}")


def check_paper_claim(paper, full_runs, measured_runs=None):
    """整篇可由核心结论对应的实算结果支持。保留原有的单次和组合登记。"""
    if not isinstance(paper["paper_reproduced"], bool) or (
            paper["paper_reproduced"] != (paper["implementation_status"] == "reproduced")):
        raise ValueError(f"Inconsistent reproduction flag: {paper['id']}")
    if not paper["paper_reproduced"]:
        return
    validation = paper.get("reproduction_validation", {})
    if not isinstance(validation, dict):
        raise ValueError(f"Invalid reproduction validation: {paper['id']}")
    for field in ("paper_version", "data_split", "protocol", "reported_metrics",
                  "observed_metrics", "remaining_differences"):
        value = validation.get(field)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"Reproduction missing {field}: {paper['id']}")
    # A paper-level review may keep a run's failed secondary comparisons intact.
    # Explicitly unresolved core claims take precedence over old completion flags.
    if "core_conclusions" in validation:
        claims = validation["core_conclusions"]
        if not isinstance(claims, list) or not claims:
            raise ValueError(f"Missing core conclusions: {paper['id']}")
        for item in claims:
            if not isinstance(item, dict) or item.get("consistent") is not True:
                raise ValueError(f"Unresolved core conclusion: {paper['id']}")
            claim, runs = item.get("claim"), item.get("runs")
            if (not isinstance(claim, str) or not claim.strip()
                    or not isinstance(runs, list) or not runs
                    or any(not isinstance(run, str) or run not in paper["experiments"]
                           or run not in (measured_runs if measured_runs is not None else full_runs)
                           for run in runs)):
                raise ValueError(f"Unsupported core conclusion: {paper['id']}")
        return
    if full_runs.intersection(paper["experiments"]):
        return
    scopes = validation.get("combined_runs", {})
    if not isinstance(scopes, dict) or len(scopes) < 2 or any(
            key not in paper["experiments"] or (measured_runs is not None and key not in measured_runs)
            or not isinstance(value, str) or not value.strip()
            for key, value in scopes.items()):
        raise ValueError(f"No supporting run or combined comparison: {paper['id']}")


def load_catalog():
    """返回 (papers, projects, runs) 并校验唯一 ID、关联、方向和结果路径。

    只接受仓库内部结果文件；统一运行器要求 passed、退出码 0 和匹配的 ID。
    standalone 的 passed 只确认脚本内部完成；evaluation_pending 还要求
    明确退出码 0，表示输入生成完成、模型评估尚未完成。
    outside_tolerance 表示完成对照后超差，指标文件也须明确记录 passed=false。
    论文复现必须提供版本、拆分、协议、报告值、观测值与剩余差异；
    本函数不会判断结论真伪。"""
    papers = json.loads((ROOT / "catalog/papers.json").read_text())["papers"]
    projects = json.loads((ROOT / "catalog/projects.json").read_text())["projects"]
    runs = json.loads((ROOT / "catalog/runs.json").read_text())["runs"]
    for label, items in (("papers", papers), ("projects", projects), ("runs", runs)):
        if len({p['id'] for p in items}) != len(items):
            raise ValueError(f"Duplicate {label} IDs")
    project_ids = {p['id'] for p in projects}
    run_ids = {r['id'] for r in runs}
    full_runs = set()
    measured_runs = set()
    for run in runs:
        metrics = record = None
        run_format = run.get('run_format', 'integration')
        if run_format not in ('integration', 'standalone'):
            raise ValueError(f"Unknown run format: {run['id']}")
        metrics_passed = None
        for key in ('metrics_path', 'run_path'):
            if run[key]:
                path = (ROOT / run[key]).resolve()
                if not path.is_relative_to(ROOT) or not path.is_file():
                    raise ValueError(f"Missing or invalid {key}: {run['id']}")
                data = json.loads(path.read_text())
                if key == 'metrics_path':
                    metrics = data
                    if isinstance(data, dict):
                        metrics_passed = data.get('passed')
                else:
                    record = data
                    if run_format == 'integration':
                        valid = (data.get('status') == 'passed' and data.get('exit_code') == 0
                                 and data.get('experiment', {}).get('id') == run['id'])
                    else:
                        finished = (data.get('status') == 'passed'
                                    and data.get('exit_code') in (None, 0))
                        pending = (data.get('status') == 'evaluation_pending'
                                   and data.get('exit_code') == 0)
                        outside = (data.get('status') == 'outside_tolerance'
                                   and data.get('exit_code') in (None, 1)
                                   and metrics_passed is False)
                        valid = ((finished or pending or outside) and data.get('command')
                                 and data.get('scope')
                                 and data.get('paper_reproduced') is False
                                 and run.get('paper_reproduced') is False)
                    if not valid:
                        raise ValueError(f"Invalid {run_format} run record: {run['id']}")
        check_run_claim(run, metrics, record)
        if (metrics and (not isinstance(metrics, dict) or metrics.keys() - STATUS_FIELDS)
                and (record or {}).get("status") != "evaluation_pending"):
            measured_runs.add(run["id"])
        if run['paper_reproduced']:
            full_runs.add(run['id'])
        if run['direction'] not in NAMES:
            raise ValueError(f"Unknown run direction: {run['id']}")
    for paper in papers:
        if paper['direction'] not in NAMES or not paper['sources'] or paper['implementation_status'] not in STATUSES:
            raise ValueError(f"Invalid paper: {paper['id']}")
        if any(c['project_id'] not in project_ids or c['relationship'] not in KINDS for c in paper['code']):
            raise ValueError(f"Unknown code association: {paper['id']}")
        if any(e not in run_ids for e in paper['experiments']):
            raise ValueError(f"Unknown experiment: {paper['id']}")
        if paper['implementation_status'] in ('baseline_run', 'author_partial', 'reference_run', 'reproduced') and not paper['experiments']:
            raise ValueError(f"Run status without a recorded run: {paper['id']}")
        check_paper_claim(paper, full_runs, measured_runs)
    supported = {key for paper in papers if paper["paper_reproduced"] for key in paper["experiments"]}
    if full_runs - supported:
        raise ValueError(f"Full runs without a reproduced paper: {sorted(full_runs - supported)}")
    return papers, projects, runs

