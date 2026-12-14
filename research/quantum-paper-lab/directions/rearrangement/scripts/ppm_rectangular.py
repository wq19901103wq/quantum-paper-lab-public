#!/usr/bin/env python3
"""矩形源 PPM 高密度调度仿真（可回放、可复跑）。

按 Optics Express 33, 50034 (2025)（DOI 10.1364/OE.578094）Fig.5 矩形源条件
做一个**本地约定**的搬运仿真：

- 几何：L 行 × M=ceil(2.5L) 列；目标为居中 L×L 块（列 [c0, c0+L-1]）。
- 装载：50% 独立 Bernoulli；目标约占源格数的 40%。
- 位置匹配含义：还原到"同排优先"，代价形式取论文 §3.3 的
  C' = |Δr| + 0.01|Δc|；本实现用逐行保序压实 + 少量按列转运的自洽构造，
  不是论文未公开的全局匹配求解器，也不声称与作者调度一致。
- 调度阶段（本地扩展，未公开部分）：
  0. 走廊清空：把第 0 列（左走廊）沿途做清理，作为竖直转运通道；
  1. 行缺额重平衡：满行把*最左端*原子捐到缺额行（列 0 走廊竖直移动，
     缺额行左缘逐格停靠，列中其他原子保持次序联动）；
  2. 逐行保序压实：每一行一次批，把该行原子保序填进目标块，剩余留在外侧。
- 每批限一行或一列；行/列内保序、不穿透；同时执行性用回放逐批验证。

指标定义（口径与 PPM_COMPARISON.md 一致，不与"总路程"混淆）：
- steps            = 线移动批次数（每批限一行或一列）；
- parallel_displacement = 各批最大位移之和（并行口径）；
- total_displacement    = 各原子移动路程之和（格点）；
- longest_path          = 单原子最大总路程。

输出：--output 指定 metrics.json 路径，并在同目录生成 comparison.csv。
结果确定性可复跑，不含机器路径或时间戳。
"""
from __future__ import annotations

import argparse
import bisect
import csv
import gzip
import json
import math
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MASK64 = (1 << 64) - 1

PAPER_FITS = {
    'square_steps': dict(a=1.98, b=0.50, source='Fig.5(a) 步数'),
    'square_displacement': dict(a=0.59, b=0.99, source='Fig.5(b) 位移'),
    'rect_steps': dict(a=1.71, b=0.43, source='Fig.5(a) 矩形源步数'),
    'rect_displacement': dict(a=0.58, b=0.98, source='Fig.5(b) 矩形源位移'),
    'rect_steps_N1024': dict(value=35, source='正文 矩形源 N=1024'),
}


def mix64(x):
    x &= MASK64
    x ^= (x >> 30)
    x = (x * 0xBF58476D1CE4E5B9) & MASK64
    x ^= (x >> 27)
    x = (x * 0x94D049BB133111EB) & MASK64
    x ^= (x >> 31)
    return x & MASK64


def derive_seed(parts):
    """把 (数据集号, L, trial, ...) 稳定派生为一个 64 位整型种子（可复跑）。"""
    h = 0x243F6A8885A308D3
    for p in parts:
        h = (h + mix64(p + 0x9E3779B97F4A7C15)) & MASK64
        h = mix64(h)
    return h & MASK64


def source_shape(L):
    """矩形源：(行数=L, 列数=ceil(2.5L))，返回 (M, c0)。"""
    M = (5 * L + 1) // 2
    c0 = (M - L) // 2
    return M, c0


def target_block(L, M, c0):
    return {(r, c) for r in range(L) for c in range(c0, c0 + L)}


def make_board(L, seed):
    """50% 独立装载的矩形源；返回 (source_sites, target_sites)。"""
    M, c0 = source_shape(L)
    rng = random.Random(seed)
    sources = [[r, c] for r in range(L) for c in range(M) if rng.random() < 0.5]
    targets = [[r, c] for r in range(L) for c in range(c0, c0 + L)]
    return sources, targets


def budget_cases(n_seeds):
    """按论文预算 L=30、32 各 n_seeds 个独立种子（种子方案 [20261215,0,L,trial]）。"""
    cases = []
    for L in (30, 32):
        for trial in range(n_seeds):
            seed = derive_seed([20261215, 0, L, trial])
            sources, targets = make_board(L, seed)
            cases.append(dict(dataset='paper-rect-budget', L=L, trial=trial,
                              seed=seed, seed_scheme=[20261215, 0, L, trial],
                              source_sites=sources, target_sites=targets))
    return cases


def load_archived_cases(path):
    """读取 cases.jsonl.gz（run_ppm.py 格式），取 paper-rect 的初态/目标。"""
    cases = []
    with gzip.open(path, 'rt', encoding='utf-8') as lines:
        for line in lines:
            obj = json.loads(line)
            case = obj['case']
            if case.get('dataset') != 'paper-rect':
                continue
            cases.append(dict(dataset='paper-rect-archived', L=case['L'],
                              trial=case['trial'], seed=None,
                              seed_scheme=['archive:' + path.name],
                              source_sites=case['source_sites'],
                              target_sites=case['target_sites']))
    return cases


def check_archive(cases):
    expected = {(L, trial) for L in (4, 8, 16, 24, 32) for trial in range(100)}
    if len(cases) != len(expected) or {(x['L'], x['trial']) for x in cases} != expected:
        raise ValueError('归档应含 5 个尺寸，每个尺寸各 100 个不同的 trial')


class LocalInfeasible(Exception):
    """本地构造无法继续（守护性失败，正常样本不应触发）。"""


class RectScheduler:
    """矩形源搬运调度：Clear-corridor → transfer → row-compact。"""

    def __init__(self, L, source_sites, target_sites):
        self.L = L
        self.M, self.c0 = source_shape(L)
        self.target_set = set(map(tuple, target_sites))
        expected = target_block(L, self.M, self.c0)
        if self.target_set != expected:
            raise LocalInfeasible('目标区不是居中 L×L 块，超出本地构造范围')
        self.occ = {tuple(s): tuple(s) for s in source_sites}  # cell -> atom(=初始格)
        if len(self.occ) != len(source_sites) or any(
                not (0 <= r < L and 0 <= c < self.M) for r, c in self.occ):
            raise LocalInfeasible('重复或越界的输入位置')
        self.steps = []
        self.traveled = {}
        self.moved = set()

    # ---------- 小工具 ----------
    def _first_empty_ge(self, r, lo):
        for c in range(lo, self.M):
            if (r, c) not in self.occ:
                return c
        return None

    def _atom_disp(self, s, t):
        return abs(s[0] - t[0]) + abs(s[1] - t[1])

    # ---------- 批执行与逐批验证 ----------
    def verify_batch(self, kind, line, raw_moves):
        if not raw_moves:
            raise AssertionError('empty batch')
        movers = {a for a, _, _ in raw_moves}
        if kind not in ('row', 'col') or len(movers) != len(raw_moves):
            raise AssertionError('invalid batch or repeated atom')
        for a, s, t in raw_moves:
            if not (0 <= s[0] < self.L and 0 <= s[1] < self.M and
                    0 <= t[0] < self.L and 0 <= t[1] < self.M):
                raise AssertionError('move out of board')
            if self.occ.get(s) != a:
                raise AssertionError('start cell mismatch')
            if kind == 'row':
                if s[0] != line or t[0] != line:
                    raise AssertionError('not a row batch')
            else:
                if s[1] != line or t[1] != line:
                    raise AssertionError('not a col batch')
        ends = set()
        for a, s, t in raw_moves:
            if t in ends:
                raise AssertionError('duplicate destination')
            ends.add(t)
            occupant = self.occ.get(t)
            if occupant is not None and occupant not in movers:
                raise AssertionError('destination occupied by stationary atom')
        # 保序：按起点排序后终点必须严格递增（同向保序 / 反向不相交的统一条件）
        axis = 0 if kind == 'col' else 1
        order = sorted(range(len(raw_moves)), key=lambda i: raw_moves[i][1][axis])
        for k in range(len(order) - 1):
            i, j = order[k], order[k + 1]
            if raw_moves[i][2][axis] >= raw_moves[j][2][axis]:
                raise AssertionError('crossing/order violation')
        # 静止原子不得落在任一移动区间内部
        stationary = [cell[axis] for cell, a in self.occ.items()
                      if (cell[0] if kind == 'row' else cell[1]) == line
                      and a not in movers]
        for a, s, t in raw_moves:
            lo, hi = sorted((s[axis], t[axis]))
            for x in stationary:
                if lo < x < hi:
                    raise AssertionError('passes through stationary atom')
        # 离散时间回放（1 格/步，到达即停）
        D = max(abs(t[axis] - s[axis]) for _, s, t in raw_moves)
        stationary_cells = {(line, x) if kind == 'row' else (x, line)
                            for x in stationary}
        for tt in range(1, D + 1):
            cells = set(stationary_cells)
            for a, s, t in raw_moves:
                diff = t[axis] - s[axis]
                dist = abs(diff)
                if tt <= dist:
                    step = 1 if diff > 0 else -1
                    pos = ((s[0] + step * tt, line) if kind == 'col'
                           else (line, s[1] + step * tt))
                else:
                    pos = t
                if pos in cells:
                    raise AssertionError(f'collision at time {tt}')
                cells.add(pos)
        return D

    def run_batch(self, kind, line, raw_moves):
        D = self.verify_batch(kind, line, raw_moves)
        step = dict(kind=kind, line=line, moves=[], max_displacement=D)
        for a, s, t in raw_moves:
            step['moves'].append(dict(atom=f'{a[0]},{a[1]}', start=list(s),
                                      target=list(t)))
            self.traveled[a] = self.traveled.get(a, 0.0) + self._atom_disp(s, t)
        for a, s, t in raw_moves:
            del self.occ[s]
        for a, s, t in raw_moves:
            self.occ[t] = a
            self.moved.add(a)
        self.steps.append(step)
        return D

    # ---------- 走廊与转运 ----------
    def _clear_col0(self, r):
        """若 (r,0) 有原子，靠最左连续块右移一格把它清成空位。"""
        if (r, 0) not in self.occ:
            return
        e = self._first_empty_ge(r, 1)
        if e is None:
            raise LocalInfeasible('row full, cannot open corridor')
        moves = [(self.occ[(r, c)], (r, c), (r, c + 1))
                 for c in range(0, e) if (r, c) in self.occ]
        self.run_batch('row', r, moves)

    def transfer_left(self, s, d):
        """把满行 s 的最左端原子经第 0 列转运到缺额行 d 的左缘。"""
        lo, hi = (s, d) if s < d else (d, s)
        for r in range(lo, hi + 1):
            self._clear_col0(r)
        rowatoms = sorted((c, a) for (r, c), a in self.occ.items() if r == s)
        if not rowatoms:
            raise LocalInfeasible('donor row empty')
        c_left, atom = rowatoms[0]
        if c_left != 0:
            self.run_batch('row', s, [(atom, (s, c_left), (s, 0))])
        self.run_batch('col', 0, [(atom, (s, 0), (d, 0))])
        e = self._first_empty_ge(d, 1)
        if e is None:
            raise LocalInfeasible('deficit row full, cannot park')
        moves = [(self.occ[(d, c)], (d, c), (d, c + 1))
                 for c in range(0, e) if (d, c) in self.occ]
        self.run_batch('row', d, moves)

    def _nearest_supplier(self, d, supply):
        for rad in range(1, self.L):
            for s in (d - rad, d + rad):
                if 0 <= s < self.L and supply.get(s, 0) > 0:
                    return s
        return None

    # ---------- 逐行保序压实 ----------
    def compact_row(self, r):
        row = sorted((c, a) for (rr, c), a in self.occ.items() if rr == r)
        n = len(row)
        if n < self.L:
            raise LocalInfeasible('row deficit left after transfers')
        cols = [c for c, _ in row]
        atoms = [a for _, a in row]
        A = bisect.bisect_left(cols, self.c0)          # 目标块左侧原子数
        B = bisect.bisect_left(cols, self.c0 + self.L)  # 位于/自左侧于目标末端
        p_lo = max(0, B - self.L)
        p_hi = min(A, n - self.L)
        best = None
        for p in range(p_lo, p_hi + 1):
            maxd = 0
            distance_sum = 0
            for j in range(self.L):
                d = abs(cols[p + j] - (self.c0 + j))
                if d > maxd:
                    maxd = d
                distance_sum += d
            cand = (maxd, distance_sum)
            if best is None or cand < best[0]:
                best = (cand, p)
        _, p = best
        moves = []
        for j in range(self.L):
            s = (r, cols[p + j])
            t = (r, self.c0 + j)
            if s != t:
                moves.append((atoms[p + j], s, t))
        if moves:
            self.run_batch('row', r, moves)

    # ---------- 主流程 ----------
    def build(self):
        L = self.L
        n_init = len(self.occ)
        if n_init < L * L:
            return 'insufficient_atoms'
        nrows = [0] * L
        for (r, _c) in self.occ:
            nrows[r] += 1
        deficits = [max(0, L - n) for n in nrows]
        supplies = [max(0, n - L) for n in nrows]
        demand = list(deficits)
        supply = {s: v for s, v in enumerate(supplies) if v > 0}
        transfers = []
        for d in range(L):
            while demand[d] > 0:
                s = self._nearest_supplier(d, supply)
                if s is None:
                    return 'failed_local'
                supply[s] -= 1
                if supply[s] == 0:
                    del supply[s]
                demand[d] -= 1
                transfers.append((s, d))
        try:
            for s, d in transfers:
                self.transfer_left(s, d)
            for r in range(L):
                self.compact_row(r)
        except LocalInfeasible:
            return 'failed_local'
        if len(self.occ) != n_init:                 # 守恒
            return 'failed_local'
        if not self.target_set <= set(self.occ):    # 末态
            return 'failed_local'
        return 'assembled'

    def metrics(self):
        longest = max(self.traveled.values()) if self.traveled else 0.0
        surplus = len([c for c in self.occ if c not in self.target_set])
        cost = 0.0
        for cell, atom in self.occ.items():
            if cell in self.target_set:
                cost += abs(atom[0] - cell[0]) + 0.01 * abs(atom[1] - cell[1])
        return dict(
            steps=len(self.steps),
            parallel_displacement=sum(s['max_displacement'] for s in self.steps),
            total_displacement=sum(self.traveled.values()),
            longest_path=longest,
            moved_atoms=len(self.moved),
            surplus_outside=surplus,
            rect_matching_cost=round(cost, 4),
        )


def evaluate_case(case):
    rec = dict(dataset=case['dataset'], L=case['L'], trial=case['trial'],
               source_atoms=len(case['source_sites']),
               target_atoms=len(case['target_sites']))
    try:
        sched = RectScheduler(case['L'], case['source_sites'], case['target_sites'])
    except LocalInfeasible as exc:
        rec.update(status='failed_local', reason=str(exc))
        return rec
    if len(case['source_sites']) < len(case['target_sites']):
        rec.update(status='insufficient_atoms',
                   reason='available atoms < target cells')
        return rec
    try:
        status = sched.build()
    except AssertionError as exc:      # 逐批验证未通过：守护性失败，不含在 assembled 中
        status = 'internal_error'
        rec['reason'] = str(exc)
    rec['status'] = status
    if status == 'assembled':
        rec.update(sched.metrics())
    return rec


# ---------------- 统计与拟合 ----------------
def mean_std(values):
    if not values:
        return None, None
    m = sum(values) / len(values)
    v = sum((x - m) ** 2 for x in values) / len(values)
    return m, v ** 0.5


def summarize(records):
    rows = []
    keys = sorted({(r['dataset'], r['L']) for r in records})
    for dataset, L in keys:
        group = [r for r in records if (r['dataset'], r['L']) == (dataset, L)]
        done = [r for r in group if r['status'] == 'assembled']
        counts = {}
        for r in group:
            counts[r['status']] = counts.get(r['status'], 0) + 1
        row = dict(dataset=dataset, L=L, inputs=len(group), assembled=len(done),
                   status_counts=counts)
        for field in ('steps', 'parallel_displacement', 'total_displacement',
                      'longest_path', 'rect_matching_cost'):
            m, sd = mean_std([r.get(field) for r in done if r.get(field) is not None])
            row[field + '_mean'] = None if m is None else round(m, 4)
            row[field + '_sd'] = None if sd is None else round(sd, 4)
        rows.append(row)
    return rows


def fit_scaling(records, dataset, field):
    rows = {}
    for r in records:
        if r['dataset'] == dataset and r['status'] == 'assembled':
            rows.setdefault(r['L'], []).append(r.get(field))
    points = [(L * L, sum(v) / len(v)) for L, v in sorted(rows.items())
              if v and all(x is not None for x in v)]
    points = [(n, m) for n, m in points if m > 0]
    if len(points) < 2:
        return None
    lnx = [math.log(n) for n, _ in points]
    lny = [math.log(m) for _, m in points]
    a, b = linreg(lnx, lny)
    return dict(a=round(a, 4), b=round(b, 4), points=len(points))


def linreg(xs, ys):
    n = len(xs)
    mx = sum(xs) / n
    my = sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    b = sxy / sxx if sxx else 0.0
    a = my - b * mx
    return math.exp(a), b


def load_old_summary(path):
    old = json.loads(Path(path).read_text())
    recs = [r for r in old.get('records', []) if r.get('dataset') == 'paper-rect']
    out = {}
    for r in recs:
        L = r['L']
        d = out.setdefault(L, dict(inputs=0, status_counts={}, steps=[], par=[]))
        d['inputs'] += 1
        d['status_counts'][r['status']] = d['status_counts'].get(r['status'], 0) + 1
        if r['status'] == 'assembled':
            d['steps'].append(r.get('steps'))
            d['par'].append(r.get('parallel_displacement'))
    return {L: dict(v, assembled=v['status_counts'].get('assembled', 0),
                    insufficient=v['status_counts'].get('insufficient_atoms', 0),
                    deadlock=v['status_counts'].get('deadlock', 0),
                    steps_mean=mean_std(v['steps'])[0],
                    par_mean=mean_std(v['par'])[0])
            for L, v in out.items()}


# ---------------- 主入口 ----------------
def write_outputs(records, out_path, old_metrics, archive_name, n_budget):
    out_path = Path(out_path)
    parent = out_path.parent
    parent.mkdir(parents=True, exist_ok=True)
    if out_path.exists():
        raise SystemExit(f'output exists, refuse overwrite: {out_path}')
    summary = summarize(records)
    old = load_old_summary(old_metrics)
    fits = {}
    for field in ('steps', 'parallel_displacement'):
        for dataset in ('paper-rect-archived', 'paper-rect-budget'):
            f = fit_scaling(records, dataset, field)
            if f:
                fits[f'{dataset}_{field}'] = f
    comp_rows = []
    for row in summary:
        L = row['L']
        N = L * L
        paper_steps = 1.71 * (N ** 0.43)
        paper_disp = 0.58 * (N ** 0.98)
        old_row = old[L] if row['dataset'] == 'paper-rect-archived' else {}
        comp_rows.append(dict(
            dataset=row['dataset'], L=L, target_N=N, inputs=row['inputs'],
            assembled=row['assembled'],
            insufficient=row['status_counts'].get('insufficient_atoms', 0),
            failed=row['status_counts'].get('failed_local', 0)
            + row['status_counts'].get('deadlock', 0)
            + row['status_counts'].get('internal_error', 0),
            old_inputs=old_row.get('inputs'), old_assembled=old_row.get('assembled'),
            old_insufficient=old_row.get('insufficient'),
            old_deadlock=old_row.get('deadlock'),
            steps_mean=row['steps_mean'], steps_sd=row['steps_sd'],
            old_steps_mean=old_row.get('steps_mean'),
            par_mean=row['parallel_displacement_mean'],
            par_sd=row['parallel_displacement_sd'],
            old_par_mean=old_row.get('par_mean'),
            total_mean=row['total_displacement_mean'],
            total_sd=row['total_displacement_sd'],
            longest_mean=row['longest_path_mean'],
            paper_steps_pred=round(paper_steps, 2),
            paper_disp_pred=round(paper_disp, 2),
        ))
        for key in ('old_steps_mean', 'old_par_mean'):
            if comp_rows[-1][key] is not None:
                comp_rows[-1][key] = round(comp_rows[-1][key], 4)
    comp_path = parent / 'comparison.csv'
    if comp_path.exists():
        raise SystemExit(f'output exists, refuse overwrite: {comp_path}')
    if comp_rows:
        with comp_path.open('w', newline='', encoding='utf-8') as fh:
            w = csv.DictWriter(fh, fieldnames=list(comp_rows[0]), lineterminator='\n')
            w.writeheader()
            w.writerows(comp_rows)
    result = dict(
        paper='https://doi.org/10.1364/OE.578094',
        paper_version='Optics Express 33, 50034 (2025), §2 PPM, §3.3 矩形代价, Fig.5',
        paper_reproduced=False,
        scope='矩形源高密度调度：本地构造 + 逐批回放验证；调度细则为本地扩展',
        model=dict(
            loading=0.5, target_source_site_ratio=0.4,
            geometry='L 行 × ceil(2.5L) 列；居中 L×L 目标块',
            matching_cost="C'=|Δr|+0.01|Δc|（按 §3.3 同排优先解释，仅对末态计分，未作全局优化）",
            batch_rule='每批限一行或一列；同线保序、不穿透',
            phases=['0 左走廊(第0列)清空', '1 行缺额经第0列转运（满行最左端原子→缺额行左缘）',
                    '2 逐行保序压实到目标块，剩余留在外侧'],
        ),
        local_conventions=[
            '论文未公开轨迹修正与并行调度算法；本实现的三阶段构造是本地扩展',
            '位置匹配改为逐行保序压实 + 最近满行最低位转运，保留“同排优先”含义，不声称对齐全局最优匹配',
            '满行“最左端原子”先右移一格再被捐出/停靠的往返由清空走廊引起，属本地约定',
            '不模拟连续波形、损耗、清除成本与真实装置',
        ],
        metric_definitions=dict(
            steps='线移动批次数（每批限一行或一列）',
            parallel_displacement='各批最大位移之和（并行口径，非总路程）',
            total_displacement='各原子移动路程之和（格点）',
            longest_path='单原子最大总路程',
        ),
        paper_fits=PAPER_FITS,
        inputs=dict(
            paper_rect_archived=dict(kind=archive_name,
                                     size_steps='旧归档逐格输入, L∈{4,8,16,24,32}, trial 0..99',
                                     cases=500),
            paper_rect_budget=dict(kind='seed-regenerated stdlib',
                                   seed_scheme='[20261215,0,L,trial], L∈{30,32}, trial 0..N-1',
                                   seeds_per_L=n_budget, cases=2 * n_budget),
        ),
        records=records,
        summary=summary,
        fits=fits,
    )
    with out_path.open('x', encoding='utf-8') as fh:
        json.dump(result, fh, ensure_ascii=False, indent=2)
        fh.write('\n')
    return comp_path


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True,
                        help='metrics.json 输出路径（同目录生成 comparison.csv）')
    parser.add_argument('--archive-cases', type=Path,
                        default=ROOT / 'results' / 'ppm-20261028' / 'cases.jsonl.gz',
                        help='500 例 paper-rect 的归档初态与目标')
    parser.add_argument('--old-metrics', type=Path,
                        default=ROOT / 'results' / 'ppm-20261028' / 'metrics.json',
                        help='旧 PPM paper-rect 结果，用于对照')
    parser.add_argument('--budget-seeds', type=int, default=1000,
                        help='L=30/32 各自独立种子数（论文预算约 1000）')
    args = parser.parse_args(argv)
    if args.budget_seeds < 1:
        parser.error('budget-seeds 必须为正整数')
    cases = load_archived_cases(args.archive_cases)
    check_archive(cases)
    archive_name = args.archive_cases.name
    cases.extend(budget_cases(args.budget_seeds))
    records = [evaluate_case(c) for c in cases]
    comp = write_outputs(records, args.output, args.old_metrics,
                         archive_name, args.budget_seeds)
    print(json.dumps(summarize(records), ensure_ascii=False))
    print(f'wrote {args.output} and {comp}')


if __name__ == '__main__':
    main()
