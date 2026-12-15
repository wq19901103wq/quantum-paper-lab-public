"""Simulate archived X and Q transfers from Schier et al., arXiv:2605.22463v1.
Q-chip conventions follow EnvQ and TestSets at 61cc190395ff237ec31de9d72a8d596ee711270a.
"""
import argparse
from collections import Counter, defaultdict, deque
import csv
import gzip
import json
from pathlib import Path
from statistics import mean

from rlions_mqt import preprocess, replay

INPUT = Path(__file__).resolve().parents[1] / 'references/rlions-qv.jsonl.gz'
TABLE = dict(x=50, linear=50, same_gamma=26, noshaped=26, basic=0)
BUDGET = dict(zip(range(6, 51, 4), (1, 1, 1, 2, 4.5, 8.5, 14, 20.5, 32, 44, 61, 78)))


def q_transfer(spam, drum, compute, capacity, action):
    """Ends 1 and 2 share a circular register. Return quarter-step ticks."""
    if not 0 <= action < 12:
        raise ValueError('invalid action')
    src, j = divmod(action, 3)
    dst = j + (j >= src)
    if src in (1, 2) and dst in (1, 2):
        ion = drum[0 if src == 1 else -1]
        drum.rotate(-1 if src == 1 else 1)
        return 1 if ion is None else 4
    if src in (1, 2):
        ion = drum.popleft() if src == 1 else drum.pop()
        if ion is None:
            raise ValueError('cannot unload an empty slot')
        if src == 1:
            drum.append(None)
        else:
            drum.appendleft(None)
    else:
        source = spam if src == 0 else compute
        if not source:
            raise ValueError('empty source')
        ion = source.pop()
    if dst in (1, 2):
        if drum[-1 if dst == 1 else 0] is not None:
            raise ValueError('insertion would displace an ion')
        drum.rotate(1 if dst == 1 else -1)
        drum[0 if dst == 1 else -1] = ion
    else:
        target = spam if dst == 0 else compute
        if len(target) >= (capacity if dst == 0 else 2):
            raise ValueError('destination full')
        target.append(ion)
    return 4


def q_duration(case, capacity, moves):
    spam, front, back, compute = map(list, case['stacks'])
    ions = front + back
    if spam or compute or len(set(ions)) != len(ions) or not len(ions) == case['ions'] <= 50:
        raise ValueError('invalid QV placement')
    drum = deque(ions + [None] * (50 - len(ions)))
    pending = {i: deque() for i in ions}
    gates = preprocess(case['circuit'])
    if len(gates) != case['ops']:
        raise ValueError('wrong gate count')
    for k, (a, b) in enumerate(gates):
        pending[a].append(k)
        pending[b].append(k)
    ticks = done = 0
    for step, act in enumerate(moves, 1):
        ticks += q_transfer(spam, drum, compute, capacity, act)
        if len(compute) == 2:
            a, b = map(pending.get, compute)
            if a and b and a[0] == b[0]:
                a.popleft()
                b.popleft()
                done += 1
                if done == len(gates):
                    if step != len(moves):
                        raise ValueError('trailing moves')
                    return ticks / 4
    raise ValueError('circuit incomplete')


def durations(case):
    values = {}
    for label, (archived, codes) in case['runs'].items():
        if archived is None and not codes:
            continue
        moves = [int(c, 16) for c in codes]
        if label in ('q', 'q3'):
            value = q_duration(case, 3 if label == 'q3' else 1, moves)
        else:
            result, _ = replay(dict(case, actions=moves, duration=archived), trace=False)
            if result['errors']:
                raise ValueError((case['name'], label, result['errors']))
            value = result['first_completion_step']
        if value != archived:
            raise ValueError((case['name'], label, archived, value))
        values[label] = value
    return values


def analyze(path):
    samples, totals = defaultdict(list), Counter()
    with gzip.open(path, 'rt') as source:
        meta = json.loads(next(source))
        for line in source:
            case = json.loads(line)
            if case['runs'].keys() != meta['agents'].keys():
                raise ValueError('method omitted')
            values = durations(case)
            totals['solved'] += len(values)
            totals['unsolved'] += len(case['runs']) - len(values)
            totals['actions'] += sum(len(r[1]) for r in case['runs'].values())
            totals['gates'] += len(values) * case['ops']
            samples[case['ions']].append(dict(values, name=case['name'], ops=case['ops'],
                 heuristic=case['heuristic'], compile_s=case['compile_s'], heuristic_s=case['heuristic_s']))
    rows, groups = [], []
    if samples.keys() != BUDGET.keys():
        raise ValueError('missing or unexpected QV sizes')
    for i, n in enumerate(BUDGET):
        cases = samples[n]
        if len(cases) != 100 or len({c['name'] for c in cases}) != 100:
            raise ValueError('expected 100 distinct cases')
        counts = {key: sum(key in c for c in cases) for key in meta['agents']}
        groups.append(dict(ions=n, solved=counts, code_budget_s=BUDGET[n],
                           mean_paper_budget_s=mean(max(1, c['heuristic_s']) for c in cases),
                           mean_archived_s=mean(c['compile_s'] for c in cases)))
        for fig in ('4', '5', '6'):
            denominator = sum(c['heuristic' if fig == '4' else 'ops'] for c in cases)
            for method, targets in meta[fig].items():
                actual = sum(c[method] for c in cases) / denominator
                diff = actual - targets[i]
                rows.append(dict(figure=fig, ions=n, method=method, pdf=targets[i], simulated=actual,
                                 difference=diff, passed=abs(diff) <= (.001 if fig == '4' else .01)))
    table, endpoints = {}, {}
    for method, target in TABLE.items():
        largest = max((g['ions'] for g in groups if g['solved'][method] == 100), default=0)
        table[method] = dict(paper=target, local=largest, difference=largest-target)
    for n, paper in [(6, 16.2), (50, 36.3)]:
        point = next(r for r in rows if r['ions'] == n and r['method'] == 'x' and r['figure'] == '4')
        reduction = 100 * (1 - point['simulated'])
        endpoints[n] = dict(paper=paper, local=reduction, difference_pp=reduction-paper,
                            passed=abs(reduction-paper) <= .05)
    figures = {}
    for fig in meta.keys() & {'4', '5', '6'}:
        subset = [r for r in rows if r['figure'] == fig]
        figures[fig] = dict(points=len(subset), matched=sum(r['passed'] for r in subset),
                            max_error=max(abs(r['difference']) for r in subset))
    return dict(totals=totals, figure_centers=figures, improvement_percent=endpoints,
                table_III=table, groups=groups, paper_reproduced=False), rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, default=INPUT)
    parser.add_argument('--output', type=Path, required=True, help='metrics.json path')
    args = parser.parse_args()
    metrics, rows = analyze(args.input)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(metrics, indent=2, sort_keys=True, allow_nan=False) + '\n')
    with args.output.with_name('comparison.csv').open('w', newline='') as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


if __name__ == '__main__':
    main()
