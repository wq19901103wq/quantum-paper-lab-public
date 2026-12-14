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
    for run in runs:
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
                    if isinstance(data, dict):
                        metrics_passed = data.get('passed')
                else:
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
        # A future reproduction is allowed, but must document the actual comparison.
        if paper['paper_reproduced'] != (paper['implementation_status'] == 'reproduced'):
            raise ValueError(f"Inconsistent reproduction flag: {paper['id']}")
        if paper['paper_reproduced']:
            validation = paper.get('reproduction_validation', {})
            for field in ('paper_version', 'data_split', 'protocol', 'reported_metrics', 'observed_metrics', 'remaining_differences'):
                if field not in validation:
                    raise ValueError(f"Reproduction missing {field}: {paper['id']}")
    return papers, projects, runs

