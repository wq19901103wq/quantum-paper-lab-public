"""Yan et al. Fig. 3a, Large MLP at d=5 with 100k training shots."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
from statistics import mean

import yan_large_compare as cnn
from yan_large_compare import SEEDS, read, validate_counts
from yan_mlp_large_compare import evaluate

HERE = cnn.HERE.with_name('yan-mlp-large-d5-100k-20261217')
BASE = read(cnn.HERE/'signature.json')
DATA = {
    'train': dict(seed=20261102, shots=100000, xy_sha256='23c5bbbf328e317392f66869820850b9dad1caa2cd41e94c18e5a63232dbeb86'),
    'selection': dict(seed=20261103, shots=50000, xy_sha256='35499ace3e267c2c29b552a4b8ee34b479dfbdb4b0fd97ab1437d089fe34477e', mwpm_errors=679),
    'final': dict(seed=20261104, shots=50000, xy_sha256='8e7b2d12208655e1915bc49c1baa3b425351a9311cff2aedbda8857f420270ee', mwpm_errors=734),
}
Y = dict(mean=74.206026, min=75.839496, max=75.839496-.37422*8.934324, MWPM=151.765741)
CONFIG = dict(architecture=dict(hidden_dim=1024, num_blocks=6, ratio=1., dropout=.1),
              parameters=12746753, train=dict(BASE['train'], d=5, r=5, weight_decay=.0001))


def percentage(y):
    return 8.0**((166.108845-y)/(166.108845-71.366819))


def compare(metric, local):
    y = Y[metric]
    paper = percentage(y)
    tolerance = None
    if metric in ('mean', 'MWPM'):
        tolerance = percentage(y-.5)-paper + 3*math.sqrt(2*paper*(100-paper)/50000)
    delta = local-paper
    return dict(metric=metric, paper_pct=paper, local_pct=local, delta_pp=delta,
                tolerance_pp=tolerance, within=None if tolerance is None else abs(delta) <= tolerance)


def check_signature(sig):
    expected = dict(models=['mlp'], seeds=SEEDS, distance=5, ratio=1., train_shots=100000,
                    test_shots=50000, data_seed=20261102, batch_size=16384, microbatch=512,
                    eval_batch=1024, epochs=100, max_epochs=150, threads=1,
                    source_commit=BASE['source'], runner_sha256=BASE['files']['run_author_neural.py'],
                    source_hashes={k: BASE['files'][k] for k in ('__init__.py', 'compression.py', 'data.py', 'models.py', 'train.py')})
    if {k: v for k, v in sig.items() if k != 'source'} != expected:
        raise ValueError('unexpected source or Large MLP settings')


def check_raw(folder, records, source):
    """Rebuild d=5 predictions from weights and the fixed author source/data."""
    import numpy as np
    import pymatching
    import sys
    import torch
    from run_author_neural import comparison

    digest = lambda content: hashlib.sha256(content).hexdigest()
    for name, h in {k: BASE['files'][k] for k in ('__init__.py', 'compression.py', 'data.py', 'models.py', 'train.py')}.items():
        if digest((source/'qec_decoder'/name).read_bytes()) != h:
            raise ValueError('changed author code')
    sys.path.insert(0, str(source.resolve()))
    import qec_decoder as author
    torch.set_num_threads(1)
    dem = author.make_surface_code_circuit(5, 5, .005).detector_error_model(decompose_errors=True)
    matcher = pymatching.Matching.from_detector_error_model(dem)
    datasets = {}
    for split, ref in DATA.items():
        with np.load(folder/(split+'.npz')) as f:
            x, labels = f['X'], f['Y']
        if (x.shape != (ref['shots'], 120) or labels.shape != (ref['shots'], 1)
                or digest(x.tobytes()+labels.tobytes()) != ref['xy_sha256']):
            raise ValueError('data differ from the fixed d=5 samples')
        if split != 'train':
            datasets[split] = (torch.as_tensor(x, dtype=torch.float32), labels, matcher.decode_batch(x))
    for r in records:
        job = folder/f"mlp-seed{r['seed']}"
        state = torch.load(job/'checkpoint.pt', map_location='cpu', weights_only=True)
        if (state['history'] != read(job/'history.json') or state['step'] != 4*r['epochs']
                or state['best_epoch'] != r['best_epoch'] or read(job/'metrics.json') != r):
            raise ValueError('checkpoint differs from log')
        del state
        model = author.MLPDecoder(120, ratio=1)
        model.load_state_dict(torch.load(job/'best.pt', map_location='cpu', weights_only=True))
        model.eval()
        for split, (x, labels, mwpm) in datasets.items():
            with torch.inference_mode():
                logits = torch.cat([model(batch) for batch in x.split(1024)]).numpy()
            if logits.shape != labels.shape or not np.isfinite(logits).all():
                raise ValueError('invalid outputs')
            neural = (logits > 0).astype(np.uint8)
            with np.load(job/(split+'-predictions.npz')) as pred:
                if not all(np.array_equal(pred[k], v) for k, v in [('neural', neural), ('mwpm', mwpm), ('Y', labels)]):
                    raise ValueError('different predictions or labels')
            if comparison(neural, mwpm, labels) != r['sets'][split]:
                raise ValueError('counts differ from predictions')


def summarize(folder, source=None):
    if source is not None:
        run = read(folder/'run.json')
        if run.get('status') != 'passed' or run.get('exit_code') != 0:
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
        if r['model'] != 'mlp' or read(job/'config.json') != CONFIG or r['parameters'] != CONFIG['parameters']:
            raise ValueError('wrong architecture or training budget')
        rows = read(job/'history.json')
        best, n = evaluate(rows, r['seed'])
        if (best, n, len(rows)) != (r['best_epoch'], r['sets']['selection']['errors'], r['epochs']):
            raise ValueError('incorrect checkpoint')
        for split in ('selection', 'final'):
            validate_counts(r['sets'][split], DATA[split]['mwpm_errors'])
    if source is not None:
        check_raw(folder, records, source)
    lers = [100*r['sets']['selection']['ler'] for r in records]
    results = [compare(k, fn(lers)) for k, fn in [('mean', mean), ('min', min), ('max', max)]]
    results.append(compare('MWPM', 100*records[0]['sets']['selection']['mwpm_ler']))
    return dict(paper_reproduced=False, figure='3a, d=5, 100k training shots, Large MLP',
                comparisons=results, compatible=results[0]['within'] and results[-1]['within'],
                independent_test_mean_pct=mean(100*r['sets']['final']['ler'] for r in records),
                independent_mwpm_pct=100*records[0]['sets']['final']['mwpm_ler'], records=records)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, default=HERE)
    parser.add_argument('--source', type=Path, help='author source for raw weights, data and prediction audit')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = summarize(args.data, args.source)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')
    with args.output.with_name('comparison.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(result['comparisons'][0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(result['comparisons'])
