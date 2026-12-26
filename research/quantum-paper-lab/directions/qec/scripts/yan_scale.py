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

import yan_mlp_d5 as d5
from yan_mlp_large_compare import CONFIG, SIG, Y, SEEDS, percentage, read, validate_counts

HERE = Path(__file__).resolve().parents[1]/'results/yan-mlp-scale-20261226'
AXES = {100000: Y, 500000: dict(mean=150.629593, min=154.59857, max=148.49167, MWPM=Y['MWPM'])}
D5_HERE = HERE.with_name('yan-mlp-scale-d5-20261227')
D5_AXES = {100000: d5.Y, 500000: dict(mean=74.206026+.37422*130.764253, min=125.059156,
                                    max=125.059156-.37422*9.051577, MWPM=d5.Y['MWPM'])}
D5_LARGE = dict(seed=20261102, shots=500000,
                xy_sha256='ba12a5507eec88574c9577870a35fa767fafd68306f12a056743b0d952738498')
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


def above_matching(paired):
    return (paired['500k_minus_100k']['error_count_delta'] < 0
            < paired['500k_minus_mwpm']['error_count_delta'])


def compare(size, actual, mwpm, distance=3):
    axis, pct = (D5_AXES, d5.percentage) if distance == 5 else (AXES, percentage)
    rows = []
    for key, value in [('mean', mean(actual)), ('min', min(actual)), ('max', max(actual)), ('MWPM', mwpm)]:
        y = axis[size][key]
        q = pct(y)
        tolerance = None
        if key in ('mean', 'MWPM'):
            tolerance = pct(y-.5)-q + 3*math.sqrt(2*q*(100-q)/50000)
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
    d = sig['train']['d']
    c = q.make_surface_code_circuit(d, d, .005)
    matcher = pymatching.Matching.from_detector_error_model(c.detector_error_model(decompose_errors=True))
    data = {}
    for name, ref in sig['data'].items():
        x, y = c.compile_detector_sampler(seed=ref['seed']).sample(ref['shots'], separate_observables=True)
        if hashlib.sha256(x.tobytes()+y.tobytes()).hexdigest() != ref['xy_sha256']:
            raise ValueError('raw samples differ')
        if name != 'train':
            data[name] = (torch.tensor(x).float(), torch.tensor(y).float()), matcher.decode_batch(x)
    model = q.MLPDecoder(c.num_detectors, ratio=1.).to(sig['device'])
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


def summarize(root, source=None, distance=3):
    from run_author_neural import comparison
    if distance not in (3, 5):
        raise ValueError('unknown distance')
    config, reference = (CONFIG, SIG['data']) if distance == 3 else (d5.CONFIG, d5.DATA)
    large_train = (read(HERE.parent/'yan-lookup-20261226/metrics.json')['data']['train500000']
                   if distance == 3 else D5_LARGE)
    sigs, rows, runs, common = {}, [], [], {}
    wrong = {name: {} for name in SPLITS}
    for size in (100000, 500000):
        folder = root/str(size)
        sig = sigs[size] = read(folder/'signature.json')
        if (sig['source'] != SIG['source'] or sig['seeds'] != SEEDS
                or sig['train'] != dict(config['train'], train_size=size)
                or sig['parameters'] != config['parameters'] or sig['architecture'] != config['architecture']
                or any(sig['data'][k] != reference[k] for k in SPLITS)
                or sig['data']['train'] != (reference['train'] if size == 100000 else large_train)):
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
                validate_counts(counts, reference[split]['mwpm_errors'])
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
                            float(100*wrong['selection']['mwpm'].mean()), distance))
    if any(sigs[100000][k] != sigs[500000][k] for k in ('device', 'versions', 'files')):
        raise ValueError('different device or implementation')
    paired = {name: differences(err) for name, err in wrong.items()}
    result = dict(paper_reproduced=False, runs=runs, comparison=rows, paired=paired,
                  crossover={name: crossover(d) for name, d in paired.items()})
    if distance == 5:
        # Compare with the same device and training budget at d=3, not its earlier CPU run.
        prev = read(HERE/'100000/signature.json')
        if any(prev[k] != sigs[100000][k] for k in ('device', 'versions')):
            raise ValueError('different platform for distance comparison')
        smaller = summarize(HERE)
        result['above_matching'] = {name: above_matching(d) for name, d in paired.items()}
        result['distance_pattern'] = {k: smaller['crossover'][k] and result['above_matching'][k]
                                      for k in SPLITS}
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--distance', type=int, choices=[3, 5], default=3)
    parser.add_argument('--data', type=Path)
    parser.add_argument('--source', type=Path, help='Also audit the full original checkpoints')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    result = summarize(args.data or (D5_HERE if args.distance == 5 else HERE), args.source, args.distance)
    args.out.mkdir(exist_ok=True, parents=True)
    (args.out/'metrics.json').write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False)+'\n')
    with (args.out/'comparison.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=result['comparison'][0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(result['comparison'])
    print('crossover', result['crossover'])
    if args.distance == 5:
        print('distance pattern', result['distance_pattern'])
