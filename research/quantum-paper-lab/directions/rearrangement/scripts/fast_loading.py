#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""arXiv:2604.08669 Fig. 3. Supply and local geometry for i.i.d. loading.

Supply counts all draws. Displacement bounds condition on adequate supply.
Only the local nearest-source distance is floored and capped. Its expected
value cannot be used as a simulation of either assignment algorithm.
"""

import argparse
import csv
from functools import lru_cache
import json
import math
from pathlib import Path

PAPER = "arXiv:2604.08669v1 Fig.3 (2026-04-09)"
INIT_SIDE = 127
TARGET_SIDE = 101
N_SITES = INIT_SIDE * INIT_SIDE  # 16129
N_TARGET = TARGET_SIDE * TARGET_SIDE  # 10201
N_INSTANCES = 1024
# 出自 FAST_ASSEMBLY_COMPARISON.md 对原文图 3 的记录（原文未公开逐点数据）。
OBS_AVG_HUNGARIAN = 0.5112
OBS_AVG_GNN = 0.5120
OBS_MAX_HUNGARIAN = 1.82
OBS_MAX_GNN = 1.93
BREAK_EVEN = N_TARGET / N_SITES  # 0.6324...
P0 = BREAK_EVEN
M_MAX = (INIT_SIDE - TARGET_SIDE) // 2


# ---------------------------------------------------------------- incomplete beta
def _betacf(a, b, x):
    """Numerical Recipes Lentz 续分式；返回 I_x(a,b) 的比值部分。"""
    MAXIT = 400
    EPS = 3.0e-14
    FPMIN = 1.0e-300
    qab = a + b
    qap = a + 1.0
    qam = a - 1.0
    c = 1.0
    d = 1.0 - qab * x / qap
    if abs(d) < FPMIN:
        d = FPMIN
    d = 1.0 / d
    h = d
    for m in range(1, MAXIT + 1):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        if abs(d) < FPMIN:
            d = FPMIN
        c = 1.0 + aa / c
        if abs(c) < FPMIN:
            c = FPMIN
        d = 1.0 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        if abs(d) < FPMIN:
            d = FPMIN
        c = 1.0 + aa / c
        if abs(c) < FPMIN:
            c = FPMIN
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < EPS:
            return h
    raise ArithmeticError("beta fraction did not converge")


def _betai_log(a, b, x):
    """I_x(a,b)。返回 (log 自然值, 双精度值)；极小时值可下溢为 0.0，log 仍准。"""
    if x <= 0.0:
        return -math.inf, 0.0
    if x >= 1.0:
        return 0.0, 1.0
    log_bt = (
        math.lgamma(a + b)
        - math.lgamma(a)
        - math.lgamma(b)
        + a * math.log(x)
        + b * math.log1p(-x)
    )
    if x < (a + 1.0) / (a + b + 2.0):
        cf = _betacf(a, b, x)
        log_v = log_bt + math.log(cf) - math.log(a)
        v = 0.0 if log_v < -745.0 else math.exp(log_v)
        return log_v, v
    cf = _betacf(b, a, 1.0 - x)
    log_small = log_bt + math.log(cf) - math.log(b)
    small = 0.0 if log_small < -745.0 else math.exp(log_small)
    v = 1.0 - small
    return math.log1p(-small), v


def binom_le(k, n, p):
    """P[Bin(n,p) <= k]。"""
    if k < 0:
        return 0.0
    if k >= n:
        return 1.0
    if p <= 0.0:
        return 1.0
    if p >= 1.0:
        return 0.0
    return _betai_log(n - k, k + 1, 1.0 - p)[1]


def binom_le_log10(k, n, p):
    """P[Bin(n,p) <= k]，返回 (log10, 值)。尾极小时值可下溢、log10 仍准。"""
    if k < 0:
        return -math.inf, 0.0
    if k >= n:
        return 0.0, 1.0
    if p <= 0.0:
        return 0.0, 1.0
    if p >= 1.0:
        return -math.inf, 0.0
    log_v, v = _betai_log(n - k, k + 1, 1.0 - p)
    return log_v / math.log(10.0), v


def binom_ge(k, n, p):
    """P[Bin(n,p) >= k]。"""
    if k <= 0:
        return 1.0
    if k > n:
        return 0.0
    if p <= 0.0:
        return 0.0
    if p >= 1.0:
        return 1.0
    return _betai_log(k, n - k + 1, p)[1]


def binom_ge_log10(k, n, p):
    """P[Bin(n,p) >= k]，返回 (log10, 值)。"""
    if k <= 0:
        return 0.0, 1.0
    if k > n:
        return -math.inf, 0.0
    if p <= 0.0:
        return -math.inf, 0.0
    if p >= 1.0:
        return 0.0, 1.0
    log_v, v = _betai_log(k, n - k + 1, p)
    return log_v / math.log(10.0), v


# ---------------------------------------------------------------- geometry
def circle_counts(r_max):
    """C_r = #格点 (dx,dy)，欧氏距离严格小于 r（r 为正整数阈值）。"""
    out = [0.0] * (r_max + 1)
    for r in range(1, r_max + 1):
        R2 = r * r
        cnt = 0
        for dx in range(-r + 1, r):
            for dy in range(-r + 1, r):
                if dx * dx + dy * dy < R2:
                    cnt += 1
        out[r] = cnt
    return out


def disjoint_subsets(r, target_side=TARGET_SIDE):
    """间距 2r 的互不相交目标子集大小（空球半径 <r 互不相交）。

    目标边长 target_side，取 0,2r,4r,... < target_side，两轴各
    floor((target_side-1)/(2r)) + 1 个位置；Chebyshev 间距 2r 保证欧氏
    距离 >=2r，开球（半径 <r）两两不相交，对应事件在独立装载下独立。
    """
    per = (target_side - 1) // (2 * r) + 1
    return per * per


def _ball_offset_list(m):
    """返回半径 < m 的格点偏移表 [(dx,dy), ...]。"""
    pts = []
    for dx in range(-m + 1, m):
        for dy in range(-m + 1, m):
            if dx * dx + dy * dy < m * m:
                pts.append((dx, dy))
    return pts


@lru_cache(None)
def second_moment_pmf(m):
    """m 的空球事件的 N_m 的二阶矩所需几何量。

    对偏移 δ=(i,j)，返回 overlap(δ)=|B∩(B+δ)| 的字典 {δ: overlap}；
    由三角形不等式，|δ|>=2m 时 overlap=0，不进表；这里枚举行 |i|,|j| < 2m。
    """
    pts = _ball_offset_list(m)
    table = {}
    for i in range(-2 * m + 1, 2 * m):
        for j in range(-2 * m + 1, 2 * m):
            if i * i + j * j >= 4 * m * m:
                continue
            other = set((x + i, y + j) for (x, y) in pts)
            table[(i, j)] = len(set(pts) & other)
    return table, len(pts)


def _site_pairs_offset_sum(target_side, i, j):
    """矩形 target_side×target_side 中偏移 (i,j) 的点对数（有序对）。"""
    return max(0, target_side - abs(i)) * max(0, target_side - abs(j))


# ---------------------------------------------------------------- supplies
def supply_prob(p):
    """q(p)=P[Bin(16129,p)<=10200]（即 <10201），附对数与生存尾。"""
    q_log10, q = binom_le_log10(N_TARGET - 1, N_SITES, p)
    surv_log10, surv_val = binom_ge_log10(N_TARGET, N_SITES, p)
    batch_log10 = N_INSTANCES * surv_log10
    batch = 10.0 ** batch_log10
    return dict(
        q=q,
        q_log10=q_log10,
        survival=surv_val,
        survival_log10=surv_log10,
        batch=batch,
        batch_log10=batch_log10,
    )


# ---------------------------------------------------------------- distance lower bounds
def avg_distance_lb(p, C):
    """不筛样时的局部统计，最近原子距离取整后截到 13。

    每个空目标格点 v 的指派原子至少位移 d_v（最近原子距），总位移 >=
    sum_v d_v；E[d_v] >= sum_{m>=1} P(B_m(v) 全空) = sum (1-p)^{C_m}。
    """
    return sum((1.0 - p) ** C[m] for m in range(1, M_MAX + 1))


def max_distance_lb_disjoint(p, C, K):
    """不筛样时，局部最近距离最大值的期望下界。

    M 为各目标到最近原子的最大距离，下取整后截到 13。
    P(M>=1)=1-p^10201（至少一个目标空位）；对 m>=2，互不相交子集上
    出现一个半径<m 空球（概率 (1-p)^{C_m}）则 P(M>=m) 至少为
    1-(1-(1-p)^{C_m})^{K_m}。累计求和得 E[floor(M)] 的下界。
    """
    value = 1.0 - p ** N_TARGET
    for m in range(2, M_MAX + 1):
        a = (1.0 - p) ** C[m]
        value += 1.0 - (1.0 - a) ** K[m]
    return value


def max_distance_lb_second_moment(p, C, m, target_side=TARGET_SIDE, n_target=N_TARGET, empty=None):
    """P(M>=m) 的二阶矩下界：P(N_m>=1) >= E[N_m]^2 / E[N_m^2]。

    其中 N_m 为目标内出现半径<m 空球的目标格点数。E[N_m^2] 用平移不变
    的重叠表精确计算（目标矩形距阵列边界足够远，空球不越界）。
    target_side/n_target 供测试传入小目标以独立核对。
    """
    table, size = second_moment_pmf(m)
    assert C[m] == size
    if empty is None:
        empty = lambda count: (1.0 - p) ** count
    en = n_target * empty(size)
    near = 0.0
    near_pairs = 0
    for (i, j), overlap in table.items():
        n_delta = _site_pairs_offset_sum(target_side, i, j)
        union = 2 * size - overlap
        near += n_delta * empty(union)
        near_pairs += n_delta
    far = (n_target * n_target - near_pairs) * empty(2 * size)
    en2 = near + far
    if en2 <= 0.0:
        return 0.0
    return min(1.0, en * en / en2)


def max_distance_lb_combined(p, C, K):
    """组合下界：m=1 用精确 P(M>=1)，m=2,3 用二阶矩，其余用互不相交子集。"""
    value = 1.0 - p ** N_TARGET
    for m in range(2, M_MAX + 1):
        bound_d = 1.0 - (1.0 - (1.0 - p) ** C[m]) ** K[m]
        if m in (2, 3):
            bound_d = max(bound_d, max_distance_lb_second_moment(p, C, m))
        value += bound_d
    return value


def max_distance_upper_tails(p, C):
    """最近原子距离最大值的联合界 P(M>=m) <= min(1, 10201 (1-p)^{C_m})。"""
    return [min(1.0, N_TARGET * (1.0 - p) ** C[m]) for m in range(1, M_MAX + 1)]


def conditional_empty(count, p, n=N_SITES, k=N_TARGET):
    """Probability a fixed set is empty given at least k atoms in n sites."""
    if n - count < k:
        return 0.0
    if p == 1:
        return float(count == 0)
    numerator, _ = binom_ge_log10(k, n - count, p)
    denominator, _ = binom_ge_log10(k, n, p)
    return 10.0 ** (count * math.log10(1 - p) + numerator - denominator)


def conditional_bounds(p, C):
    # For m=1 all targets must be occupied to avoid an empty ball.
    # For m=2,3 count pairs including overlaps. Conditioning couples even
    # disjoint balls, so compute the joint event using the union size.
    empty = lru_cache(None)(lambda count: conditional_empty(count, p))
    avg = sum(empty(size) for size in C[1:])
    first = 1 - 10.0 ** (N_TARGET * math.log10(p) - binom_ge_log10(N_TARGET, N_SITES, p)[0])
    maximum = first + sum(max_distance_lb_second_moment(p, C, m, empty=empty)
                          for m in (2, 3))
    return avg, maximum


def solve_bisect(f, target, lo, hi, iters=60):
    """二分求 f(p)=target 的根；f 单调不减，域 (lo, hi)。"""
    flo = f(lo) - target
    fhi = f(hi) - target
    if flo == 0.0:
        return lo
    if fhi == 0.0:
        return hi
    if flo * fhi > 0.0:
        raise ValueError("bisection bracket does not straddle target")
    for _ in range(iters):
        mid = 0.5 * (lo + hi)
        fm = f(mid) - target
        if fm == 0.0:
            return mid
        if (fm < 0.0) == (flo < 0.0):
            lo = mid
            flo = fm
        else:
            hi = mid
    return 0.5 * (lo + hi)


def thresholds():
    """反解装载率：整批可行概率到 0.5/0.9/0.99 及 q=1e-4 的 p。"""

    def batch(p):
        return supply_prob(p)["batch"]

    t = {}
    for r in (0.5, 0.9, 0.99):
        t["p_batch_%.2f" % r] = solve_bisect(batch, r, 0.60, 0.70)
    t["p_q_1e-4"] = solve_bisect(
        lambda p: supply_prob(p)["q"], 1e-4, 0.60, 0.70
    )
    return t


# ---------------------------------------------------------------- build
def coarse_loading_grid():
    """metrics.json 用的装载率表（覆盖论文 50-80% 范围并含 P0）。"""
    return sorted([0.50, 0.55, 0.60, 0.62, 0.64, 0.645, 0.65, 0.66, 0.68, 0.70, 0.75, 0.80, P0])


def fine_loading_grid():
    """comparison.csv 用的细装载率表（0.01 步长覆盖 50-80%，外加 P0）。"""
    return [(50 + i) / 100 for i in range(31)] + [P0]


def _supply_row(p):
    s = supply_prob(p)
    return dict(
        loading_fraction=p,
        expected_supply=N_SITES * p,
        expected_vacancies=N_TARGET * (1.0 - p),
        expected_surplus=N_SITES * p - N_TARGET,
        supply_insufficiency_rate=s["q"],
        supply_insuff_log10=s["q_log10"],
        whole_batch_feasible_probability=s["batch"],
        whole_batch_feasible_log10=s["batch_log10"],
    )


def _distance_row(p, C, K):
    avg, maximum = conditional_bounds(p, C)
    return dict(
        loading_fraction=p,
        avg_distance_lb=avg,
        max_dist_lb=maximum,
        avg_hungarian_minus_lb=OBS_AVG_HUNGARIAN - avg,
        avg_gnn_minus_lb=OBS_AVG_GNN - avg,
        max_hungarian_minus_lb=OBS_MAX_HUNGARIAN - maximum,
        max_gnn_minus_lb=OBS_MAX_GNN - maximum,
        unconditioned_local_mean=avg_distance_lb(p, C),
        unconditioned_local_max_lb_disjoint=max_distance_lb_disjoint(p, C, K),
        unconditioned_local_max_lb=max_distance_lb_combined(p, C, K),
    )


def _merged_row(p, C, K):
    r0 = _supply_row(p)
    r0.update(_distance_row(p, C, K))
    return r0


def build():
    C = circle_counts(M_MAX)
    K = {m: disjoint_subsets(m) for m in range(1, M_MAX + 1)}

    supply_rows = [_supply_row(p) for p in coarse_loading_grid()]
    dist_rows = [_distance_row(p, C, K) for p in coarse_loading_grid()]

    thresh = thresholds()
    batch_checks = {}
    for key, p in thresh.items():
        if key.startswith("p_batch"):
            r = float(key.split("_")[-1])
            batch_checks[key] = supply_prob(p)["batch"]
            batch_checks[key + "_target"] = r

    result = dict(
        paper=PAPER,
        paper_reproduced=False,
        primary_metric=(
            "independent necessary conditions for Fig.3 under i.i.d. Bernoulli(p) "
            "loading of the 127x127 array into a concentric 101x101 defect-free "
            "target: per-instance supply insufficiency q(p)=P[Bin(16129,p)<10201], "
            "whole-batch feasible probability (1-q)^1024 over 1024 unscreened "
            "instances, inverse loading thresholds, and rigorous lower bounds on "
            "the expected average / maximum displacement given sufficient supply"
        ),
        baseline=(
            "Fig.3 observed values recorded in FAST_ASSEMBLY_COMPARISON.md: "
            "average distance GNN 0.5120 / Hungarian 0.5112; max distance GNN 1.93 "
            "/ Hungarian 1.82; 1024 instances; 127^2 initial, 101^2 target"
        ),
        model=(
            "independent Bernoulli loading with unknown rate p; target is a "
            "concentric 101x101 subset on the same square lattice (lattice "
            "constant 1); no screening, all 1024 instances kept; displacement is "
            "Euclidean distance in lattice units; squared distances are the graph "
            "edge encoding, not the Fig.3 metric"
        ),
        assumptions=[
            "independent loading: each of the 16129 sites occupied independently with probability p",
            "same lattice: target sites are a concentric 101x101 subset of the same square lattice",
            "no screening: every sample used as drawn; supply below 10201 makes that instance infeasible",
            "exact loading rate p of Fig.3 is not published (50-80% range per FAST_ASSEMBLY_COMPARISON.md); p is kept as a free parameter here",
            "1024 instances treated as independent across instances",
        ],
        selection=(
            "no result selection; a grid of loading fractions in the stated 50-80% range "
            "(and the break-even point) are evaluated; GNN weights, auction rules "
            "and the original training budget are not implemented"
        ),
        budget="no training budget; Python 3 standard library only; deterministic analytic output",
        geometry=dict(
            initial_side=INIT_SIDE,
            target_side=TARGET_SIDE,
            n_sites=N_SITES,
            n_target=N_TARGET,
            n_instances=N_INSTANCES,
            ring_sites=N_SITES - N_TARGET,
            break_even_loading=P0,
        ),
        circle_counts={str(m): C[m] for m in range(1, M_MAX + 1)},
        disjoint_subset_sizes={str(m): K[m] for m in range(1, M_MAX + 1)},
        supply=dict(
            break_even_loading=P0,
            rows=supply_rows,
            note=(
                "supply_insufficiency_rate q = P[Bin(16129,p) <= 10200]; "
                "whole_batch_feasible_probability = survival^1024 computed via "
                "log10 survival to avoid catastrophic cancellation when q is near 1"
            ),
        ),
        thresholds=dict(
            break_even_loading=P0,
            **thresh,
            batch_checks=batch_checks,
            note=(
                "p_batch_r = smallest p with (1-q(p))^1024 >= r; "
                "p_q_1e-4 = smallest p with q(p) <= 1e-4"
            ),
        ),
        distance_lower_bounds=dict(
            rows=dist_rows,
            note=(
                "Given adequate supply, sum empty-ball probabilities at radii "
                "1..13 for mean distance and use the second moment at 2,3 "
                "plus the exact probability at 1 for maximum distance. "
                "Unconditioned columns are nearest-source diagnostics only."
            ),
        ),
        observed=dict(
            average_hungarian=OBS_AVG_HUNGARIAN,
            average_gnn=OBS_AVG_GNN,
            max_hungarian=OBS_MAX_HUNGARIAN,
            max_gnn=OBS_MAX_GNN,
        ),
        meta=dict(
            schema_version=1,
            language="zh",
            impl_note="no GNN, no auction, no resampling; analytic counts only",
        ),
    )
    return result


# ---------------------------------------------------------------- output
def _csv_rows():
    C = circle_counts(M_MAX)
    K = {m: disjoint_subsets(m) for m in range(1, M_MAX + 1)}
    return [_merged_row(p, C, K) for p in sorted(set(fine_loading_grid() + coarse_loading_grid()))]


def write_output(result, out):
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    csv_path = out.with_name("comparison.csv")
    with csv_path.open("w", encoding="utf-8", newline="") as f:
        rows = _csv_rows()
        w = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, help="metrics.json 输出路径")
    args = parser.parse_args(argv)
    result = build()
    write_output(result, args.output)
    return result


if __name__ == "__main__":
    main()
