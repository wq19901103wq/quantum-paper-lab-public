"""Tetris 与顺序搬运的时间对照模型；常数取自原文 §III 与 Table 1 文字。

只把已归档的计划和独立分配换算成时间，不重新规划。默认常数为论文公开
测量值：相邻格点 30 μs、单次转移 35 μs、相机起始延迟 835 μs、每像素行
传输 37.1 μs 且每行原子占 3 个像素行。这些默认值可用参数覆盖；本地
换算把各段简单相加，未复现 FPGA 流水线重叠，不代表硬件实测。
"""
import math

import numpy as np


def batch_travel_seconds(moves, site_time_us=30.):
    """返回 (运动段秒数, 实际移动批次数)：各批最大单原子位移之和 × 每格时间。

    moves 为已归档计划的批次列表，source_sites/target_sites 同序成对。零位移
    批次自然贡献 0，且不计入移动批次数；位移单位为相邻格点距离。
    """
    travel = 0.
    moving = 0
    for move in moves:
        sources = np.asarray(move['source_sites'], dtype=float).reshape(-1, 2)
        targets = np.asarray(move['target_sites'], dtype=float).reshape(-1, 2)
        displacement = float(np.linalg.norm(targets - sources, axis=1).max(initial=0.))
        travel += displacement * site_time_us
        moving += displacement > 0.
    return travel / 1e6, moving


def sequential_serial_seconds(assignments, site_time_us=30.):
    """返回 (串行运动段秒数, 实际移动对数)：各对分配代价之和 × 每格时间。

    assignments 为已归档的 SciPy 欧氏距离最小和分配（含 cost 字段）。一次只
    移动一个原子，没有并行；这是论文 Fig.3 顺序对照 Hungarian 口径的本地
    时间版，不是作者硬件计时。零代价对（原地不动）不计入移动数。
    """
    distance = sum(pair['cost'] for pair in assignments)
    moved = sum(pair['cost'] > 0. for pair in assignments)
    return distance * site_time_us / 1e6, int(moved)


def starting_overhead_seconds(n_atom_rows, cam_latency_us=835.,
                              pixel_row_transfer_us=37.1, pixel_rows_per_atom_row=3):
    """起始开销秒数：相机延迟 + 每个原子行的像素行传输等待之和。

    原文 §III 给出 tau_cam=835(5) μs、每像素行 37.1(1) μs、每原子占 3×3
    像素；FPGA 解码/算法/波形/延迟的重叠与小项未建模，属上限式近似。
    """
    if n_atom_rows < 0:
        raise ValueError('atom rows must be non-negative')
    return (cam_latency_us + n_atom_rows * pixel_rows_per_atom_row
            * pixel_row_transfer_us) / 1e6


def total_time_seconds(travel_s, moving_batches, overhead_s, transfer_us=35.):
    """总时间估计：运动段 + 每实际移动批次一次静态↔移动光镊转移 + 起始开销。

    35 μs 为原文 §III 的转移时间；按每移动批次计一次是本地单侧约定， ramps
    上下各一次还是合并计一次原文未明说。与运动段时间一样只是软件换算。
    """
    if moving_batches < 0:
        raise ValueError('moving batches must be non-negative')
    return travel_s + moving_batches * transfer_us / 1e6 + overhead_s


def case_timing(case, site_time_us=30., transfer_us=35., cam_latency_us=835.,
                pixel_row_transfer_us=37.1, pixel_rows_per_atom_row=3):
    """返回单个已规划归档输入的时间对照 dict；不改动输入。

    时间单位统一为秒，便于与寿命曲线比较；speedup 为顺序串行时间除以
    Tetris 对应口径时间，分母为 0（无移动）时记 None。
    """
    plan = case['tetris_plan']
    travel_s, moving = batch_travel_seconds(plan['moves'], site_time_us)
    sequential_s, sequential_moved = sequential_serial_seconds(
        case['sequential_assignments'], site_time_us)
    overhead_s = starting_overhead_seconds(case['reservoir_side'], cam_latency_us,
                                           pixel_row_transfer_us, pixel_rows_per_atom_row)
    total_s = total_time_seconds(travel_s, moving, overhead_s, transfer_us)
    # 顺序口径与 Tetris 同价：每实际移动对也付一次 35 μs 静态↔移动光镘转移。
    sequential_total_s = sequential_s + sequential_moved * transfer_us / 1e6 + overhead_s
    speed = lambda numerator, denominator: (numerator / denominator
                                            if denominator and math.isfinite(denominator) else None)
    return dict(target_atoms=len(case['target_sites']),
        reservoir_rows=case['reservoir_side'],
        moving_batches=moving, plan_batches=len(plan['moves']),
        sequential_moved_atoms=sequential_moved,
        tetris_travel_s=travel_s, tetris_total_est_s=total_s,
        sequential_serial_s=sequential_s, sequential_total_est_s=sequential_total_s,
        starting_overhead_s=overhead_s,
        speedup_travel=speed(sequential_s, travel_s),
        speedup_total=speed(sequential_total_s, total_s))
