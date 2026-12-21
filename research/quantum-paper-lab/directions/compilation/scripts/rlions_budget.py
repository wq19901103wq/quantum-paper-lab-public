"""对照 RLIonS 图 4 的逐题编译时限与最终动作，另查表 II 同初态的单批搜索记录。"""
import argparse
import csv
import gzip
import hashlib
import json
from pathlib import Path
from statistics import mean

from rlions_mqt_inputs import stacks
from rlions_qv import BUDGET, INPUT
from rlions_short import CSV_OLD_SHA256


def load_cases():
    """读取图 4 的 X 型动作、编译时间与对应启发式基线。"""
    with gzip.open(INPUT, 'rt') as src:
        next(src)  # archive metadata
        return [json.loads(line) for line in src]


def by_size(cases):
    """区分正文逐题时限、程序按规模设置的秒数和整次编译耗时。"""
    for n, configured in BUDGET.items():
        group = [c for c in cases if c['ions'] == n]
        if len(group) != 100 or len({c['name'] for c in group}) != 100:
            raise ValueError(f'expected 100 distinct QV({n}) inputs')
        limits = [max(1, c['heuristic_s']) for c in group]
        elapsed = [c['compile_s'] for c in group]
        # Each move on X costs one step. Q has fractional costs.
        moves = [len(c['runs']['x'][1]) for c in group]
        if any(not m or m != c['runs']['x'][0] for m, c in zip(moves, group)):
            raise ValueError('missing or inconsistent X trajectory')
        yield dict(ions=n, paper_s=mean(limits), configured_s=configured,
                   elapsed_s=mean(elapsed), configured_within=sum(configured <= t for t in limits),
                   finished_within=sum(e <= t for e, t in zip(elapsed, limits)),
                   shorter=sum(m < c['heuristic'] for m, c in zip(moves, group)),
                   saved_pct=100 * (1 - sum(moves) / sum(c['heuristic'] for c in group)))


def same_input(case, other):
    """同名还需电路和四个寄存器中离子的顺序相同。"""
    return case['circuit'] == other['circuit'] and case['stacks'] == stacks(other)


def single_batches(cases, upstream):
    """只问单批能否在图 4 时限内产生更短的方案，不推断最终赢家首次出现的时间。"""
    root = upstream / 'Data/qv6_long'
    path = root / 'rlions/long-qv6-qvls_x_50_b_fd_l4.csv'
    if hashlib.sha256(path.read_bytes()).hexdigest() != CSV_OLD_SHA256:
        raise ValueError('expected the archived Table II search log')
    six = {c['name']: c for c in cases if c['ions'] == 6}
    matched = {}
    for name, case in six.items():
        other = json.loads((root / 'heuristic' / f'{name}.json').read_text())
        if same_input(case, other):
            matched[name] = case
    # Keep the worst eligible result for each problem, not only the best.
    worst = {}
    total = eligible = 0
    with path.open(newline='') as src:
        for row in csv.DictReader(src):
            name = row['problem_name']
            if name not in matched:
                continue
            total += 1
            if float(row['time']) > max(1, matched[name]['heuristic_s']):
                continue
            if row['solved'] != 'True':
                raise ValueError(f'unsolved batch for {name}')
            eligible += 1
            worst[name] = max(worst.get(name, 0), int(row['steps']))
    if not worst or worst.keys() != matched.keys():
        raise ValueError('missing in-budget batch')
    return dict(excluded=sorted(six.keys() - matched.keys()), matched=len(matched),
                batches=total, eligible=eligible, worst_steps=sum(worst.values()),
                heuristic_steps=sum(c['heuristic'] for c in matched.values()),
                always_shorter=sum(worst[n] < c['heuristic'] for n, c in matched.items()))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--upstream', type=Path, help='RLIonS checkout with Data/qv6_long')
    args = parser.parse_args()
    cases = load_cases()
    result = {'figure4': list(by_size(cases))}
    if args.upstream:
        result['qv6_batches'] = single_batches(cases, args.upstream)
    print(json.dumps(result, indent=2, allow_nan=False))
