"""Tetris 已存批次的连续路径分析；不重新规划，不推断硬件成功率。

每批原子同起止时刻沿直线移动，其他原子静止。比较多余原子保留在原位与
搬运前已清除两种条件；清除只是显式的软件状态转换，没有虚构移除路径或
耗时。若路径穿越，仍按原计划计算后续几何，不能把它当作真实碰撞后的演化。
"""
import numpy as np

from transport_metrics import minimum_clearance_squared, minimum_cross_clearance_squared


def distance_or_none(squared):
    """距离平方转为格点距离；没有比较对象时用 None，便于标准 JSON 归档。"""
    return float(np.sqrt(squared)) if np.isfinite(squared) else None


def analyze_transport(case, minimum_clearance=1., site_time_us=30.):
    """返回逐输入摘要和带原子身份的批次记录，只接受已规划的归档输入。

    原子 ID 为原 source_sites 的零起始索引，所有批次保持该身份。每批同时
    更新位置，避免端点接力被误判。几何复用公共解析公式，无需离散采样。
    minimum_clearance 是本地中心间距要求（格点），不是原子碰撞半径；默认
    1 格。30 μs/格来自论文 §III 的设置，仅用于运动段，不含转移/清除/读图。
    """
    plan = case['tetris_plan']
    source_ids = {tuple(site): i for i, site in enumerate(case['source_sites'])}
    selected_ids = [source_ids[tuple(site)] for site in plan['selected_source_sites']]
    surplus_ids = np.array([source_ids[tuple(site)] for site in plan['ignored_source_sites']], dtype=int)
    positions = np.array(plan['selected_source_sites'], dtype=float).reshape(-1, 2)
    surplus = np.array(plan['ignored_source_sites'], dtype=float).reshape(-1, 2)
    selected_min2 = float(minimum_clearance_squared(positions, positions).min(initial=np.inf))
    surplus_min2 = minimum_cross_clearance_squared(surplus, surplus, positions, positions)
    threshold2 = minimum_clearance ** 2
    tolerance = 1e-12  # 距离平方的浮点容差，远小于一个格点。
    elapsed_us, batches = 0., []
    for batch_index, move in enumerate(plan['moves']):
        by_site = {tuple(site): i for i, site in enumerate(positions)}
        indices = np.array([by_site[tuple(site)] for site in move['source_sites']], dtype=int)
        start = positions[indices].copy()
        end = np.array(move['target_sites'], dtype=float).reshape(-1, 2)
        stationary_mask = np.ones(len(positions), dtype=bool)
        stationary_mask[indices] = False
        stationary = positions[stationary_mask]
        within = minimum_clearance_squared(start, end).min(initial=np.inf)
        between = minimum_cross_clearance_squared(start, end, stationary, stationary).min(initial=np.inf)
        batch_selected2 = float(min(within, between))
        selected_min2 = min(selected_min2, batch_selected2)
        # 反向计算返回每个多余原子的最小间距，因而可定位阻挡者而不复制公式。
        extra2 = minimum_cross_clearance_squared(surplus, surplus, start, end)
        surplus_min2 = np.minimum(surplus_min2, extra2)
        displacement = float(np.linalg.norm(end - start, axis=1).max(initial=0.))
        duration_us = displacement * site_time_us
        batches.append(dict(batch_index=batch_index, kind=move['kind'],
            addressed_atom_ids=[selected_ids[i] for i in indices],
            start_travel_us=elapsed_us, end_travel_us=elapsed_us + duration_us,
            max_displacement_grid=displacement,
            selected_minimum_clearance_grid=distance_or_none(batch_selected2),
            surplus_minimum_clearance_grid=distance_or_none(extra2.min(initial=np.inf)),
            contact_surplus_atom_ids=surplus_ids[extra2 <= tolerance].tolist(),
            below_clearance_surplus_atom_ids=surplus_ids[extra2 < threshold2 - tolerance].tolist()))
        positions[indices] = end
        elapsed_us += duration_us
    surplus_minimum2 = float(surplus_min2.min(initial=np.inf))
    contact_ids = surplus_ids[surplus_min2 <= tolerance].tolist()
    blocking_ids = surplus_ids[surplus_min2 < threshold2 - tolerance].tolist()
    selected_ok = selected_min2 >= threshold2 - tolerance
    final_filled = set(map(tuple, positions)) == set(map(tuple, case['target_sites']))
    summary = dict(status='evaluated', selected_atoms=len(positions), surplus_atoms=len(surplus),
        selected_targets_filled=final_filled,
        selected_minimum_clearance_grid=distance_or_none(selected_min2),
        surplus_minimum_clearance_grid=distance_or_none(surplus_minimum2),
        selected_zero_clearance=bool(selected_min2 <= tolerance),
        retained_surplus_zero_clearance=bool(contact_ids),
        contact_surplus_atoms=len(contact_ids), below_clearance_surplus_atoms=len(blocking_ids),
        precleared_geometry_ok=bool(selected_ok and final_filled),
        retained_surplus_geometry_ok=bool(selected_ok and not blocking_ids and final_filled),
        travel_only_us=elapsed_us)
    detail = dict(selected_atom_ids=selected_ids,
        preclear_operation=dict(kind='assume_removed_before_transport', atom_ids=surplus_ids.tolist(),
            duration_us=None, physical_implementation=False),
        contact_surplus_atom_ids=contact_ids, below_clearance_surplus_atom_ids=blocking_ids,
        final_selected_sites=positions.astype(int).tolist(), batches=batches)
    return summary, detail
