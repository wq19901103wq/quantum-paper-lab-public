"""Run existing HiPARS planners on fixed occupancy inputs, without training or hardware access."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import sys
import time

import numpy as np
from hipars.Sorting import Sorting

ROOT = Path(__file__).resolve().parents[1]


def validate_case(case):
    """校验最多 4096 位点的二维二值占据及半开目标框，返回独立 C 连续布尔副本。"""
    raw = np.asarray(case["occupancy"])
    if raw.ndim != 2 or min(raw.shape) < 1 or raw.size > 4096:
        raise ValueError("occupancy must be a nonempty 2D array with at most 4096 sites")
    if not np.isin(raw, [0, 1]).all():
        raise ValueError("occupancy values must be 0 or 1")
    target = case["target"]
    if not isinstance(target, list) or len(target) != 4 or any(type(v) is not int for v in target):
        raise ValueError("target must contain four integers: [r0, r1, c0, c1]")
    r0, r1, c0, c1 = target
    if not (0 <= r0 < r1 <= raw.shape[0] and 0 <= c0 < c1 <= raw.shape[1]):
        raise ValueError("target is empty or outside the occupancy array; ends are exclusive")
    return np.array(raw, dtype=bool, order="C", copy=True), target


def run_case(case, method, sorter):
    """用既有 HiPARS 顺序/并行规划器运行一例，返回状态、耗时和搬运对象。

    原子不足或目标已满不调用 C++；保留异常与结束占据。这里只检查最终填满
    和守恒，顺序搬运数与并行批次数不能互换，也未核对真实器件时序。"""
    if method not in ("sequential", "parallel"):
        raise ValueError(f"Unknown method: {method}")
    state, (r0, r1, c0, c1) = validate_case(case)
    initial = state.copy()
    atom_count = int(state.sum())
    required = (r1 - r0) * (c1 - c0)
    result = {
        "case_id": case["id"], "method": method, "shape": list(state.shape),
        "target": [r0, r1, c0, c1], "initial_occupancy": initial.astype(int).tolist(),
        "initial_atoms": atom_count, "target_sites": required,
        "input_sha256": hashlib.sha256(json.dumps({"occupancy": case["occupancy"], "target": case["target"]},
                                                  sort_keys=True).encode()).hexdigest(),
    }
    if atom_count < required:
        result.update(status="insufficient_atoms", reason="初始原子数少于目标位置数，未调用规划器。",
                      planning_seconds=None, move_count=None, moves=None,
                      final_occupancy=initial.astype(int).tolist(), final_atoms=atom_count,
                      target_filled=False, atom_count_conserved=True, planner_called=False)
        return result
    if initial[r0:r1, c0:c1].all():
        result.update(status="already_filled", reason="目标原本已填满，无需调用规划器或搬运。",
                      planning_seconds=None, move_count=0, moves=[],
                      final_occupancy=initial.astype(int).tolist(), final_atoms=atom_count,
                      target_filled=True, atom_count_conserved=True, planner_called=False)
        return result
    start = time.perf_counter()
    function = sorter.sort_sequentially if method == "sequential" else sorter.sort_parallel
    error = None
    try:
        moves = function(state, (r0, r1), (c0, c1))
    except Exception as exc:
        # Retain a planner's Python exception alongside its possibly changed state.
        # Native crashes cannot be recovered here and must not be called successes.
        moves = None
        error = f"{type(exc).__name__}: {exc}"
    elapsed = time.perf_counter() - start
    filled = bool(state[r0:r1, c0:c1].all())
    conserved = int(state.sum()) == atom_count
    if not conserved or (moves is not None and not filled):
        status, reason = "invalid_result", "规划器输出未通过目标填满或原子总数检查。"
    elif moves is None:
        status, reason = "planner_failed", "HiPARS 未找到完整方案；保留该样本和结束状态。"
    else:
        status, reason = "success", "目标区域已填满，原子总数保持不变。"
    serial = None
    if moves is not None:
        if method == "sequential":
            serial = [{"sites": [list(p) for p in m.sites_list], "distance_grid_units": m.distance} for m in moves]
        else:
            serial = [{"steps": [{"row_tones": list(s.rowSelection), "col_tones": list(s.colSelection)}
                                  for s in m.steps]} for m in moves]
    result.update(status=status, reason=reason, planning_seconds=elapsed,
                  move_count=None if moves is None else len(moves), moves=serial,
                  final_occupancy=state.astype(int).tolist(), final_atoms=int(state.sum()),
                  target_filled=filled, atom_count_conserved=conserved, planner_called=True)
    if error is not None:
        result.update(error=error, reason="HiPARS 调用报错，保留异常内容和结束状态。")
    return result


def run_suite(suite_path, config_path, methods):
    """校验套件、配置、构建锁与二进制哈希，再运行全部 case×method 并汇总。"""
    suite = json.loads(suite_path.read_text())
    cases = suite["cases"]
    if not cases or len({case["id"] for case in cases}) != len(cases):
        raise ValueError("Case IDs must be unique and the suite must be nonempty")
    # Validate every input before entering the native code.
    for case in cases:
        validate_case(case)
    if not methods or len(set(methods)) != len(methods) or any(m not in ("sequential", "parallel") for m in methods):
        raise ValueError("Methods must be a nonempty, unique selection of sequential and parallel")
    manifest_path = ROOT / ".build/manifest.json"
    if not manifest_path.exists():
        raise RuntimeError("Build manifest missing. Build this pinned HiPARS integration first.")
    manifest = json.loads(manifest_path.read_text())
    import resorting_cpp
    actual = hashlib.sha256(Path(resorting_cpp.__file__).read_bytes()).hexdigest()
    if actual != manifest["extension_sha256"]:
        raise RuntimeError("Loaded HiPARS binary differs from this build's manifest")
    if manifest["upstream"] != json.loads((ROOT / "upstream.lock.json").read_text()):
        raise RuntimeError("Build manifest differs from the current upstream lock; rebuild first")
    sorter = Sorting()
    if not sorter.read_config_file(str(config_path.resolve())):
        raise RuntimeError("HiPARS could not load its configuration")
    results = [run_case(case, method, sorter) for case in cases for method in methods]
    counts = {status: sum(r["status"] == status for r in results)
              for status in ("success", "already_filled", "insufficient_atoms", "planner_failed", "invalid_result")}
    return {
        "schema_version": 1, "kind": "upstream_baseline_with_input_guards", "paper_reproduction": False,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "upstream": json.loads((ROOT / "upstream.lock.json").read_text()),
        "build": manifest, "runtime_python": sys.version, "runtime_platform": platform.platform(),
        "numpy": np.__version__, "suite": suite, "config": config_path.read_text(),
        "suite_sha256": hashlib.sha256(suite_path.read_bytes()).hexdigest(),
        "config_sha256": hashlib.sha256(config_path.read_bytes()).hexdigest(),
        "measurement": {
            "planning_seconds": "一次调用的墙钟时间，包括 Python/C++ 边界；没有统计置信区间，不用于论文速度结论。",
            "move_count": "上游返回的移动对象数；顺序移动与并行搬运批次含义不同，不与 PPO 相邻一步动作数直接比较。",
            "checks": "仅核对最终目标占据和原子总数；未独立验证轨迹碰撞、搬运损耗或真实器件时序。",
        },
        "summary": {"total": len(results), **counts}, "results": results,
    }


def main():
    """运行 HiPARS 套件并排他创建输出文件；规划失败或结果无效时返回非零状态。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--suite", type=Path, default=ROOT / "configs/smoke.json")
    parser.add_argument("--config", type=Path, default=ROOT / "configs/hipars.cfg")
    parser.add_argument("--method", choices=["both", "sequential", "parallel"], default="both")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise SystemExit("Output already exists; choose a new filename to preserve earlier results")
    methods = ["sequential", "parallel"] if args.method == "both" else [args.method]
    report = run_suite(args.suite, args.config, methods)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x") as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write("\n")
    print(json.dumps(report["summary"], ensure_ascii=False))
    if report["summary"]["planner_failed"] or report["summary"]["invalid_result"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
