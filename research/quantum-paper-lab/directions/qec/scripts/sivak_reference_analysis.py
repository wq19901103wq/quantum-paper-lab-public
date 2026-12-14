"""Fig. 5c sensitivity to one shared ideal reference per distance, policies held fixed."""
import argparse
import json
from pathlib import Path
import sys

import numpy as np

# The catalog runner launches this script without a direction-specific PYTHONPATH.
if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'.deps/sivak-match'))

from sivak_precision import cached, plan as previous_plan
from sivak_reference import REFERENCE, plan
from sivak_scaling import write_csv
from sivak_seeds import DISTANCES, PRECISION
from sivak_seeds_analysis import (aligned, centre_rows, decoder_checks, estimates, fit_rows as fits,
                                  observations, paper_data, seed_checks)
from sivak_size_analysis import METHODS, TIMES
from sivak_static import per_cycle


def panels(obs, blocks, distances=DISTANCES, jobs=None, budget=None):
    k, n, floor, total = obs
    hits, shots = np.zeros_like(floor), np.zeros_like(total)
    digests = {job[0]: cached(job, PRECISION/'blocks').digest for job in previous_plan()
               if job[0] in distances and job[1] == 0}
    seen = set()
    for job in plan() if jobs is None else jobs:
        if job[1:3] != (0, -1) or job[3] in seen:
            raise ValueError(f'Not an independent ideal block {job}')
        seen.add(job[3])
        row = cached(job, blocks)
        j = distances.index(job[0])
        if row.digest != digests[job[0]]:
            raise ValueError(f'Different ideal gate rates at d={job[0]}')
        hits[j] += row.failures
        shots[j] += row.shots
    if not np.array_equal(total if budget is None else budget, shots):
        raise ValueError('Unexpected reference budgets')
    return dict(original=obs, repeat=(k, n, hits, shots), pooled=(k, n, floor+hits, total+shots))


def fit_rows(batch, q, mask, scatter, window):
    for row in fits(q, mask, scatter):
        yield dict(batch=batch, window=window, **row)


def analyze(folder):
    data = panels(observations(), REFERENCE/'blocks')
    paper, scatter = paper_data()
    curves = {key: aligned(obs, paper) for key, obs in data.items()}
    common = np.logical_and.reduce([m for _, _, m in curves.values()])
    tables = dict(counts=[], centres=[], fits=[], sampling=[], leave_one_out=[])
    metrics = dict(paper_reproduced=False, distances=DISTANCES, new_runs=0, fixed_runs=16,
                   new_ideal_shots=int(data['repeat'][3].sum()), common_epochs=TIMES[common[0,0]].tolist(),
                   panels={})
    for batch, obs in data.items():
        for d, hits, shots in zip(DISTANCES, *obs[2:]):
            tables['counts'].append(dict(batch=batch, d=d, failures=hits, shots=shots,
                                         ler=per_cycle(hits/shots)))
        q, ok, mask = curves[batch]
        tables['centres'].extend(dict(batch=batch, **row) for row in centre_rows(q, ok, mask, scatter))
        stats = dict(epochs=TIMES[mask[0,0]].tolist(), comparable=bool(mask.sum() >= 5))
        metrics['panels'][batch] = stats
        tables['fits'].extend(fit_rows(batch, q, mask, scatter, 'selected'))
        if any(not np.array_equal(m, common) for _, _, m in curves.values()):
            tables['fits'].extend(fit_rows(batch, q, common, scatter, 'intersection'))
        for noise in ('ideal', 'policy', 'decoder'):
            rows, stats[noise] = decoder_checks(obs, paper, scatter, noise=noise)
            if stats['comparable']:
                tables['sampling'].extend(dict(batch=batch, **r) for r in rows if r['source'] == 'all')
        if stats['comparable']:
            for method in METHODS:
                values = estimates(q, mask, method, scatter)
                pairs = np.array([values[f'r{i}'] for i in range(1, 5)])
                bands, deleted = seed_checks(pairs, method)
                for name, rows in [('sampling', bands), ('leave_one_out', deleted)]:
                    tables[name].extend(dict(batch=batch, **r) for r in rows if r['source'] == 'all')
    metrics['comparison'] = [r for r in tables['fits'] if r['source'] in ('reference', 'all')]
    folder.mkdir(exist_ok=True, parents=True)
    for name, rows in tables.items():
        path = folder/f'{name}.csv'
        if rows:
            write_csv(path, rows)
        elif path.exists():
            raise ValueError(f'Stale table {path}. Use a new output directory.')
    (folder/'metrics.json').write_text(json.dumps(metrics, indent=2, allow_nan=False)+'\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=REFERENCE,
                        help='Output directory or its metrics.json path')
    output = parser.parse_args().output
    analyze(output.parent if output.name == 'metrics.json' else output)
