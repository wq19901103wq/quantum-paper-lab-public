"""PPM（position matching, path planning, move in parallel）参考实现。

按 Optics Express 33, 50034 (2025) §2 实现三个环节：

1. 位置匹配：reduced（α=目标区外已填原子 → β=目标区内未填位置）或 global
   （全部原子 → 全部目标），代价为 Manhattan 距离；对角匹配（行列都不同）
   加惩罚 L≥静态阵列最大边长，压制 AOD 无法并行的斜向移动；rect 模式改用
   0.01 系数偏爱同行匹配。用 SciPy linear_sum_assignment 求最小权和匹配。
2. 路径规划：同行/同列直达，否则单个转角（先竖后横或先横后竖），要求走廊
   在静态障碍（未激活的已填/多余原子）中无障碍；不允许更多转弯的绕行，
   受阻时交给环节 3 的轨迹修正逐轮打开。
3. 并行移动：按剩余 Manhattan 距离取最远的待定原子优先规划（障碍为其余
   原子的当前位置与未激活静态原子），路径先单转角、绕障用 BFS；其下
   一段与同线相容、目的地不在其剩余路径上的其他待定原子同批执行（同向
   保序、反向区间不相交、扫掠不得穿过静止或未被接受原子的位置）。暂时
   无路者跳过、板面变化后重试；全部待定都无路时判死锁。被静态封死的
   配对在规划期按轨迹修正级联激活最近的阻挡原子（Cases 1–6 未公开
   细节的本地实现）。

调度细则是论文未公开部分的本地明确约定；不模拟连续波形、损耗或清除。
坐标为 (row, col) 整数格点，每个格点至多一个原子。
"""
from bisect import bisect_left, bisect_right
import time

import numpy as np
from scipy.optimize import linear_sum_assignment


class InsufficientAtoms(ValueError):
    """可分配给目标的原子数量不足；与目标区内分布无关。"""


class UnreachableTarget(ValueError):
    """轨迹修正后仍找不到单转角无静态障碍路径；视为规划失败。"""


def build_cost(sources, targets, side, mode='penalty'):
    """返回 |α|×|β| 代价矩阵；mode='penalty' 加对角惩罚，'rect' 偏爱同行。

    penalty：C = |Δr| + |Δc|，Δr、Δc 均非零时再加 L（L=side，不小于静态
    阵列最大行列数，取源阵列边长）。rect：C = |Δr| + 0.01|Δc|，沿行方向
    （列差）代价极小化，优先同行匹配；这是 §3.3 矩形光镊阵列的公式，系数
    0.01 按论文原文。
    """
    sources = np.asarray(sources, dtype=float).reshape(-1, 2)
    targets = np.asarray(targets, dtype=float).reshape(-1, 2)
    delta = np.abs(sources[:, None, :] - targets[None, :, :])
    if mode == 'penalty':
        diagonal = (delta[..., 0] > 0) & (delta[..., 1] > 0)
        return delta.sum(axis=-1) + diagonal * side
    if mode == 'rect':
        return delta[..., 0] + 0.01 * delta[..., 1]
    raise ValueError(f'unknown cost mode: {mode}')


def match_positions(sources, targets, side, mode='penalty'):
    """返回 (源索引, 目标索引) 对列表；原子不足抛 InsufficientAtoms。

    sources 与 targets 数量可不同；源多于目标时每个目标分到不同源。
    """
    if not len(sources) or len(sources) < len(targets):
        raise InsufficientAtoms(f'{len(sources)} atoms for {len(targets)} targets')
    rows, cols = linear_sum_assignment(build_cost(sources, targets, side, mode))
    return list(zip(rows.tolist(), cols.tolist()))


def _corridor_free(start, waypoints, obstacles):
    """途经点各段走廊是否都不含 obstacles；起点本身除外。"""
    (r0, c0) = start
    for (r1, c1) in waypoints:
        if r0 == r1:
            lo, hi = sorted((c0, c1))
            if any((r0, c) in obstacles for c in range(lo, hi + 1)):
                return False
        else:
            lo, hi = sorted((r0, r1))
            if any((r, c0) in obstacles for r in range(lo, hi + 1)):
                return False
        (r0, c0) = (r1, c1)
    return True


def plan_path(start, target, obstacles):
    """返回途经点列表（不含起点、含终点）：直达或单转角，走廊无静态障碍。

    同行/同列直达；否则依次尝试先竖后横、先横后竖两个单转角路径，要求
    整条走廊避开 obstacles（未激活的已填/多余原子）。两个转角都受阻时
    返回 None，由轨迹修正（激活阻挡原子或交换目标）解决；不做多转弯
    绕行，因为竖直-水平两阶段调度只支持单转角路径。起点==终点返回 []。
    """
    start, target = tuple(start), tuple(target)
    if start == target:
        return []
    candidates = []
    if start[0] == target[0] or start[1] == target[1]:
        candidates.append([target])
    else:
        candidates.append([(target[0], start[1]), target])  # 先竖后横
        candidates.append([(start[0], target[1]), target])  # 先横后竖
    for waypoints in candidates:
        if _corridor_free(start, waypoints, obstacles):
            return waypoints
    return None


def _bfs_path(start, target, obstacles, shape):
    """绕障最短路（4 邻接 BFS，多转弯）；起点可通过、终点视为可达。

    只避开不会再动的原子（已完成/未激活静态）；等待中的原子可能移动，
    交给调度逐轮重试。找不到返回 None。多转弯路径由外层多轮相位循环
    逐段执行。
    """
    from collections import deque
    rows, cols = shape
    start, target = tuple(start), tuple(target)
    if not (0 <= target[0] < rows and 0 <= target[1] < cols):
        return None
    previous = {start: None}
    queue = deque([start])
    while queue:
        cell = queue.popleft()
        if cell == target:
            break
        for nxt in ((cell[0] - 1, cell[1]), (cell[0] + 1, cell[1]),
                    (cell[0], cell[1] - 1), (cell[0], cell[1] + 1)):
            if not (0 <= nxt[0] < rows and 0 <= nxt[1] < cols):
                continue
            if nxt in previous or nxt in obstacles:
                continue
            previous[nxt] = cell
            queue.append(nxt)
    if target not in previous:
        return None
    cells = []
    cell = target
    while cell != start:
        cells.append(cell)
        cell = previous[cell]
    cells.reverse()
    return cells


def _nearest_free(start, obstacles):
    """从 start 扩散找最近的不含障碍的格点（不含 start 自身）；O(格点数)。"""
    from collections import deque
    start = tuple(start)
    seen = {start}
    queue = deque([start])
    while queue:
        cell = queue.popleft()
        if cell != start and cell not in obstacles:
            return cell
        for nxt in ((cell[0] - 1, cell[1]), (cell[0] + 1, cell[1]),
                    (cell[0], cell[1] - 1), (cell[0], cell[1] + 1)):
            if nxt not in seen and nxt not in obstacles:
                seen.add(nxt)
                queue.append(nxt)
    return None


def _range_hits(sorted_cells, lo, hi):
    """sorted_cells 中落在闭区间 [lo, hi] 的元素是否存在；O(log n)。"""
    return bisect_left(sorted_cells, lo) < bisect_right(sorted_cells, hi)


def feasible_batch(movers, stationary):
    """从同线候选中选出可并行执行的子集；返回 [(atom, s, t), ...]。

    movers 为 (atom, s, t)，s/t 为沿该线的一维坐标；stationary 为该线上
    非本组原子坐标的有序列表。规则：闭区间不得含静止格点，也不得含本组
    未被接受成员的当前位置（它们本步不动）；同向对目的地严格保序；反向
    对闭区间不相交。按位移从大到小贪心接受。
    """
    chosen = []
    chosen_ids = set()
    for atom, s, t in sorted(movers, key=lambda move: -abs(move[2] - move[1])):
        lo, hi = (s, t) if s < t else (t, s)
        waiting = sorted([s2 for a2, s2, _ in movers
                          if a2 not in chosen_ids and a2 != atom])
        if _range_hits(sorted(stationary), lo, hi) or _range_hits(waiting, lo, hi):
            continue
        ok = True
        for _, s2, t2 in chosen:
            if (t - s) * (t2 - s2) > 0:  # 同向：出发与目的地顺序一致
                if (s - s2) * (t - t2) <= 0:
                    ok = False
                    break
            else:  # 反向：闭区间不相交
                lo2, hi2 = (s2, t2) if s2 < t2 else (t2, s2)
                if not (hi < lo2 or hi2 < lo):
                    ok = False
                    break
        if ok:
            chosen.append((atom, s, t))
            chosen_ids.add(atom)
    return chosen


def schedule_parallel(starts, targets, paths, occupied, shape):
    """按优先级串行规划、同线可并行的调度；返回 (状态, 步列表, 0)。

    每轮取剩余 Manhattan 距离最大的待定原子 a，按其当前位置重新算路
    （先单转角、后 BFS 绕障；障碍为所有其他原子的当前位置与永久静止格
    点），执行其下一段；同线且与其相容、目的地不在 a 剩余路径上的其他
    待定原子可加入同一批（feasible_batch 规则，全部其余原子视为静止）。
    由于任意时刻只有相容原子移动，碰撞不可能发生；目标被已完成原子
    动态封死时返回 'deadlock'（罕见，如实记录）。
    """
    pos = dict(starts)
    paths = {atom: list(waypoints) for atom, waypoints in paths.items()}
    pending = set(paths)
    steps = []
    blocked = set()
    since_clear = 0
    max_steps = 30 * max(1, len(paths)) + 100  # 防乒乓兜底；超限判死锁
    budget = max(0.5, min(8.0, 1200.0 / (len(paths) + 50)))  # 每例墙钟上限（秒）
    started_at = time.monotonic()
    while pending:
        pending = {a for a in pending if pos[a] != targets[a]}
        if not pending:
            return 'assembled', steps, 0
        if len(steps) > max_steps or time.monotonic() - started_at > budget:
            return 'deadlock', steps, 0
        if since_clear >= 8:  # 板面多次变化后才重试暂时无路的原子，限制 BFS 次数
            blocked = set()
            since_clear = 0
        candidates = [atom for atom in pending if atom not in blocked]
        atom = None
        for candidate in sorted(
                candidates,
                key=lambda a: -(abs(pos[a][0] - targets[a][0])
                                + abs(pos[a][1] - targets[a][1])))[:24]:
            obstacles = set(pos.values()) | occupied
            obstacles.discard(pos[candidate])
            waypoints = plan_path(pos[candidate], targets[candidate], obstacles)
            if waypoints is None:
                waypoints = _bfs_path(pos[candidate], targets[candidate],
                                      obstacles, shape)
            if waypoints:
                atom = candidate
                break
            blocked.add(candidate)
        if atom is None:
            # 末端拥堵：依次尝试把每个其他待定原子移到最近空格，能为最高
            # 优先级原子让出通路者先移（贪心一次一个，保证本步有进展）。
            atom = max(pending, key=lambda a: abs(pos[a][0] - targets[a][0])
                       + abs(pos[a][1] - targets[a][1]))
            resolved = False
            for occupant in sorted(pending - {atom},
                                   key=lambda b: abs(pos[b][0] - targets[atom][0])
                                   + abs(pos[b][1] - targets[atom][1]))[:10]:
                opened = set(pos.values()) | occupied
                opened.discard(pos[atom])
                opened.discard(pos[occupant])
                if _bfs_path(pos[atom], targets[atom], opened, shape) is None:
                    continue
                free_cell = _nearest_free(pos[occupant], opened)
                aside = _bfs_path(pos[occupant], free_cell, opened, shape) \
                    if free_cell is not None else None
                if aside is None:
                    continue
                for waypoint in aside:
                    kind = 'col' if pos[occupant][1] == waypoint[1] else 'row'
                    steps.append(dict(kind=kind, line=pos[occupant][1]
                                      if kind == 'col' else pos[occupant][0],
                                      moves=[dict(atom=occupant, start=list(pos[occupant]),
                                                  target=list(waypoint))],
                                      max_displacement=abs(pos[occupant][0] - waypoint[0])
                                      if kind == 'col' else abs(pos[occupant][1] - waypoint[1])))
                    pos[occupant] = waypoint
                paths[occupant] = [pos[occupant]]  # 重新入队，主循环会重算路径
                resolved = True
                break
            if not resolved:
                return 'deadlock', steps, 0
            blocked = set()
            since_clear = 0
            continue
        blocked = set()  # 板面已变，所有人重新获得机会
        paths[atom] = waypoints
        waypoint = waypoints[0]
        kind = 'col' if pos[atom][1] == waypoint[1] else 'row'
        line = pos[atom][1] if kind == 'col' else pos[atom][0]
        remaining = set(waypoints[1:]) - {pos[other] for other in pending}
        # 同线相容的同批候选：目的地不落在 a 的剩余路径上。
        movers = [(atom, pos[atom][0] if kind == 'col' else pos[atom][1],
                   waypoint[0] if kind == 'col' else waypoint[1])]
        for other in pending:
            if other == atom or pos[other] == targets[other] \
                    or not paths[other]:
                continue
            target_wp = paths[other][0]
            same_line = (target_wp[1] == pos[other][1] == line if kind == 'col'
                         else target_wp[0] == pos[other][0] == line)
            if same_line and target_wp not in remaining:
                movers.append((other, pos[other][0] if kind == 'col' else pos[other][1],
                               target_wp[0] if kind == 'col' else target_wp[1]))
        moving = {mover[0] for mover in movers}
        cells = []
        for mover, cell in pos.items():
            if mover in moving:
                continue
            if (cell[1] if kind == 'col' else cell[0]) == line:
                cells.append(cell[0] if kind == 'col' else cell[1])
        for cell in occupied - set(pos.values()):
            if (cell[1] if kind == 'col' else cell[0]) == line:
                cells.append(cell[0] if kind == 'col' else cell[1])
        batch = feasible_batch(movers, sorted(cells))
        if not batch:
            blocked.add(atom)  # 同批候选冲突导致无法移动，稍后重试
            continue
        step = dict(kind=kind, line=line, moves=[])
        for mover, s, t in batch:
            step['moves'].append(dict(atom=mover, start=list(pos[mover]),
                                      target=list(paths[mover][0])))
            pos[mover] = paths[mover].pop(0)
        step['max_displacement'] = max(
            abs(move['start'][0] - move['target'][0]) if kind == 'col'
            else abs(move['start'][1] - move['target'][1]) for move in step['moves'])
        steps.append(step)
        since_clear += 1
        pending = {mover for mover in pending if pos[mover] != targets[mover]}
    return 'assembled', steps, 0



def _activate_blocker(source, target, obstacles, target_set):
    """为路径被静态封死的对 (source, target) 找一个可激活的阻挡原子。

    在 obstacles（不再移动的原子）中按 Manhattan 距离从近到远尝试激活者
    c：c 改去 target 的单转角走廊在 obstacles−{c} 中无障碍即接受。返回
    (c, c_is_target_cell)；source 的去留在调用方处理（c 的原格是目标则
    source 改去该格，否则 source 原地转为静止）。级联打开的配对由外层
    迭代继续处理。这是论文 Cases 1–6 未公开细节的本地“轨迹修正”实现。
    """
    for blocker in sorted(obstacles, key=lambda cell: abs(cell[0] - target[0])
                          + abs(cell[1] - target[1])):
        if plan_path(blocker, target, obstacles - {blocker}) is not None:
            return blocker, blocker in target_set
    return None


def plan_ppm(source_sites, target_sites, side, matching='reduced', cost_mode='penalty'):
    """执行完整 PPM 流程；返回 (状态, 匹配对, 步列表, 交换次数, 统计)。

    reduced 匹配保持目标区内已填原子不动，只用区外原子填补未填目标；
    未匹配的区外原子（多余原子）保留原位。若某对被已填/多余原子封死
    （两个单转角走廊都有静态障碍），按轨迹修正激活最近的阻挡原子：它改
    去该目标，原配对原子改去它的原格；逐轮迭代直到全部有路或无可激活者
    （抛 UnreachableTarget）。side 为对角惩罚 L（不小于静态阵列最大行列
    数），方形阵列即边长。任何时刻每格点至多一个原子由 feasible_batch
    与守恒检查保证。
    """
    filled = set(map(tuple, source_sites))
    target_set = set(map(tuple, target_sites))
    if matching == 'reduced':
        alpha = [site for site in filled if site not in target_set]
        beta = [site for site in target_set if site not in filled]
    elif matching == 'global':
        alpha, beta = list(filled), list(target_set)
    else:
        raise ValueError(f'unknown matching: {matching}')
    if len(filled) < len(target_set):
        raise InsufficientAtoms(f'{len(filled)} atoms for {len(target_set)} targets')
    pairs = match_positions(alpha, beta, side, cost_mode) if beta else []
    site_pairs = [(alpha[s], beta[t]) for s, t in pairs]
    matched = {alpha[s] for s, _ in pairs}
    targets = {site: site for site in target_set & filled}  # 原地不动
    done = set(target_set & filled)
    surplus = filled - matched - done  # 未匹配的区外原子，全程静止
    shape = (side, side)
    starts, paths = {}, {}
    for source, target in site_pairs:
        starts[source] = source
        targets[source] = target
    static = (done | surplus) - matched  # 视为不再移动的原子（已匹配的除外，可激活）
    n_static_initial = len(static)
    for _ in range(max(16, side)):
        unreach = []
        for source, target in site_pairs:
            waypoints = plan_path(source, target, static)
            if waypoints is None:
                unreach.append((source, target))
            else:
                paths[source] = waypoints
        if not unreach:
            break
        opened_any = False
        for source, target in unreach:
            activated = _activate_blocker(source, target, static, target_set)
            if activated is None:
                continue
            blocker, blocker_had_target = activated
            static.discard(blocker)
            targets[blocker] = target
            starts[blocker] = blocker
            paths[blocker] = []  # 下一轮统一重算
            site_pairs = [(s, t) for s, t in site_pairs if s != source]
            site_pairs.append((blocker, target))
            if blocker_had_target:
                # blocker 原格是目标：source 改去该格，级联由下一轮处理。
                targets[source] = blocker
                site_pairs.append((source, blocker))
            else:
                # blocker 是多余原子：source 放弃该目标，原地转为静止。
                starts.pop(source, None)
                paths.pop(source, None)
                static.add(source)
            opened_any = True
        if not opened_any:
            raise UnreachableTarget(
                f'{len(unreach)} pairs unreachable after activation rounds')
    else:
        raise UnreachableTarget('activation rounds exhausted')
    status, steps, exchanges = schedule_parallel(starts, targets, paths, static, shape)
    traveled = {}
    for step in steps:
        for move in step['moves']:
            start, end = move['start'], move['target']
            traveled[move['atom']] = traveled.get(move['atom'], 0.) + float(
                abs(end[0] - start[0]) + abs(end[1] - start[1]))
    metrics = dict(
        steps=len(steps),
        total_displacement=sum(traveled.values()),
        parallel_displacement=sum(step['max_displacement'] for step in steps),
        longest_path=max(traveled.values()) if traveled else 0.,
        moved_atoms=len(traveled),
        target_exchanges=exchanges,
        blocker_activations=n_static_initial - len(static))
    return status, site_pairs, steps, exchanges, metrics
