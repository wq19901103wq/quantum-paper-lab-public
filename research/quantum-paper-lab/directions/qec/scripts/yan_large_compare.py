"""Compare Yan Fig. 3a only after all three Large training runs have stopped."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import statistics

HERE = Path(__file__).resolve().parents[1]/'results/yan-large-d3-100k-20261217'
SEEDS = [17, 29, 43]
# Published p. 7, d=3, leftmost blue square. The y axis is logarithmic.
Y = {'mean': 92.842182, 'min': 99.944, 'max': 99.944-.37422*40.685637, 'MWPM': 120.861}


def read(path):
    return json.loads(path.read_text())


def percentage(y):
    return 1.4*(2/1.4)**((166.108845-y)/(166.108845-71.367))


def compare(metric, local):
    y = Y[metric]
    paper = percentage(y)
    delta = local - paper
    width = percentage(y-.5) - paper
    # Descriptive two-sample spread, with no factor of three for shared shots.
    tolerance = (width + 3 * math.sqrt(2*paper*(100-paper)/50000)
                 if metric in ('mean', 'MWPM') else None)
    return dict(metric=metric, paper_pct=paper, local_pct=local, delta_pp=delta,
                tolerance_pp=tolerance, within=abs(delta) <= tolerance if tolerance else None)


def check_signature(sig):
    expected = read(HERE/'signature.json')
    for key in ('source', 'train', 'architecture', 'fc_dropout', 'parameters', 'seeds', 'data', 'files'):
        if sig[key] != expected[key]:
            raise ValueError('unexpected '+key)
    if sig['train']['ratio'] != 1 or sig['parameters'] != 513553 or sig['seeds'] != SEEDS:
        raise ValueError('expected the Large d=3 grid point')


def evaluate_history(rows, seed, complete=True):
    if not rows or len(rows) > 150:
        raise ValueError('missing or excessive epochs')
    best_epoch, errors = 0, 50001
    for epoch, row in enumerate(rows, 1):
        if (row['seed'], row['epoch'], row['step']) != (seed, epoch, epoch*4):
            raise ValueError('incorrect training order')
        n = row['errors']
        if type(n) is not int or not 0 <= n <= 50000:
            raise ValueError('bad error count')
        # At 50,000 shots a one-error improvement exceeds min_delta=1e-5.
        if n < errors:
            best_epoch, errors = epoch, n
        patience = epoch - best_epoch
        if (row['best_epoch'], row['patience']) != (best_epoch, patience):
            raise ValueError('incorrect epoch selection')
        stop = epoch == 150 or (epoch >= 100 and patience >= 10)
        if stop and epoch < len(rows):
            raise ValueError('continued past stopping point')
    if complete and not stop:
        raise ValueError('training incomplete')
    return best_epoch, errors


def validate_counts(row, baseline):
    a, b, c = (row['paired_'+s] for s in ('neural_only_wrong', 'mwpm_only_wrong', 'both_wrong'))
    if (any(type(x) is not int or x < 0 for x in (a, b, c)) or a+b+c > 50000
            or row['shots'] != 50000 or row['errors'] != a+c or row['mwpm_errors'] != b+c
            or b+c != baseline or row['ler'] != (a+c)/50000 or row['mwpm_ler'] != (b+c)/50000):
        raise ValueError('inconsistent paired predictions')


def check_raw(folder, records):
    """Audit the actual archived binary predictions before exporting small JSON totals."""
    import numpy as np
    from run_author_neural import comparison
    fingerprints = {}
    for r in records:
        for split in ('selection', 'final'):
            path = folder/f"cnn-seed{r['seed']}"/(split+'.npz')
            with np.load(path) as pred:
                neural, mwpm, labels = (pred[s] for s in ('neural', 'mwpm', 'Y'))
            if any(x.shape != (50000, 1) or not np.isin(x, [0, 1]).all()
                   for x in (neural, mwpm, labels)):
                raise ValueError('bad prediction array')
            h = hashlib.sha256(mwpm.tobytes()+labels.tobytes()).hexdigest()
            if h != fingerprints.setdefault(split, h) or comparison(neural, mwpm, labels) != r['sets'][split]:
                raise ValueError('different test set or incorrect totals')
    if fingerprints['selection'] == fingerprints['final']:
        raise ValueError('repeated sample')


def summarize(folder, raw=False):
    sig = read(folder/'signature.json')
    check_signature(sig)
    records = read(folder/'records.json')
    if [r['seed'] for r in records] != SEEDS:
        raise ValueError('need all three independent initializations')
    for r in records:
        seed = r['seed']
        history = read(folder/f'cnn-seed{seed}'/'history.json')
        best, errors = evaluate_history(history, seed)
        if (len(history) != r['epochs'] or best != r['best_epoch']
                or errors != r['sets']['selection']['errors']):
            raise ValueError('incorrect checkpoint')
        for split in ('selection', 'final'):
            validate_counts(r['sets'][split], sig['data'][split]['mwpm_errors'])
    if raw:
        check_raw(folder, records)
    lers = [100*r['sets']['selection']['ler'] for r in records]
    results = [compare(metric, fn(lers)) for metric, fn in
               (('mean', statistics.mean), ('min', min), ('max', max))]
    results.append(compare('MWPM', 100*records[0]['sets']['selection']['mwpm_ler']))
    return dict(paper_reproduced=False, figure='3a, d=3, 100k training shots, Large CNN',
                comparisons=results, compatible=results[0]['within'] and results[-1]['within'],
                independent_test_mean_pct=statistics.mean(100*r['sets']['final']['ler'] for r in records),
                independent_mwpm_pct=100*records[0]['sets']['final']['mwpm_ler'], records=records)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--data', type=Path, default=HERE)
    ap.add_argument('--check-raw', action='store_true')
    ap.add_argument('--output', required=True, type=Path)
    args = ap.parse_args()
    result = summarize(args.data, args.check_raw)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')
    with args.output.with_name('comparison.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(result['comparisons'][0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(result['comparisons'])


if __name__ == '__main__':
    main()
