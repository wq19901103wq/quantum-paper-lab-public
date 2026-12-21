"""Replay complete QV50 plans and compare matched deadlines without dropping late cases."""
import csv
from itertools import permutations
from pathlib import Path
import subprocess
import gzip
import json
from math import comb
from statistics import mean

from rlions_50 import ARMS, INITIAL, inputs, select, validate
from rlions_mqt_inputs import REVISION, stacks
from rlions_qv import BUDGET, INPUT

REFERENCE = INPUT.with_name('rlions-qv50-heuristic.json.gz')


def extract(checkout, dest):
    """Save only the original heuristic action numbers after matching all inputs."""
    if subprocess.check_output(['git', '-C', checkout, 'rev-parse', 'HEAD'], text=True).strip() != REVISION:
        raise ValueError('expected v1.0')
    root = checkout / 'Data'
    data = dict(source=f'https://github.com/m-schier/rlions/tree/{REVISION}/Data/qv/heuristic',
                license=(root / 'LICENSE.md').read_text().strip(),
                changes='QV50 only. One hex digit per original action.', actions={})
    for c in inputs():
        ref = json.loads((root / 'qv/heuristic' / (c['name'] + '.json')).read_text())
        if (stacks(ref) != c['stacks'] or ref['circuit'] != c['circuit']
                or ref['compile_time'] != c['heuristic_s']
                or len(ref['compiler_movements']) != c['heuristic']):
            raise ValueError('mismatched heuristic')
        data['actions'][c['name']] = ''.join(format(i, 'x') for i in ref['compiler_movements'])
    with dest.open('xb') as f, gzip.GzipFile(filename='', fileobj=f, mode='wb', mtime=0) as z:
        z.write(json.dumps(data, separators=(',', ':')).encode())


def verify_reference(cases):
    """Test one shared register permutation across all 100 heuristic traces."""
    with gzip.open(REFERENCE, 'rt') as src:
        actions = json.load(src)['actions']
    if actions.keys() != {c['name'] for c in cases}:
        raise ValueError('incomplete heuristic set')
    matches = []
    for perm in permutations(range(4)):
        table = ''.join(format(3*a + b - (b > a), 'x') for a in perm for b in perm if a != b)
        translate = str.maketrans('0123456789ab', table)
        for c in cases:
            codes = actions[c['name']].translate(translate)
            if len(codes) != c['heuristic']:
                raise ValueError('incorrect heuristic count')
            try:
                validate(c, codes)
            except ValueError:
                break
        else:
            matches.append(list(perm))
    if len(matches) != 1:
        raise ValueError('expected one common register numbering')
    return matches[0]


def comparison(actual, baseline):
    pairs = [(a, b) for a, b in zip(actual, baseline, strict=True)
             if a is not None and b is not None]
    if not pairs:
        return dict(pairs=0)
    shorter = sum(a < b for a, b in pairs)
    longer = sum(a > b for a, b in pairs)
    result = dict(pairs=len(pairs), shorter=shorter, longer=longer,
                  tied=len(pairs) - shorter - longer)
    if len(pairs) == len(baseline):
        saved = sum(baseline) - sum(actual)
        result.update(steps=sum(actual), saved=saved, saved_pct=100 * saved / sum(baseline))
    return result


def check_arm(c, row, arm):
    group = row[arm]
    trials = group['trials']
    if len(trials) > 5 or select(trials, row['cap_s']) != group['selected']:
        raise ValueError('incorrect number of trials or cutoff selection')
    previous = 0
    for i, t in enumerate(trials):
        if not previous <= t['ready_s'] <= group['elapsed_s']:
            raise ValueError('inconsistent clock')
        previous = t['ready_s']
        if (arm == 'fixed' or not i) and t['weights'] != INITIAL:
            raise ValueError('unexpected weights')
        if len(t['actions']) != t['steps']:
            raise ValueError('length mismatch')
        validate(c, t['actions'])
    best = group['selected']
    return {f'{arm}_rounds': len(trials), f'{arm}_elapsed_s': group['elapsed_s'],
            f'{arm}_round': None if best is None else best + 1,
            f'{arm}_ready_s': None if best is None else trials[best]['ready_s'],
            f'{arm}_steps': None if best is None else trials[best]['steps']}


def paired(c, row):
    cap = max(1., c['heuristic_s'])
    if c['name'] != row['name'] or row['cap_s'] != cap:
        raise ValueError('input or deadline mismatch')
    steps, actions = c['runs']['x']
    if steps != len(actions):
        raise ValueError('inconsistent X duration')
    validate(c, actions)
    result = dict(name=c['name'], gates=c['ops'], cap_s=cap, heuristic=c['heuristic'],
                  x_final=int(steps), x_elapsed_s=c['compile_s'], configured_s=BUDGET[50],
                  x_confirmed_steps=int(steps) if c['compile_s'] <= cap else None)
    for arm in ARMS:
        result.update(check_arm(c, row, arm))
    a, b = (row[arm]['trials'] for arm in ARMS)
    if a and b and a[0]['actions'] != b[0]['actions']:
        raise ValueError('first round should be identical')
    return result


def summarize(rows):
    def col(key):
        return [r[key] for r in rows]
    h = col('heuristic')
    x = comparison(col('x_final'), h)
    eligible = [r for r in rows if r['configured_s'] <= r['cap_s']]
    # Conditional on identical batch prefixes and best-so-far retention.
    # This is NOT a strict deadline result or a measured fallback.
    gain = sum(max(0, r['heuristic'] - r['x_final']) for r in eligible)
    result = dict(paper_reproduced=False, problems=len(rows), gates=sum(col('gates')),
                  heuristic_steps=sum(h), mean_cap_s=mean(col('cap_s')),
                  min_cap_s=min(col('cap_s')), max_cap_s=max(col('cap_s')),
                  x_archive=dict(x, mean_elapsed_s=mean(col('x_elapsed_s')),
                                 difference_pp=x['saved_pct'] - 36.3),
                  x_strict=comparison(col('x_confirmed_steps'), h),
                  conditional_batch_with_fallback=dict(names=[r['name'] for r in eligible],
                                                       min_saved=gain, min_pct=100*gain/sum(h)))
    for arm in ARMS:
        elapsed = col(arm + '_elapsed_s')
        result[arm] = dict(comparison(col(arm + '_steps'), h),
                           rounds=sum(col(arm + '_rounds')), mean_elapsed_s=mean(elapsed),
                           max_elapsed_s=max(elapsed),
                           min_margin_s=min(c-e for c, e in zip(col('cap_s'), elapsed)))
    learn = comparison(col('td_steps'), col('fixed_steps'))
    # Exact two-sided sign test across circuits, discarding ties only for this test.
    n = learn['shorter'] + learn['longer']
    edge = min(learn['shorter'], learn['longer'])
    learn['sign_test_p'] = min(1., 2 * sum(comb(n, i) for i in range(edge+1)) / 2**n)
    result['td_vs_fixed'] = learn
    return result


def report(output):
    cases = inputs()
    mapping = verify_reference(cases)
    with gzip.open(output.with_name('trials.jsonl.gz'), 'rt') as src:
        rows = [paired(c, json.loads(line)) for c, line in zip(cases, src, strict=True)]
    with output.with_name('comparison.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    data = json.dumps(dict(summarize(rows), heuristic_register_order=mapping), indent=2, allow_nan=False)
    output.write_text(data + '\n')
    print(data)


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description='Extract QV50 baseline actions from v1.0')
    parser.add_argument('checkout', type=Path)
    parser.add_argument('dest', type=Path)
    args = parser.parse_args()
    extract(args.checkout, args.dest)
