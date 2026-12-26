"""Yan Fig. 3a. Compare both training sizes, keeping selection and final tests separate."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
from statistics import mean
import sys

import numpy as np

from yan_mlp_large_compare import CONFIG, SIG, Y, SEEDS, percentage, read, validate_counts

HERE = Path(__file__).resolve().parents[1]/'results/yan-mlp-scale-20261226'
AXES = {100000: Y, 500000: dict(mean=150.629593, min=154.59857, max=148.49167, MWPM=Y['MWPM'])}
SPLITS = ('selection', 'final')


def selected(history, size, seed):
    updates = math.ceil(size / 32768)
    best, errors = 0, 50001
    for i, row in enumerate(history, 1):
        step = i*updates - 1
        warm = 5*updates
        lr = (.0005*(step+1)/warm if step < warm else
              .000001+.000499*(1+math.cos(math.pi*min(1., (step-warm)/(75*updates))))/2)
        if ((row['shots'], row['seed'], row['step'], row['epoch']) != (size, seed, step+1, i)
                or not math.isclose(lr, row['lr'], rel_tol=1e-12)
                or not all(math.isfinite(row[k]) for k in ('loss', 'selection_loss'))
                or type(row['errors']) is not int or not 0 <= row['errors'] <= 50000):
            raise ValueError('training schedule or counts changed')
        if row['errors'] < errors:
            best, errors = i, row['errors']
        if (row['best_epoch'], row['patience']) != (best, i-best):
            raise ValueError('wrong epoch selection')
        if i == 150 or (i >= 100 and i-best >= 10):
            if i != len(history):
                raise ValueError('continued after stopping')
            return best, errors
    raise ValueError('training incomplete')


def differences(errors):
    """Per-shot mean over fixed seeds, then pair methods on the same 50,000 shots."""
    # Repeat the common baseline for the count comparison, never for the sample size.
    pooled = {size: wrong.sum(axis=0, dtype=np.int64) for size, wrong in errors.items()}
    pooled['mwpm'] *= len(SEEDS)
    paired = {}
    for name, a, b in [('100k_minus_mwpm', 100000, 'mwpm'), ('500k_minus_mwpm', 500000, 'mwpm'),
                       ('500k_minus_100k', 500000, 100000)]:
        delta = pooled[a] - pooled[b]
        count = int(delta.sum())
        histogram = np.bincount(delta+3, minlength=7)
        paired[name] = dict(error_count_delta=count, delta_pp=100*count/(len(SEEDS)*len(delta)),
                            counts_minus3_to_3=histogram.tolist(),
                            sample_se_pp=float(100*delta.std(ddof=1)/(len(SEEDS)*math.sqrt(len(delta)))))
    return paired


def crossover(paired):
    return (paired['500k_minus_mwpm']['error_count_delta'] < 0
            < paired['100k_minus_mwpm']['error_count_delta'])


def compare(size, actual, mwpm):
    rows = []
    for key, value in [('mean', mean(actual)), ('min', min(actual)), ('max', max(actual)), ('MWPM', mwpm)]:
        y = AXES[size][key]
        q = percentage(y)
        tolerance = None
        if key in ('mean', 'MWPM'):
            tolerance = percentage(y-.5)-q + 3*math.sqrt(2*q*(100-q)/50000)
        rows.append(dict(shots=size, metric=key, paper_pct=q, local_pct=value, delta_pp=value-q,
                         tolerance_pp=tolerance, within=abs(value-q) <= tolerance if tolerance else None))
    return rows


def replay(source, folder, size, sig):
    """Verify the actual best weights and all saved predictions on the training device."""
    import pymatching
    import torch
    from train_yan_scale import batches, runner, large
    sys.path.insert(0, str(source.resolve()))
    import qec_decoder as q
    for k, digest in sig['files'].items():
        path = (source/'qec_decoder'/k if k not in ('run_author_neural.py', 'train_yan_large.py',
                                                     'train_yan_scale.py') else Path(__file__).with_name(k))
        if large.sha(path) != digest:
            raise ValueError('source changed: '+k)
    c = q.make_surface_code_circuit(3, 3, .005)
    matcher = pymatching.Matching.from_detector_error_model(c.detector_error_model(decompose_errors=True))
    data = {}
    for name, ref in sig['data'].items():
        x, y = c.compile_detector_sampler(seed=ref['seed']).sample(ref['shots'], separate_observables=True)
        if hashlib.sha256(x.tobytes()+y.tobytes()).hexdigest() != ref['xy_sha256']:
            raise ValueError('raw samples differ')
        if name != 'train':
            data[name] = (torch.tensor(x).float(), torch.tensor(y).float()), matcher.decode_batch(x)
    model = q.MLPDecoder(24, ratio=1.).to(sig['device'])
    for seed in SEEDS:
        job = folder/f'mlp-seed{seed}'
        state = torch.load(job/'checkpoint.pt', map_location='cpu', weights_only=True)
        history = read(job/'history.json')
        if (history != state['history'] or state['step'] != history[-1]['step']
                or selected(history, size, seed) != (state['best']['epoch'], state['best']['errors'])):
            raise ValueError('checkpoint does not match training history')
        model.load_state_dict(state['best']['weights'])
        for name, (pair, mwpm) in data.items():
            pred, _ = runner.predict(model, batches(pair, 16384, sig['device']))
            with np.load(job/(name+'.npz')) as f:
                if not all(np.array_equal(f[k], v) for k, v in
                           [('Y', pair[1].numpy()), ('mwpm', mwpm), ('neural', pred)]):
                    raise ValueError('best weights, labels or baseline differ')


def summarize(root, source=None):
    from run_author_neural import comparison
    sigs, rows, runs, common = {}, [], [], {}
    wrong = {name: {} for name in SPLITS}
    for size in AXES:
        folder = root/str(size)
        sig = sigs[size] = read(folder/'signature.json')
        if (sig['source'] != SIG['source'] or sig['seeds'] != SEEDS
                or sig['train'] != dict(CONFIG['train'], train_size=size)
                or sig['parameters'] != CONFIG['parameters'] or sig['architecture'] != CONFIG['architecture']
                or any(sig['data'][k] != SIG['data'][k] for k in SPLITS)
                or (sig['data']['train']['seed'], sig['data']['train']['shots']) != (20261102, size)):
            raise ValueError('different data, architecture or budget')
        if source:
            replay(source, folder, size, sig)
        for name in SPLITS:
            wrong[name][size] = []
        for seed in SEEDS:
            job = folder/f'mlp-seed{seed}'
            history, rec = read(job/'history.json'), read(job/'metrics.json')
            epoch, errors = selected(history, size, seed)
            if ((rec['seed'], rec['epochs'], rec['best_epoch'], rec['sets']['selection']['errors'])
                    != (seed, len(history), epoch, errors)):
                raise ValueError('wrong selection')
            for split in SPLITS:
                counts = rec['sets'][split]
                validate_counts(counts, SIG['data'][split]['mwpm_errors'])
                with np.load(job/(split+'.npz')) as f:
                    y, pred, base = f['Y'], f['neural'], f['mwpm']
                if (any(a.shape != (50000, 1) or not np.isin(a, [0, 1]).all() for a in (y, pred, base))
                        or counts != comparison(pred, base, y)):
                    raise ValueError('predictions differ from saved counts')
                if common.setdefault(split, (y.tobytes(), base.tobytes())) != (y.tobytes(), base.tobytes()):
                    raise ValueError('unpaired samples')
                wrong[split][size].append((pred != y).ravel())
                wrong[split]['mwpm'] = (base != y).T
            runs.append(dict(shots=size, seed=seed, epochs=len(history), best_epoch=epoch,
                             **{name+'_pct': 100*rec['sets'][name]['ler'] for name in SPLITS}))
        for name in SPLITS:
            wrong[name][size] = np.stack(wrong[name][size])
        rows.extend(compare(size, [r['selection_pct'] for r in runs if r['shots']==size],
                            float(100*wrong['selection']['mwpm'].mean())))
    if any(sigs[100000][k] != sigs[500000][k] for k in ('device', 'versions', 'files')):
        raise ValueError('different device or implementation')
    lookup = read(HERE.parent/'yan-lookup-20261226/metrics.json')['data']
    if any(sigs[s]['data']['train'] != lookup[k] for s, k in [(100000,'train'), (500000,'train500000')]):
        raise ValueError('wrong training samples')
    paired = {name: differences(err) for name, err in wrong.items()}
    return dict(paper_reproduced=False, runs=runs, comparison=rows, paired=paired,
                crossover={name: crossover(d) for name, d in paired.items()})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, default=HERE)
    parser.add_argument('--source', type=Path, help='Also audit the full original checkpoints')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    result = summarize(args.data, args.source)
    args.out.mkdir(exist_ok=True, parents=True)
    (args.out/'metrics.json').write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False)+'\n')
    with (args.out/'comparison.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=result['comparison'][0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(result['comparison'])
    print(result['crossover'])
