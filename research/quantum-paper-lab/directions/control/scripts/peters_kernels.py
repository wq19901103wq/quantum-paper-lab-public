"""Replay Peters Fig. 4c with the second 64x64 linear map evaluated in row blocks."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
from pathlib import Path
import sys
import tempfile

import numpy as np

from peters_crossing_cases import CASES
from peters_update import (GRID, HASHES, REV, SCENARIOS, SEEDS, compare_bundle,
                           grouped, kernel, save_csv, summarize_curve)

TEMPS = (500, 900, 1300, 1700)
FIELDS = ('episode', 'velocity', 'force')


def blocked(layer):
    import torch
    if tuple(layer.weight.shape) != (64, 64):
        raise ValueError('Expected middle layer of the large actor')
    params = list(zip(layer.weight.split(16), layer.bias.split(16)))

    def apply(x):
        return torch.cat([torch.nn.functional.linear(x, w, b) for w, b in params], dim=1)
    return apply


def actor(policy):
    from src.evaluation.fig4 import load_controller
    model = load_controller(policy)
    layer = model.model[2]
    layer.forward = blocked(layer)
    return model


def assignments():
    for scenario in SCENARIOS:
        for k, temp in enumerate(TEMPS):
            for i, seed in enumerate(SEEDS):
                first = 7_000_000 + k*100_000 + i*400
                yield f'mlp_large_{seed}_{scenario}', temp, range(first, first+400)


def worker(task):
    root, policy, temp, seeds, out = task
    sys.path.insert(0, str(root))
    from scripts import evaluate_friction as driver
    original = driver.load_controller
    try:
        driver.load_controller = actor
        return driver.run_task((policy, temp*1e-6, seeds, 45, out))
    finally:
        driver.load_controller = original


def check_cases(root, policies, ref, out):
    import torch
    from scripts.evaluate_friction import run_episode
    from src.evaluation.benchmark_controllers import BenchmarkEnv
    from src.evaluation.fig4 import SCENARIOS as settings
    torch.set_num_threads(1)
    rows = []
    for n, scenario, k, i in CASES:
        name, temp = f'mlp_large_{n}_{scenario}', TEMPS[k]
        prefix = f'{name}_T{temp}/'
        seed = 7000000 + k*100000 + SEEDS.index(n)*400 + i
        ctrl = actor(policies[name])
        env = BenchmarkEnv(**{**settings[scenario], 'temperature_input':temp*1e-6})
        try:
            pairs = run_episode(env, ctrl, seed, 45).astype(np.float32)
        finally:
            env.close()
        target = np.column_stack([ref[prefix+f] for f in FIELDS[1:]])[ref[prefix+'episode']==i]
        rows.append([name, temp, seed, len(target), len(pairs), np.array_equal(pairs, target)])
    save_csv(out/'cases.csv', ('policy','temperature_uK','seed','author_pairs','pairs','both_fields_exact'), rows)
    return all(r[-1] for r in rows)


def merge(baseline, folder):
    # Only simulator outputs enter this bundle. Never fill missing runs from source data.
    result = {key: baseline[key] for key in baseline if not key.startswith('mlp_large_')}
    for name, temp, _ in assignments():
        prefix = f'{name}_T{temp}'
        with np.load(folder/(prefix+'.npz'), allow_pickle=False) as run:
            if run['noise_model'] != baseline['noise_model']:
                raise ValueError('Different noise models')
            for field in FIELDS:
                result[prefix+'/'+field] = run['pair_'+field]
    if set(baseline) != set(result):
        raise ValueError('Incomplete simulations')
    return result


def evaluate(root, out, jobs):
    sys.path.insert(0, str(root))
    out.mkdir(parents=True, exist_ok=True)
    data = root/'data/source_data_fig4'
    manifest = json.loads((data/'manifest.json').read_text())
    for path, h in {**HASHES, **{'data/source_data_fig4/'+k:v for k,v in manifest['files_sha256'].items()}}.items():
        if hashlib.sha256((root/path).read_bytes()).hexdigest() != h:
            raise ValueError(f'Unexpected input {path}')
    policies = {p['id']:p for p in manifest['policies']}
    table = json.loads((root/'outputs/Fig4.json').read_text())
    with np.load(data/'friction_crossings.npz') as ref, \
            np.load(root/'outputs/friction_evaluations/friction_crossings.npz') as old:
        cases = check_cases(root, policies, ref, out)
        print('known cases exact:', cases, flush=True)
        with tempfile.TemporaryDirectory() as tmp:
            tasks = [(root, policies[n], t, seeds, Path(tmp)) for n,t,seeds in assignments()]
            with ProcessPoolExecutor(max_workers=jobs) as pool:
                for result in pool.map(worker, tasks):
                    print(result, flush=True)
            new = merge(old, Path(tmp))
        before, after = (compare_bundle(ref, b) for b in (old, new))
        groups = [grouped(b, policies) for b in (ref, old, new)]
        count = len(ref)
    curves, summary = [], []
    for s, family in sorted(groups[0]):
        values = [g[s,family] for g in groups]
        original, previous, actual = [kernel(*v) for v in values]
        for x,a,b,c in zip(GRID, original, previous, actual):
            if np.isfinite([a,b,c]).any():
                curves.append((s,family,x,a,b,c,c-a))
        for key, value in summarize_curve(*values[-1], actual).items():
            target = table[s][family][key]['mean']
            summary.append((s,family,key,target,value,value-target))
    save_csv(out/'curves.csv', ('scenario','family','m_s','author','original_run','blocked','delta'), curves)
    save_csv(out/'comparison.csv', ('scenario','family','metric','author','blocked','delta'), summary)
    matches = {s+'/'+f:sum(abs(r[-1]) <= 1e-10 for r in curves if r[:2]==(s,f)) for s,f in groups[0]}
    passed = (cases and count==529 and len(summary)==48 and not after
              and all(abs(r[-1]) <= 1e-10 for r in curves+summary))
    metrics = dict(author_revision=REV, paper_reproduced=False, figure_passed=bool(passed),
                   known_cases_exact=cases, row_block=16, new_episodes=16000, reused_episodes=80000,
                   arrays=count, original_mismatches=len(before), mismatches=after,
                   pairs=[sum(len(v) for v,f in g.values()) for g in groups],
                   matching_grid_points={k:int(v) for k,v in matches.items()}, visible=len(curves),
                   max_abs_summary_delta=max(abs(r[-1]) for r in summary),
                   max_abs_curve_delta=max(abs(r[-1]) for r in curves))
    (out/'metrics.json').write_text(json.dumps(metrics, indent=2, allow_nan=False)+'\n')
    return passed


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=Path('inputs/peters-af85637'))
    parser.add_argument('--workers', type=int, default=5)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.name != 'metrics.json':
        parser.error('--output must end in metrics.json')
    raise SystemExit(0 if evaluate(args.source.resolve(), args.output.parent, args.workers) else 1)
