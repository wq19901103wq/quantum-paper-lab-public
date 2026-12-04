"""公共同步直线几何，以及 AAAI 2026 p.27490 的原子损耗预测。

几何函数沿用输入的长度单位，支持同组原子或两组原子的连续同时刻间距；
Tetris 逐批调用几何部分，包含该批未移动的原子。损耗函数另要求微米，仍只
用于三种分配的已选原子；不把 MMH 损耗系数用于 Tetris。
Ptotal 按论文公式为各原子存活概率之和，即预计存活数，并非整阵列成功概率。
"""
import math

import numpy as np
from scipy.spatial.distance import cdist, pdist, squareform


def _closest_squared(source2, target2, velocity2):
    """由两端距离平方与相对速度平方求 tau∈[0,1] 内最近距离平方。

    输入可以是 pdist 的压缩数组或 cdist 的矩阵。所有几何入口共用此式，
    避免分批移动与整体移动使用不同的同时刻定义。
    """
    dot = (target2 - source2 - velocity2) / 2
    tau = np.clip(np.divide(-dot, velocity2, out=np.zeros_like(dot), where=velocity2 > 0), 0, 1)
    return np.maximum(source2 + 2 * tau * dot + tau ** 2 * velocity2, 0)


def minimum_cross_clearance_squared(sources, targets, other_sources, other_targets):
    """返回第一组各原子对第二组的连续最小间距平方，复杂度 O(MN)。

    两组不共享原子，坐标均为 (数量, 2)，每组首尾同序。第二组可保持静止，
    也可同步移动；空第二组返回 inf。Tetris 用此函数分别计算当前批次与
    其他选中原子、未选原子的间距，避免每一批都重算所有静止原子对。
    """
    sources, targets, other_sources, other_targets = (
        np.asarray(points, dtype=float).reshape(-1, 2)
        for points in (sources, targets, other_sources, other_targets))
    if not len(other_sources):
        return np.full(len(sources), np.inf)
    return _closest_squared(cdist(sources, other_sources, 'sqeuclidean'),
                            cdist(targets, other_targets, 'sqeuclidean'),
                            cdist(targets - sources, other_targets - other_sources,
                                  'sqeuclidean')).min(axis=1)


def minimum_clearance_squared(sources, targets):
    """返回每个原子对其他原子的最小同时刻间距平方，单位为输入长度的平方。

    sources/targets 是同序的 (N, 2) 坐标。归一化时间 tau∈[0,1]，相对位置
    u + tau*w 的最小值在 clip(-u·w / |w|², 0, 1)。用 SciPy pdist 复用
    两两距离计算；u·w=(目标距离²-源距离²-相对速度²)/2。相对静止时取
    tau=0。这不是两条线段在不同时刻的几何距离，也不是控制帧采样距离。
    无其他原子时返回 inf；空输入返回空数组。时间和内存复杂度均为 O(N²)。
    """
    sources, targets = np.asarray(sources, dtype=float), np.asarray(targets, dtype=float)
    if sources.shape != targets.shape or sources.ndim != 2 or sources.shape[1] != 2:
        raise ValueError('sources and targets must have identical (N, 2) shapes')
    if not np.isfinite(sources).all() or not np.isfinite(targets).all():
        raise ValueError('coordinates must be finite')
    if len(sources) < 2:
        return np.full(len(sources), np.inf)
    source2 = pdist(sources, metric='sqeuclidean')
    target2 = pdist(targets, metric='sqeuclidean')
    velocity2 = pdist(targets - sources, metric='sqeuclidean')
    # 浮点消去可能给出微小负数；公共公式把它截为零。
    closest2 = _closest_squared(source2, target2, velocity2)
    distances = squareform(closest2)
    np.fill_diagonal(distances, np.inf)
    return distances.min(axis=1)


def linear_transport_metrics(sources, targets, lattice_spacing_um=4., max_step_um=.5):
    """返回汇总 dict 与逐原子数组 dict；仅为论文公式在给定轨迹上的预测。

    a 为晶格间距（μm），T=ceil(dmax/max_step_um)，零位移 T=0。
    Pmoving=exp[-(0.0076/a²)*T*d²]，Pcross=1-exp[-(80/a²)*delta²]，
    Psingle=Pmoving*Pcross；Ptotal=sum(Psingle)。百分比以已选目标数为分母。
    各原子数组与输入行顺序一致，便于与原分配配对复查。少于两个原子时
    间距均值/最小值用 None 表示无定义；单原子 Pcross=1。
    """
    if not (math.isfinite(lattice_spacing_um) and lattice_spacing_um > 0
            and math.isfinite(max_step_um) and max_step_um > 0):
        raise ValueError('lattice spacing and per-step displacement must be positive and finite')
    clearance2 = minimum_clearance_squared(sources, targets)
    displacement = np.asarray(targets, dtype=float) - np.asarray(sources, dtype=float)
    distance2 = np.sum(displacement ** 2, axis=1)
    distance = np.sqrt(distance2)
    maximum = float(distance.max()) if len(distance) else 0.
    steps = math.ceil(maximum / max_step_um)
    moving = np.exp(-(.0076 / lattice_spacing_um ** 2) * steps * distance2)
    crossing = -np.expm1(-(80. / lattice_spacing_um ** 2) * clearance2)
    survival = moving * crossing
    clearance = np.sqrt(clearance2)
    metrics = dict(max_distance_um=maximum, geometric_steps=steps,
        mean_minimum_clearance_um=float(clearance.mean()) if len(clearance) > 1 else None,
        minimum_clearance_um=float(clearance.min()) if len(clearance) > 1 else None,
        zero_clearance_atoms=int(np.count_nonzero(clearance2 == 0)),
        expected_survivors=float(survival.sum()),
        predicted_survival_percent=float(100 * survival.mean()) if len(survival) else None)
    per_atom = dict(distance_um=distance, minimum_clearance_um=clearance,
                    moving_survival=moving, crossing_survival=crossing, predicted_survival=survival)
    return metrics, per_atom
