"""Rebuild the missing per-episode time averages with the published simulator."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import json
import multiprocessing as mp
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parents[1]
OLD = HERE / 'results/peters-sac-20261212'
TARGET = ('affine', 'mlp', 'mlp_large')


def selected(info):
    policies = [p for p in info['policies'] if p['family'] in TARGET]
    assert len(policies) == 30 and len({p['id'] for p in policies}) == 30
    return policies


def episode_job(args):
    from scripts.evaluate_fig4 import evaluate_policy
    return evaluate_policy(args)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--workers', type=int, default=4)
    parser.add_argument('--training', type=Path, help='Use separate per-policy exports from training')
    parser.add_argument('--verify-existing', action='store_true', help='Reuse all 30 completed reruns in --output')
    args = parser.parse_args()
    sys.path.insert(0, str(args.source.resolve()))
    from src.evaluation.fig4 import FIELDS, load_groups, manifest
    from scripts.analyze_fig4_energy import analyze

    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=True)
    policies = selected(manifest())
    jobs = [(p, range(3000000, 3001000), out,
             (args.training / p['scenario'] / p['id'] / 'actor.npz' if args.training else
              HERE / 'references/peters/retrained.npz')) for p in policies]
    if not args.verify_existing:
        with ProcessPoolExecutor(args.workers, mp_context=mp.get_context('spawn')) as pool:
            for result in pool.map(episode_job, jobs):
                print(result, flush=True)

    groups = load_groups()
    for side in ('author', 'retrained'):
        if side == 'retrained':
            for p in policies:
                name = p['id'] + '.npz'
                group = groups[p['scenario']][p['family']]
                target, = [r for r in group if r['training_seed'] == p['training_seed']]
                with np.load(out / name) as run, np.load(OLD / 'evaluations' / name) as old:
                    for k in FIELDS:
                        np.testing.assert_array_equal(run[k], old[k], err_msg=name + ':' + k)
                        target[k] = run[k]
                    target['energy_time_mean'] = run['energy_time_mean']
        rng = np.random.default_rng(4026)
        reference = {s: analyze(g, 10000, rng) for s, g in groups.items()}
        (out / (side + '.json')).write_text(json.dumps(reference, allow_nan=False, indent=2) + '\n')
        # Retain only quantities needed by the paired analysis. Identity is shared across families.
        payload = {}
        for s, families in groups.items():
            for f, records in families.items():
                for k in ('energy20', 'retained', 'energy_time_mean'):
                    payload[f'{s}/{f}/{k}'] = np.stack([r[k] for r in records])
        np.savez_compressed(out / (side + '.npz'), **payload)


if __name__ == '__main__':
    main()
