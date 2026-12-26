"""Pair four nested training sizes within each lookup trial on the d=3 channel."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np
import pymatching

from yan_lookup import ROOT, all_matching, circuit, distribution, events, pack

SIZES = (100000, 500000, 1000000, 5000000)


def paired_votes(keys, labels, joint, base, sizes=SIZES):
    # Only syndromes observed in this draw can change either fallback decision.
    active, ids = np.unique(keys, return_inverse=True)
    votes = np.zeros(len(active), dtype=np.int64)
    change = joint[0, active] - joint[1, active]
    default = base[active].astype(bool)
    start = 0
    for stop in sizes:
        if not start < stop <= len(keys):
            raise ValueError('invalid prefix')
        votes += np.bincount(ids[start:stop], weights=2*labels[start:stop].astype(int)-1,
                             minlength=len(active)).astype(np.int64)
        yield dict(shots=stop, from_zero_pp=100*float(change[votes > 0].sum()),
                   from_mwpm_pp=100*float(change[(votes > 0) & ~default].sum()
                                          - change[(votes < 0) & default].sum()))
        start = stop


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    first = json.loads((ROOT/'yan-lookup-20261226/metrics.json').read_text())
    c = circuit(3)
    joint = distribution(25, events(c.detector_error_model()))
    base = all_matching(pymatching.Matching.from_detector_error_model(c.detector_error_model(decompose_errors=True)))
    mwpm = float(100*np.where(base, joint[0], joint[1]).sum())
    zero = float(100*joint[1].sum())

    def evaluate(seed, sizes):
        x, y = c.compile_detector_sampler(seed=seed).sample(sizes[-1], separate_observables=True)
        for r in paired_votes(pack(x), y[:, 0], joint, base, sizes):
            yield dict(seed=seed, shots=r['shots'], vote_zero=zero+r['from_zero_pp'],
                       vote_mwpm=mwpm+r['from_mwpm_pp'])

    for n in SIZES:
        prior = next(evaluate(20261102, [n]))
        for r in first['comparison']:
            if r['shots'] == n and r['method'] in ('vote_zero','vote_mwpm'):
                if abs(prior[r['method']] - r['population_pct']) > 1e-10:
                    raise ValueError('sparse and dense voting differ')
    rows = [r for seed in range(2026122600, 2026122632) for r in evaluate(seed, SIZES)]
    summary = dict(mwpm_pct=mwpm)
    for method in ('vote_zero', 'vote_mwpm'):
        rates = np.array([r[method] for r in rows]).reshape(-1, len(SIZES))
        summary[method] = dict(
            by_size={n:dict(mean_pct=float(col.mean()), low_pct=float(col.min()), high_pct=float(col.max()),
                            wins=int((col < mwpm).sum())) for n, col in zip(SIZES, rates.T)},
            crossed=int(((rates[:, 0] > mwpm) & (rates[:, 1] < mwpm)).sum()))
    args.out.mkdir(exist_ok=True, parents=True)
    (args.out/'prefix.json').write_text(json.dumps(summary, indent=2, allow_nan=False)+'\n')
    with (args.out/'prefix.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    print(summary)


if __name__ == '__main__':
    main()
