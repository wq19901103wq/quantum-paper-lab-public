"""Three matched distances in Fig. 5c, with four independent keys and two Ω draws."""
import argparse
from itertools import product
import json
from pathlib import Path
import sys

import numpy as np

if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'.deps/sivak-match'))

from sivak_matched import DISTANCES as D, NEW, OUTPUT, ideal_plan
from sivak_precision_analysis import (D as ORDER, METRICS, PAIRS, additional, combine, previous,
                                      structural_match)
from sivak_reference_analysis import REFERENCE, panels
from sivak_scaling import write_csv
from sivak_seeds import EXTENDED, PRECISION, REPEATS
from sivak_seeds_analysis import (RUNS, aligned, centre_rows, decoder_checks, estimates, observations,
                                  paper_data)
from sivak_size_analysis import METHODS, TIMES
from sivak_static import BATCH, EPOCHS, SHOTS, interval, per_cycle


def matched_panels():
    """Original includes *all* previous ideal counts, including the d13,d15 repeat."""
    if D != ORDER:
        raise ValueError('Unexpected distance order')
    base = combine(previous(), additional(PRECISION/'blocks'))
    small = observations(NEW, OUTPUT, base)
    large = panels(observations(base=base), REFERENCE/'blocks')['pooled']
    obs = tuple(np.concatenate((a, b), axis=axis)
                for a, b, axis in zip(small, large, (1, 0, 0, 0)))
    return panels(obs, OUTPUT/'blocks', D, ideal_plan(), [36*2**20, 12*2**22, 12*2**24])


def changes(values):
    return np.stack([values[..., j]/values[..., i]-1 for i, j in PAIRS], axis=-1)


def fit_rows(q, mask, scatter):
    if mask.sum() < 5:
        return
    for method in METHODS:
        result = estimates(q, mask, method, scatter)
        ref = result['reference']
        targets = [*ref, *changes(ref)]
        for name, slopes in result.items():
            # Equal r indices do not pair independent keys across distances.
            single = name in RUNS or name in ('r1', 'r2', 'r3', 'r4')
            values = [*slopes, *([None]*len(PAIRS) if single else changes(slopes))]
            row = dict(method=method, source=name, **dict(zip(METRICS, values)))
            row.update({f'delta_{key}': None if v is None else v-t
                        for key, v, t in zip(METRICS, values, targets)})
            yield row


def ranges(method, noise, samples):
    for metric, sample in zip(METRICS, samples, strict=True):
        lo, mid, hi = np.quantile(sample, [.025, .5, .975])
        yield dict(method=method, noise=noise, metric=metric, low=lo, median=mid,
                   high=hi, draws=sample.size)


def training_bands(pairs, method):
    """All 256 means per d. Each ratio uses their full Cartesian product."""
    ids = np.array(list(product(range(4), repeat=4)))
    means = pairs[ids].mean(1)
    ratios = [means[:, j, None]/means[None, :, i]-1 for i, j in PAIRS]
    yield from ranges(method, 'training_keys', [*means.T, *ratios])


def decoder_bands(method, noise, source, values):
    if source == 'all':
        yield from ranges(method, noise, [*values.T, *changes(values).T])


def count_rows(data):
    k, n = data['pooled'][:2]
    for j, d in enumerate(D):
        counts = [(key, 'ideal', -1, hits[j], total[j]) for key, (_, _, hits, total) in data.items()]
        counts.extend(('fixed', run, t, k[i,j,l], n[j,l])
                      for i, run in enumerate(RUNS) for l, t in enumerate(EXTENDED))
        for batch, run, t, hits, shots in counts:
            lo, hi = interval(hits, shots)
            yield dict(batch=batch, d=d, run=run, epoch=t, failures=hits, shots=shots,
                       ler=per_cycle(hits/shots), lo=lo, hi=hi)


def analyze(folder):
    data = matched_panels()
    added = len(NEW)*2*len(REPEATS)
    costs = dict(training=added*(EPOCHS+1)*BATCH*SHOTS, ideal=int(data['repeat'][3].sum()),
                 policy=int(data['pooled'][1][[D.index(d) for d in NEW]].sum())*2*len(REPEATS))
    analyze_panels(folder, data, added, costs, count_rows(data))


def analyze_panels(folder, data, added, costs, counts):
    """Apply identical selection, slopes and resampling to all measurement panels."""
    paper, scatter = paper_data(D)
    curves = {batch: aligned(obs, paper, D) for batch, obs in data.items()}
    common = np.logical_and.reduce([m for _, _, m in curves.values()])
    different = any(not np.array_equal(m, common) for _, _, m in curves.values())
    tables = dict(counts=list(counts), centres=[], fits=[], sampling=[])
    metrics = dict(paper_reproduced=False, distances=D, new_runs=added,
                   reused_runs=len(D)*len(RUNS)-added, new_shots=costs, total_new_shots=sum(costs.values()),
                   common_epochs=TIMES[common[0,0]].tolist(), panels={})
    for batch, obs in data.items():
        q, ok, mask = curves[batch]
        tables['centres'].extend(dict(batch=batch, **r) for r in centre_rows(q, ok, mask, scatter, D))
        stats = dict(epochs=TIMES[mask[0,0]].tolist(), comparable=bool(mask.sum() >= 5))
        metrics['panels'][batch] = stats
        windows = {'selected': mask}
        if different:
            windows['intersection'] = common
        for window, keep in windows.items():
            tables['fits'].extend(dict(batch=batch, window=window, **r)
                                  for r in fit_rows(q, keep, scatter))
        for noise in ('ideal', 'policy', 'decoder'):
            rows, stats[noise] = decoder_checks(obs, paper, scatter, noise=noise,
                                                distances=D, summarizer=decoder_bands)
            if stats['comparable']:
                tables['sampling'].extend(dict(batch=batch, **row) for row in rows)
        if stats['comparable']:
            for method in METHODS:
                values = estimates(q, mask, method, scatter)
                pairs = np.stack([values[f'r{i}'] for i in range(1, 5)])
                tables['sampling'].extend(dict(batch=batch, **row) for row in training_bands(pairs, method))
    metrics['comparison'] = [r for r in tables['fits'] if r['source'] in ('reference', 'all')]
    folder.mkdir(exist_ok=True, parents=True)
    structural_match(folder)
    for name, rows in tables.items():
        path = folder/f'{name}.csv'
        if rows:
            write_csv(path, rows)
        elif path.exists():
            raise ValueError(f'Stale table {path}. Use a new output directory.')
    (folder/'metrics.json').write_text(json.dumps(metrics, indent=2, allow_nan=False)+'\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=OUTPUT, help='Folder or its metrics.json path')
    output = parser.parse_args().output
    analyze(output.parent if output.name == 'metrics.json' else output)
