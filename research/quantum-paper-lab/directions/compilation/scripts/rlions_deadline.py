"""Schier 表 II，在同一批次顺序下比较首批豁免、逐题时限和一秒下限。"""
import argparse
import csv
import hashlib
from itertools import permutations
import json
from pathlib import Path

import numpy as np

from rlions_mqt import preprocess, replay
from rlions_mqt_inputs import REVISION, stacks
from rlions_short import CSV_OLD_SHA256

BASE = Path(__file__).resolve().parents[1]
INPUT = BASE/'references/rlions-qv6-batches.npz'
ORIGINAL = BASE/'results/rlions-author-table-20261102/metrics.json'
NAMES = sorted(f'qv6_{i}' for i in range(100))
MODES = ('table', 'strict_100ms', 'matched', 'one_second_floor')
SEED, DRAWS = 20261102, 50
PAPER = [47.24, 36.28, 14.66, 1.82, .71]


def paired(name, ref, sat):
    """按两套文件的实际栈名读取初态，拒绝同名异题。"""
    if ref['circuit'] != sat['circuit'] or stacks(ref) != stacks(sat):
        raise ValueError(f'{name}: incompatible inputs')
    return dict(name=name, ions=6, circuit=ref['circuit'], stacks=stacks(ref),
                ops=len(preprocess(ref['circuit'])), heuristic=ref['compiler_movements'],
                sat=sat['compiler_movements'], heuristic_s=ref['compile_time'], sat_s=sat['compile_time'])


def extract(upstream, dest):
    """保留基线动作及各题全部批次的原顺序，去掉重复的策略名和固定字段。"""
    root = upstream/'Data/qv6_long'
    path = root/'rlions/long-qv6-qvls_x_50_b_fd_l4.csv'
    if hashlib.sha256(path.read_bytes()).hexdigest() != CSV_OLD_SHA256:
        raise ValueError('unexpected source log')
    raw = {name: [] for name in NAMES}
    with path.open(newline='') as f:
        for row in csv.DictReader(f):
            if (row['solved'], row['agent'], row['rollouts']) != ('True', 'qvls_x_50_b_fd_l4', '4854'):
                raise ValueError('unexpected solve status, policy or parallelism')
            raw[row['problem_name']].append((float(row['time']), int(row['steps'])))
    meta = dict(source=f'https://github.com/m-schier/rlions/tree/{REVISION}/Data/qv6_long',
                license=(upstream/'Data/LICENSE.md').read_text().strip(),
                changes='Grouped CSV by problem, preserving time and steps in order. Paired baselines.',
                csv_sha256=CSV_OLD_SHA256, cases=[])
    arrays = {}
    for name, rows in raw.items():
        ref, sat = [json.loads((root/d/(name+'.json')).read_text()) for d in ('heuristic', 'sat')]
        meta['cases'].append(paired(name, ref, sat))
        arrays[name] = np.array(rows, dtype=[('seconds', '<f8'), ('steps', '<i4')])
    with dest.open('xb') as f:
        np.savez_compressed(f, metadata=json.dumps(meta, ensure_ascii=False), **arrays)


def verify_baselines(cases):
    """分别试遍启发式与 SAT 的 24 种统一区号，核对最后一步完成全部门。"""
    out = {}
    for key in ('heuristic', 'sat'):
        counts = {}
        for perm in permutations(range(4)):
            table = [3*a+b-(b > a) for a in perm for b in perm if a != b]
            valid = 0
            for c in cases:
                if not all(0 <= a < 12 for a in c[key]):
                    raise ValueError('invalid movement')
                acts = [table[a] for a in c[key]]
                result, _ = replay(dict(c, actions=acts, duration=len(acts)), trace=False)
                valid += not result['errors']
            counts[''.join(map(str, perm))] = valid
        if counts['1320'] != len(cases):
            raise ValueError(f'{key}: unexpected register mapping')
        out[key] = counts
    return out


def limits(seconds):
    """同题配对，表格两列用严格小于，实际截至时刻允许相等。"""
    return (.1, .1, seconds, max(1., seconds))


def select(elapsed, steps, cap, mode):
    """只取首个超时批次之前的完整前缀，原表无条件纳入首批。"""
    side = 'left' if mode in MODES[:2] else 'right'
    count = int(np.searchsorted(elapsed, cap, side=side))
    if mode == 'table':
        count = max(1, count)
    return int(steps[:count].min()) if count else None


def compare(case, batches, rng):
    """一次排列供所有条件使用，另穷举首批求出交付概率。"""
    t, steps = batches['seconds'], batches['steps']
    opt, ref = len(case['sat']), len(case['heuristic'])
    caps = limits(case['heuristic_s'])
    if (not len(t) or not np.isfinite(t).all() or t.min() <= 0 or steps.min() < opt
            or not np.isfinite(caps).all() or min(caps) <= 0):
        raise ValueError('invalid time or step count')
    picked = {mode: [] for mode in MODES}
    for _ in range(DRAWS):
        order = rng.permutation(len(t))
        elapsed = t[order].cumsum()
        ordered = steps[order]
        for mode, cap in zip(MODES, caps, strict=True):
            picked[mode].append(select(elapsed, ordered, cap, mode))
    rows = []
    for mode, cap in zip(MODES, caps, strict=True):
        eligible = t < cap if mode in MODES[:2] else t <= cap
        early = steps[eligible]
        accepted = [s for s in picked[mode] if s is not None]
        n = len(accepted)
        rows.append(dict(name=case['name'], mode=mode, cap_s=cap, heuristic_s=case['heuristic_s'],
                         heuristic_steps=ref, sat_steps=opt, fastest_s=float(t.min()), batches=len(t),
                         eligible_first=len(early), worst_eligible=int(early.max()) if len(early) else None,
                         draws=DRAWS, counted=n, missed=DRAWS-n, won=sum(s < ref for s in accepted),
                         tied=accepted.count(ref), lost=sum(s > ref for s in accepted), steps=sum(accepted),
                         **{f'gap{k}': sum(min(3, s-opt) == k for s in accepted) for k in range(4)}))
    return rows


def summarize(rows):
    """缺题时只报告有解样本的配对均值，并列未交付分母。"""
    def total(key):
        return sum(r[key] for r in rows)
    n = total('counted')
    ref = sum(r['counted']*r['heuristic_steps'] for r in rows)
    sat = sum(r['counted']*r['sat_steps'] for r in rows)
    return dict(draws=total('draws'), counted=n, missed=total('missed'), won=total('won'),
                tied=total('tied'), lost=total('lost'),
                exact_first_in_time_pct=100*sum(r['eligible_first']/r['batches'] for r in rows)/len(rows),
                no_possible_first=[r['name'] for r in rows if not r['eligible_first']],
                all_first_fit=sum(r['eligible_first'] == r['batches'] for r in rows),
                all_eligible_shorter=sum(r['eligible_first'] > 0 and r['worst_eligible'] < r['heuristic_steps']
                                         for r in rows),
                counted_only=dict(steps=total('steps')/n, heuristic=ref/n, sat=sat/n,
                                  saved_pct=100*(1-total('steps')/ref),
                                  gap_pct=[100*total(f'gap{k}')/n for k in range(4)],
                                  mean_gap=(total('steps')-sat)/n) if n else None)


def run(path, output):
    """重排每道题的整条记录，对照旧脚本实测结果与正式版表 II。"""
    rng = np.random.RandomState(SEED)
    rows = []
    with np.load(path, allow_pickle=False) as archive:
        meta = json.loads(str(archive['metadata']))
        cases = meta['cases']
        if ([c['name'] for c in cases] != NAMES or set(archive.files) != set(NAMES + ['metadata'])
                or meta['csv_sha256'] != CSV_OLD_SHA256):
            raise ValueError('unexpected Table II archive')
        checked = verify_baselines(cases)
        for case in cases:
            rows.extend(compare(case, archive[case['name']], rng))
    count = sum(row['batches'] for row in rows if row['mode'] == 'table')
    if count != 778389:
        raise ValueError('incomplete batch counts')
    groups = {m: summarize([r for r in rows if r['mode'] == m]) for m in MODES}
    table = groups['table']['counted_only']
    original = json.loads(ORIGINAL.read_text())['tables'][0][0]
    old = [original[k]*100 for k in ('Opt. Gap 0','Opt. Gap 1','Opt. Gap 2','Opt. Gap > 2')]
    np.testing.assert_allclose(table['gap_pct'], old, atol=1e-10, rtol=0)
    delta = [round(x-y, 10) for x, y in zip(table['gap_pct']+[table['mean_gap']], PAPER, strict=True)]
    times = np.array([c['heuristic_s'] for c in cases])
    metrics = dict(seed=SEED, draws_per_case=DRAWS, batches=count, baseline_replay=checked,
                   retained_gates=sum(c['ops'] for c in cases), heuristic_mean_s=float(times.mean()),
                   heuristic_median_s=float(np.median(times)), heuristic_under_100ms=int((times < .1).sum()),
                   paper_table_100ms=PAPER, table_delta=delta, within_printed=[abs(d) <= .005 for d in delta],
                   groups=groups, paper_reproduced=False)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.with_name('comparison.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    output.write_text(json.dumps(metrics, indent=2, allow_nan=False)+'\n')
    return metrics


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive', type=Path, default=INPUT)
    parser.add_argument('--upstream', type=Path, help='Rebuild --archive at a new path before replay')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.upstream:
        extract(args.upstream, args.archive)
    run(args.archive, args.output)
