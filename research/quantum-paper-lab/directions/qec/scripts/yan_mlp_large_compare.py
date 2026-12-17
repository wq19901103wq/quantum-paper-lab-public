"""Yan et al. Fig. 3a, leftmost Large MLP diamond. Only compare completed runs."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
from statistics import mean

import yan_large_compare as cnn
from yan_large_compare import SEEDS, evaluate_history, read, validate_counts

HERE = cnn.HERE.with_name('yan-mlp-large-d3-100k-20261217')
SIG = read(cnn.HERE/'signature.json')
Y = dict(mean=118.207188, min=120.540824, max=120.540824-.37422*17.708197, MWPM=120.860782)
CONFIG = dict(architecture=dict(hidden_dim=1024, num_blocks=6, ratio=1., dropout=.1),
              parameters=12648449, train=dict(SIG['train'], weight_decay=.0001))


def percentage(y):
    return 1.4*(2/1.4)**((166.108845-y)/(166.108845-71.366819))


def compare(metric, local):
    y = Y[metric]
    paper = percentage(y)
    tolerance = None
    if metric in ('mean', 'MWPM'):
        tolerance = percentage(y-.5) - paper + 3*math.sqrt(2*paper*(100-paper)/50000)
    delta = local - paper
    return dict(metric=metric, paper_pct=paper, local_pct=local, delta_pp=delta,
                tolerance_pp=tolerance, within=None if tolerance is None else abs(delta) <= tolerance)


def check_signature(sig):
    expected = dict(models=['mlp'], seeds=SEEDS, distance=3, ratio=1.,
                    train_shots=100000, test_shots=50000, data_seed=20261102,
                    batch_size=16384, microbatch=512, eval_batch=1024,
                    epochs=100, max_epochs=150, threads=1, source_commit=SIG['source'],
                    runner_sha256=SIG['files']['run_author_neural.py'],
                    source_hashes={k: SIG['files'][k] for k in
                                   ('__init__.py', 'compression.py', 'data.py', 'models.py', 'train.py')})
    if {k: v for k, v in sig.items() if k != 'source'} != expected:
        raise ValueError('unexpected source or Large MLP settings')


def evaluate(rows, seed, complete=True):
    # The trainer logs the last learning rate, after four updates per epoch.
    history = []
    for i, r in enumerate(rows, 1):
        step = i*4-1
        lr = (.0005*(step+1)/20 if step < 20 else
              1e-6+.000499*(1+math.cos(math.pi*min(1, (step-20)/300)))/2)
        if (r['model'] != 'mlp' or not math.isclose(r['lr'], lr, rel_tol=1e-12)
                or not all(math.isfinite(r[k]) and r[k] >= 0 for k in ('selection_loss', 'train_loss'))):
            raise ValueError('bad training history or learning rate')
        count = r['selection_ler']*50000
        if not math.isfinite(count) or abs(count-round(count)) > 1e-8:
            raise ValueError('selection errors must be integral')
        history.append(dict(r, step=step+1, errors=round(count)))
    return evaluate_history(history, seed, complete)


def check_raw(folder, records, source):
    """Recompute predictions from the selected weights, labels and the shared circuit."""
    import numpy as np
    import pymatching
    import sys
    import torch
    from run_author_neural import comparison

    def digest(content):
        return hashlib.sha256(content).hexdigest()

    for name, h in read(folder/'run.json')['signature']['source_hashes'].items():
        if digest((source/'qec_decoder'/name).read_bytes()) != h:
            raise ValueError('changed author code')
    sys.path.insert(0, str(source.resolve()))
    import qec_decoder as author
    torch.set_num_threads(1)
    dem = author.make_surface_code_circuit(3, 3, .005).detector_error_model(decompose_errors=True)
    matcher = pymatching.Matching.from_detector_error_model(dem)
    datasets = {}
    for split, ref in SIG['data'].items():
        with np.load(folder/(split+'.npz')) as f:
            x, labels = f['X'], f['Y']
        n = ref['shots']
        if (x.shape != (n, 24) or labels.shape != (n, 1)
                or digest(x.tobytes()+labels.tobytes()) != ref['xy_sha256']):
            raise ValueError('data differ from the CNN experiment')
        if split != 'train':
            datasets[split] = (torch.as_tensor(x, dtype=torch.float32), labels, matcher.decode_batch(x))
    for r in records:
        job = folder/f"mlp-seed{r['seed']}"
        state = torch.load(job/'checkpoint.pt', map_location='cpu', weights_only=True)
        if (state['history'] != read(job/'history.json') or state['step'] != 4*r['epochs']
                or state['best_epoch'] != r['best_epoch'] or read(job/'metrics.json') != r):
            raise ValueError('checkpoint differs from log')
        del state
        model = author.MLPDecoder(24, ratio=1)
        model.load_state_dict(torch.load(job/'best.pt', map_location='cpu', weights_only=True))
        model.eval()
        for split, (x, labels, mwpm) in datasets.items():
            with torch.inference_mode():
                logits = torch.cat([model(batch) for batch in x.split(1024)]).numpy()
            if logits.shape != labels.shape or not np.isfinite(logits).all():
                raise ValueError('invalid outputs')
            neural = (logits > 0).astype(np.uint8)
            with np.load(job/(split+'-predictions.npz')) as pred:
                if not all(np.array_equal(pred[k], v) for k, v in
                           [('neural', neural), ('mwpm', mwpm), ('Y', labels)]):
                    raise ValueError('different predictions or labels')
            if comparison(neural, mwpm, labels) != r['sets'][split]:
                raise ValueError('counts differ from predictions')


def summarize(folder, source=None):
    if source is not None:
        run = read(folder/'run.json')
        if run['status'] != 'passed' or run.get('exit_code') != 0:
            raise ValueError('training incomplete')
        sig = run['signature']
    else:
        sig = read(folder/'signature.json')
    check_signature(sig)
    records = read(folder/'records.json')
    if [r['seed'] for r in records] != SEEDS:
        raise ValueError('need all three independent initializations')
    for r in records:
        job = folder/f"mlp-seed{r['seed']}"
        if (r['model'] != 'mlp' or read(job/'config.json') != CONFIG
                or r['parameters'] != CONFIG['parameters']):
            raise ValueError('wrong architecture or training budget')
        rows = read(job/'history.json')
        best, n = evaluate(rows, r['seed'])
        if (best, n, len(rows)) != (r['best_epoch'], r['sets']['selection']['errors'], r['epochs']):
            raise ValueError('incorrect checkpoint')
        for split in ('selection', 'final'):
            validate_counts(r['sets'][split], SIG['data'][split]['mwpm_errors'])
    if source is not None:
        check_raw(folder, records, source)
    primary = [100*r['sets']['selection']['ler'] for r in records]
    results = [compare(k, fn(primary)) for k, fn in [('mean', mean), ('min', min), ('max', max)]]
    results.append(compare('MWPM', 100*records[0]['sets']['selection']['mwpm_ler']))
    return dict(paper_reproduced=False, figure='3a, d=3, 100k training shots, Large MLP',
                comparisons=results, compatible=results[0]['within'] and results[-1]['within'],
                independent_test_mean_pct=mean(100*r['sets']['final']['ler'] for r in records),
                independent_mwpm_pct=100*records[0]['sets']['final']['mwpm_ler'], records=records)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, default=HERE)
    parser.add_argument('--source', type=Path, help='author source for a full audit of raw training output')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = summarize(args.data, args.source)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')
    with args.output.with_name('comparison.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(result['comparisons'][0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(result['comparisons'])
