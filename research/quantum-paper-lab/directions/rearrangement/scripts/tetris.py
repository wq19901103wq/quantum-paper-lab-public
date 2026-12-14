"""调用 aod_vs_ripa 的 Tetris 核心，仅适配输入、选中原子回放和结果记录。

算法来自第三方 MIT 实现，并非论文作者工程；固定提交由总仓库运行入口检查。
上游只产生整数格点的行/列批次。未选原子不参与回放，不能据此推断完整阵列
无碰撞、原子已被清除或硬件组装成功。这里不重复实现 Tetris 的列优先分配。
"""
from dataclasses import asdict
import importlib.util
from pathlib import Path
import sys
import time


def load_core(checkout):
    """按文件加载上游纯 Python 核心，避免引入其完整调度器和硬件依赖。

    checkout 应为 experiments.json 固定版本的干净目录。预先注册模块是
    Python dataclass 解析类型注解所需；上游算法与数据类均原样使用。
    """
    path = Path(checkout) / 'src/scheduler/tetris/core.py'
    return load_core_file(path)


def load_core_file(path):
    spec = importlib.util.spec_from_file_location('_upstream_tetris_core', path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def replay_selected(plan):
    """同时应用每批次端点，检查选中原子的来源、守恒和最终目标集合。

    回放只包含 assigned_source_sites；一个批次先整体移除再整体放入，
    因此不会把同批次内的端点交接误判为冲突。不计算连续轨迹、碰撞半径、
    未选原子阻挡或移除成本。端点重合或原子丢失直接报错，不计作成功样本。
    """
    occupied = set(plan.assigned_source_sites)
    count = len(plan.target_sites)
    if len(occupied) != count or not occupied.issubset(plan.source_sites):
        raise ValueError('Selected sources must be distinct loaded atoms covering the targets')
    for move in plan.moves:
        sources, targets = set(move.source_sites), set(move.target_sites)
        if not sources.issubset(occupied) or len(sources) != len(targets):
            raise ValueError('Batch sources are absent or atom count changes')
        stationary = occupied - sources
        if stationary & targets:
            raise ValueError('Selected atoms overlap at a batch endpoint')
        occupied = stationary | targets
        if len(occupied) != count:
            raise ValueError('Selected atom count changes during replay')
    if occupied != set(plan.target_sites):
        raise ValueError('Selected-atom replay does not fill the target')
    return sorted(occupied)


def evaluate_tetris(core, sources, targets):
    """返回 (逐输入摘要, 可归档计划)，保留数量不足与分布不适合两类失败。

    输入为 (row, col) 格点。allow_extra_atoms 沿用上游约定：每行只取最左边
    的所需原子，达到目标数后忽略剩余原子。计时仅含规划调用；位移指标为
    每批最大单原子格点位移之和；实际移动批次数不包括零位移批次。
    """
    sources = [tuple(map(int, point)) for point in sources]
    targets = [tuple(map(int, point)) for point in targets]
    if len(sources) < len(targets):
        return dict(status='insufficient_atoms', reason='初态原子数少于目标数'), {}
    started = time.perf_counter()
    try:
        plan = core.plan_tetris(sources, targets, allow_extra_atoms=True, include_noop_moves=True)
    except core.TetrisPostselectionError as exc:
        return dict(status='postselection_failed', planning_seconds=time.perf_counter() - started,
                    reason='原子总数足够，但逐行分配后仍有目标空缺', upstream_reason=str(exc)), {}
    elapsed = time.perf_counter() - started
    final_sites = replay_selected(plan)
    unused = sorted(set(sources) - set(plan.assigned_source_sites))
    summary = dict(status='planned', planning_seconds=elapsed,
                   parallel_displacements=plan.parallel_displacements,
                   plan_batches=len(plan.moves),
                   moving_batches=sum(not move.is_noop for move in plan.moves),
                   row_batches=len(plan.row_moves), column_batches=len(plan.column_moves),
                   selected_atoms=len(plan.assigned_source_sites), ignored_atoms=len(unused),
                   selected_replay_filled=True)
    detail = dict(selected_source_sites=plan.assigned_source_sites, ignored_source_sites=unused,
                  moves=[asdict(move) for move in plan.moves], final_selected_sites=final_sites)
    return summary, detail
