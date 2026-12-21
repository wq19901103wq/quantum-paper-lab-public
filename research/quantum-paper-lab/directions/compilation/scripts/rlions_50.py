"""Compare strict QV50 deadlines with Schier's archive and two local search variants."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import csv
import gzip
import json
import os
from pathlib import Path
from statistics import mean
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic

from rlions_mqt import preprocess, replay
from rlions_qv import INPUT, BUDGET

ARMS = ('td', 'fixed')
INITIAL = [0, -1, -2.5, 0, 0, 0, 0]


def inputs():
    with gzip.open(INPUT, 'rt') as src:
        next(src)
        cases = [c for line in src if (c := json.loads(line))['ions'] == 50]
    if len(cases) != 100 or {c['name'] for c in cases} != {f'qv50_{i}' for i in range(100)}:
        raise ValueError('expected each QV50 problem once')
    return sorted(cases, key=lambda c: int(c['name'].split('_')[1]))


def build(binary):
    cmd = [os.getenv('CXX', 'c++'), '-O3', '-std=c++17']
    if sys.platform == 'darwin':
        sdk = subprocess.check_output(['xcrun', '--show-sdk-path'], text=True).strip()
        cmd += ['-isystem', sdk + '/usr/include/c++/v1']
    subprocess.run([*cmd, str(Path(__file__).with_suffix('.cpp')), '-o', binary], check=True)


def validate(problem, codes):
    moves = [int(c, 16) for c in codes]
    result, _ = replay(dict(problem, actions=moves, duration=len(moves)), trace=False)
    if result['errors']:
        raise ValueError((problem['name'], result['errors']))


def select(trials, cap):
    return min((i for i, t in enumerate(trials) if t['ready_s'] <= cap),
               key=lambda i: trials[i]['steps'], default=None)


def search(binary, problem, cap, arm):
    begin = monotonic()
    order = problem['stacks'][2]
    gates = preprocess(problem['circuit'])
    if sorted(order) != list(range(50)) or len(gates) != problem['ops']:
        raise ValueError('unexpected placement or gate count')
    payload = ' '.join(map(str, order)) + f' {len(gates)}\n'
    payload += ''.join(f'{a} {b}\n' for a, b in gates)
    seed = 20261221 + int(problem['name'].split('_')[1]) * 10
    weights = INITIAL
    trials = []
    for r in range(5):
        train = int(arm == 'td' and r < 4)
        data = payload + f'{seed+r} {train} ' + ' '.join(map(str, weights))
        left = cap - (monotonic() - begin)
        if left <= 0:
            break
        try:
            out = subprocess.run([binary], input=data, capture_output=True, text=True,
                                 timeout=left, check=True)
        except subprocess.TimeoutExpired:
            break
        codes, *params = out.stdout.split()
        validate(problem, codes)
        trials.append(dict(steps=len(codes), weights=weights, actions=codes,
                           ready_s=monotonic() - begin))
        weights = list(map(float, params))
    return dict(trials=trials, selected=select(trials, cap), elapsed_s=monotonic() - begin)


def run_one(job):
    binary, problem, cap = job
    # Alternate which arm runs first. Each starts from the same weights.
    arms = ARMS if int(problem['name'].split('_')[1]) % 2 else ARMS[::-1]
    result = {arm: search(binary, problem, cap, arm) for arm in arms}
    return dict(name=problem['name'], cap_s=cap, **result)


def execute(output, jobs):
    cases = inputs()
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as folder:
        binary = Path(folder) / 'planner'
        build(binary)
        tasks = [(binary, {k: c[k] for k in ('name', 'ions', 'stacks', 'ops', 'circuit')},
                  max(1., c['heuristic_s'])) for c in cases]
        with ProcessPoolExecutor(jobs) as pool, gzip.open(output / 'trials.jsonl.gz', 'xt') as f:
            for n, row in enumerate(pool.map(run_one, tasks), 1):
                print(json.dumps(row, separators=(',', ':'), allow_nan=False), file=f, flush=True)
                if n % 10 == 0:
                    print(n, 'QV50 pairs recorded', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True, help='path for metrics.json')
    parser.add_argument('--jobs', type=int, default=6)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--search-only', action='store_true')
    mode.add_argument('--replay-only', action='store_true')
    args = parser.parse_args()
    if not args.replay_only:
        execute(args.output.parent, args.jobs)
    if not args.search_only:
        from rlions_50_report import report
        report(args.output)
