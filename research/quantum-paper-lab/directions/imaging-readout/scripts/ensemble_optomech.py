"""Reuse the optomechanical data and ABC in ensemble-param-est (Fig.11).

Source commit b1affcb7c6033c2c6a18d5e772130c730afae471. ABC preserves the
author's unusual underflow/overflow histogram bin. The CNN training path
is not implemented here; its label-sign discrepancy is documented separately.
"""
import argparse
import json
import platform
import resource
import sys
import time
from pathlib import Path

import numpy as np

from ensemble_author_inference import load_neural_classes, sha


def write(path, value):
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(value, indent=2, allow_nan=False))
    tmp.replace(path)


def prepare(source):
    """Use the author's CSV dtype, row order and stratified random split."""
    import pandas as pd
    from sklearn.model_selection import train_test_split
    data = source/'data/abc_non_lin_om_data'
    if (data/'split.json').exists():
        print((data/'split.json').read_text(), flush=True)
        return
    x = np.concatenate([pd.read_csv(data/f'Delta_{i}.csv', header=None)
                        .to_numpy()[:, :-1].astype('float32').T for i in range(1, 101)])
    y = np.repeat(np.arange(1, 101)/10., 4000)
    assert x.shape == (400000, 80) and np.isfinite(x).all()
    tr, te = train_test_split(np.arange(len(x)), test_size=.2,
                             random_state=42, stratify=y)
    records = {}
    for name, idx in [('train', tr), ('test', te)]:
        out = data/name
        out.mkdir(exist_ok=True)
        np.save(out/'taus.npy', x[idx])
        np.save(out/'deltas.npy', y[idx])
        np.save(out/'original_rows.npy', idx)
        records[name] = dict(shape=list(x[idx].shape), max_tau=float(x[idx].max()),
                            per_detuning=np.unique(y[idx], return_counts=True)[1].tolist(),
                            sha256={n: sha(out/n) for n in ('taus.npy', 'deltas.npy', 'original_rows.npy')})
    write(data/'split.json', dict(records=records, seed=42, test_fraction=.2,
          source_commit='b1affcb7c6033c2c6a18d5e772130c730afae471',
          stored_label_sign='positive magnitude; physical detuning is negative'))
    print(json.dumps(records), flush=True)


def abc_reference(library, labels, observed, indices):
    """Literal notebook histogram, with supplied indices for an exact comparison."""
    counts, edges = np.histogram(observed, bins=16)
    bins = np.digitize(library[indices], edges[:-1], right=False)-1
    hist = np.zeros((len(indices), 16), dtype=int)
    np.add.at(hist, (np.repeat(np.arange(len(indices)), 80), bins.ravel()), 1)
    accepted = np.sum((hist-counts)**2, axis=1) <= 81
    return labels[indices[accepted]]


def abc_kernel():
    """Same integer histogram and cutoff; sorted rows avoid large temporaries."""
    from numba import njit

    @njit(cache=True, nogil=True)
    def accepted(sorted_library, labels, indices, edges, obs):
        total, count = 0., 0
        for index in indices:
            row = sorted_library[index]
            previous = np.searchsorted(row, edges[0], side='left')
            used, distance = 0, 0
            for bin_id in range(15):
                upper = np.searchsorted(row, edges[bin_id+1], side='left')
                current = upper-previous
                previous = upper
                used += current
                distance += (current-obs[bin_id])**2
                if distance > 81:
                    break
            if distance <= 81:
                # np.add.at maps underflow index -1 into the last bin too.
                distance += (80-used-obs[15])**2
                if distance <= 81:
                    count += 1
                    total += labels[index]
        return count, total/count if count else np.nan
    return accepted


def run_abc(a):
    data = a.source/'data/abc_non_lin_om_data'
    x = np.load(data/'train/taus.npy')
    y = -np.load(data/'train/deltas.npy')
    test = np.load(data/'test/taus.npy')[:a.samples]
    truth = -np.load(data/'test/deltas.npy')[:a.samples]
    sorted_x = np.sort(x, axis=1)
    kernel = abc_kernel()
    probes = []
    for i in range(3):
        indices = np.random.default_rng(np.random.SeedSequence([a.seed, i])).choice(len(x), 100000, replace=False)
        hist, edges = np.histogram(test[i], bins=16)
        ref = abc_reference(x, y, test[i], indices)
        count, mean = kernel(sorted_x, y, indices, edges, hist)
        assert count == len(ref)
        assert abs(mean-ref.mean()) < 1e-12 if count else np.isnan(mean)
        probes.append(dict(index=i, accepted=count, mean=mean if count else None,
                           reference_mean=float(ref.mean()) if count else None))
    del x
    a.output.mkdir(parents=True, exist_ok=a.resume)
    run_path = a.output/'run.json'
    config = dict(samples=a.samples, seed=a.seed, library_samples=100000, epsilon=9,
                  source_commit='b1affcb7c6033c2c6a18d5e772130c730afae471')
    old = json.loads(run_path.read_text()) if a.resume and run_path.exists() else {}
    if old:
        assert old['config'] == config
    run = dict(status='running', command=sys.argv, config=config, paper_reproduced=False,
               scope=f'Author optical-mechanical ABC baseline on the first {a.samples} held-out trajectories; no neural training',
               identity='author ABC algorithm on author simulated trajectories',
               original_rng='unseeded default_rng per observation; local seed is explicit',
               metric_issue='author averages sqrt(error^2+1e-8), which is not RMSE',
               histogram='16 observed-data bins; underflow and overflow both accumulate in bin 15',
               reference_probes=probes, platform=platform.platform(),
               source_url='https://github.com/amanuelanteneh/ensemble-param-est',
               split=json.loads((data/'split.json').read_text()),
               metric_denominator='finite accepted posterior means only; no-acceptance count reported separately')
    write(run_path, run)
    start = time.perf_counter()
    for begin in range(0, a.samples, 100):
        path = a.output/f'block-{begin:05d}.npz'
        if path.exists() and a.resume:
            continue
        means, accepted = [], []
        for i in range(begin, min(begin+100, a.samples)):
            indices = np.random.default_rng(np.random.SeedSequence([a.seed, i])).choice(len(y), 100000, replace=False)
            hist, edges = np.histogram(test[i], bins=16)
            count, mean = kernel(sorted_x, y, indices, edges, hist)
            means.append(mean)
            accepted.append(count)
        np.savez(path, mean=means, accepted=accepted, truth=truth[begin:begin+100])
        elapsed = time.perf_counter()-start
        print(json.dumps(dict(completed=begin+len(means), seconds=elapsed,
                              mean_accepted=float(np.mean(accepted)))), flush=True)
    blocks = [np.load(p) for p in sorted(a.output.glob('block-*.npz'))]
    prediction = np.concatenate([b['mean'] for b in blocks])
    accepted = np.concatenate([b['accepted'] for b in blocks])
    assert len(prediction) == len(truth)
    records = []
    for delta in np.unique(truth):
        mask = truth == delta
        valid = mask & np.isfinite(prediction)
        error = prediction[valid]-delta
        records.append(dict(delta=float(delta), samples=int(mask.sum()), valid=int(valid.sum()),
            author_smoothed_mae=float(np.mean(np.sqrt(error**2+1e-8))) if len(error) else None,
            rmse=float(np.sqrt(np.mean(error**2))) if len(error) else None,
            bias=float(error.mean()) if len(error) else None))
    valid = np.isfinite(prediction)
    metrics = dict(records=records, samples=len(truth), no_acceptance=int((~valid).sum()),
                   global_rmse=float(np.sqrt(np.mean((prediction[valid]-truth[valid])**2))),
                   mean_point_rmse=float(np.mean([r['rmse'] for r in records if r['valid']])),
                   mean_author_smoothed_mae=float(np.mean([r['author_smoothed_mae'] for r in records if r['valid']])),
                   accepted_min=int(accepted.min()), accepted_mean=float(accepted.mean()))
    np.savez_compressed(a.output/'predictions.npz', prediction=prediction, truth=truth, accepted=accepted)
    write(a.output/'metrics.json', metrics)
    run.update(status='passed', resume_segment_seconds=time.perf_counter()-start,
               peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*(1 if sys.platform=='darwin' else 1024))
    write(run_path, run)
    print(json.dumps({k:v for k,v in metrics.items() if k!='records'}), flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode', choices=['prepare', 'abc'])
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--output', type=Path)
    p.add_argument('--samples', type=int, default=20000)
    p.add_argument('--seed', type=int, default=20261102)
    p.add_argument('--resume', action='store_true')
    a = p.parse_args()
    if a.mode == 'prepare':
        prepare(a.source)
    else:
        assert a.output and 3 <= a.samples <= 20000
        run_abc(a)


if __name__ == '__main__':
    main()
