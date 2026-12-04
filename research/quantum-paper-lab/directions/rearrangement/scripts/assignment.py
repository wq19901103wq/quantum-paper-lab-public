"""二维原子分配的共用输入、SciPy 求解和距离统计，不生成物理搬运轨迹。

MMH 来自 Yan et al., AAAI 2026, DOI:10.1609/aaai.v40i32.39967，
pp.27487–27488：先最小化最长欧氏距离，再最小化该约束下的距离平方和。
这里只组合 SciPy 的 Hopcroft–Karp 和 Jonker–Volgenant，不重写匹配器。
"""
import itertools
import time

import numpy as np
from scipy.optimize import linear_sum_assignment
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import maximum_bipartite_matching
from scipy.spatial.distance import cdist


def occupancy_points(case):
    """把二值 occupancy 和半开矩形 target 转为 (原子坐标, 目标坐标)。

    坐标为行、列，单位为格点；各行为一个点。沿用 HiPARS/smoke 的输入格式，
    不抽样、不移除目标内已有原子，也不丢掉原子不足的输入。
    """
    state = np.asarray(case['occupancy'])
    if state.ndim != 2 or not np.isin(state, [0, 1]).all():
        raise ValueError('occupancy must be a binary 2D array')
    r0, r1, c0, c1 = case['target']
    if not (0 <= r0 < r1 <= state.shape[0] and 0 <= c0 < c1 <= state.shape[1]):
        raise ValueError('target must be a nonempty rectangle within occupancy')
    targets = np.array(list(itertools.product(range(r0, r1), range(c0, c1))))
    return np.argwhere(state), targets


def minimax_assignment(squared_distances):
    """返回 (目标索引, 原子索引, 最优距离平方阈值)。

    输入为非空、有限的 (目标数, 原子数) 平方欧氏距离，原子数不少于目标数。
    在排序去重的距离平方上二分，与正文对距离阈值二分等价，避免容差停机。
    阈值图用布尔邻接矩阵，零距离同样是有效边；HK 覆盖每个目标即为可行。
    第二阶段只允许阈值以内的边，复用 SciPy 最小费用分配。
    原文定义等数量匹配；多余原子时覆盖全部目标的矩形形式是本地扩展。
    """
    thresholds = np.unique(squared_distances)
    lo, hi = 0, len(thresholds) - 1
    while lo < hi:
        mid = (lo + hi) // 2
        # SciPy 建议列多于行时转置；这里只判断可行性，不改变距离或匹配目标。
        # 原子置于行、目标置于列，perm_type='row' 为每个目标返回原子索引。
        graph = csr_matrix((squared_distances <= thresholds[mid]).T)
        matching = maximum_bipartite_matching(graph, perm_type='row')
        if np.all(matching >= 0):
            hi = mid
        else:
            lo = mid + 1
    threshold = float(thresholds[lo])
    costs = np.where(squared_distances <= threshold, squared_distances, np.inf)
    targets, atoms = linear_sum_assignment(costs)
    return targets, atoms, threshold


def solve_assignment(atoms, targets, method='sqeuclidean'):
    """分配所有二维目标，返回状态、逐对坐标、费用、几何距离和规划秒数。

    method 为 cityblock、euclidean、sqeuclidean 或 mmh。前三者最小化对应
    费用和；mmh 按 (最长距离, 距离平方和) 依次优化，其 objective 为第二级
    平方和，bottleneck_distance 为第一级最优值。距离沿用输入单位。
    计时包括距离矩阵与匹配，不含输入生成、逐对记录和文件写入。
    不足原子返回 insufficient_atoms；空目标返回零费用。这里没有碰撞规避、
    多余原子清除、运动学或损耗模型，assigned 只表示找到一一分配。
    """
    if method not in ('cityblock', 'euclidean', 'sqeuclidean', 'mmh'):
        raise ValueError(f'Unknown assignment method: {method}')
    atoms, targets = np.asarray(atoms), np.asarray(targets)
    for points in (atoms, targets):
        if points.ndim != 2 or points.shape[1] != 2 or not np.isfinite(points).all():
            raise ValueError('points must be finite arrays of shape (n, 2)')
    if len(atoms) < len(targets):
        return dict(status='insufficient_atoms', assignments=[])
    started = time.perf_counter()
    costs = cdist(targets, atoms, metric='sqeuclidean' if method == 'mmh' else method)
    threshold = 0.
    if method == 'mmh' and len(targets):
        target_indices, atom_indices, threshold = minimax_assignment(costs)
    else:
        target_indices, atom_indices = linear_sum_assignment(costs)
    elapsed = time.perf_counter() - started
    squared = np.sum((targets[target_indices] - atoms[atom_indices]) ** 2, axis=1)
    distances = np.sqrt(squared)
    result = dict(
        status='assigned', objective=float(costs[target_indices, atom_indices].sum()),
        assignment_seconds=elapsed, max_distance=float(distances.max(initial=0.)),
        sum_distance=float(distances.sum()), sum_squared_distance=float(squared.sum()),
        assignments=[dict(source=atoms[a].tolist(), target=targets[t].tolist(),
                          cost=float(costs[t, a])) for t, a in zip(target_indices, atom_indices)])
    if method == 'mmh':
        result['bottleneck_distance'] = float(np.sqrt(threshold))
    return result
