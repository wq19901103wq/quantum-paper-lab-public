"""Score the saved fits, time warmed-up single-thread decoders, compare with Tables 3/7/9/10 and Figs. 7/8."""

import argparse
import csv
import json
import subprocess
import sys
from pathlib import Path
from statistics import mean, stdev
from time import perf_counter_ns

import numpy as np
import torch
from repetition_neural import MAIN, fingerprint, jobs, matcher, network, sample, split

REF = Path(__file__).resolve().parents[1] / 'references/repetition-neural.csv'


@torch.inference_mode()
def latency(work, d, run, paired=False):
    x, y = sample(d, 0.05, 5000, run['stim_seed'])
    _, _, test = split(y, run['split_seed'])
    x, y = x[test], y[test]
    assert fingerprint(x, y) == run['test_sha256']
    mt = matcher(d, 0.05)
    result = {}
    for name in (*MAIN, 'MWPM'):
        if name == 'MWPM':
            batch, single, inputs = mt.decode_batch, mt.decode, x
        else:
            net = network(name, d)
            net.load_state_dict(
                torch.load(work / f'd{d}-{name}.pt', map_location='cpu', weights_only=True)
            )
            net.eval()
            cut = run['fit'][name]['threshold']

            def infer(t):
                return net(t).sigmoid() > cut

            batch = single = infer
            inputs = torch.from_numpy(x).float()
        if paired:
            # Diagnostic only. Keep Table 10's five repeats separate.
            assert name == 'MLP' and d == 5
            methods = {'MLP': (batch, inputs), 'MWPM': (mt.decode_batch, x)}
            for fn, arg in methods.values():
                fn(arg)
            for i in range(200):
                for method in (('MLP', 'MWPM') if i % 2 == 0 else ('MWPM', 'MLP')):
                    fn, arg = methods[method]
                    start = perf_counter_ns()
                    fn(arg)
                    elapsed = perf_counter_ns() - start
                    result.setdefault(method, []).append(elapsed / 1000 / len(x))
            return result
        separate = list(inputs) if name == 'MWPM' else list(inputs.split(1))
        pred = np.asarray(batch(inputs)).reshape(-1)
        assert np.count_nonzero(pred != y) == run['scores'][name]['errors']
        check = [int(single(v).item()) for v in separate]
        assert np.array_equal(pred, check)
        values = dict(batch_us=[], single_us=[])
        for _ in range(5):
            start = perf_counter_ns()
            batch(inputs)
            mid = perf_counter_ns()
            for item in separate:
                single(item)
            end = perf_counter_ns()
            values['batch_us'].append((mid - start) / 1000 / len(x))
            values['single_us'].append((end - mid) / 1000 / len(x))
        result[name] = values
    return result


def compare(records, times):
    for ref in csv.DictReader(REF.read_text().splitlines()):
        src, x, name, field = (ref[k] for k in ('source', 'setting', 'model', 'metric'))
        for fraction in ([80, 64] if src == 'F7' else [None]):
            if src == 'T10':
                values = times[x][name][field]
            else:
                if src == 'F8':
                    rows = [
                        test for r in records for test in r.get('drift', []) if test['p'] == float(x)
                    ]
                elif src == 'F7':
                    rows = [r for r in records if r['family'] == f'scale{fraction}' and r['n'] == int(x)]
                else:
                    family = 'low' if src == 'T3' else 'distance'
                    rows = [r for r in records if r['family'] == family and r['d'] == int(x)]
                values = [r['scores'][name][field] for r in rows]
            assert len(values) == (3 if src in ('F7', 'F8') else 5)
            yield dict(
                **ref,
                fit_percent=fraction or '',
                replicates=len(values),
                observed=round(mean(values), 8),
                sd=round(stdev(values), 8),
                delta=round(mean(values) - float(ref['paper']), 8),
            )


def collect(work):
    records = []
    for family, d, n, i, _ in jobs(work):
        row = json.loads((work / f'{family}-d{d}-n{n}-s{i}.json').read_text())
        assert (row['family'], row['d'], row['n'], row['seed']) == (family, d, n, i)
        records.append(row)
    times = {
        str(r['d']): latency(work, r['d'], r)
        for r in records
        if r['family'] == 'distance' and r['seed'] == 0 and r['d'] in (5, 11)
    }
    return dict(runs=records, timing=times)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    flags = parser.add_mutually_exclusive_group()
    flags.add_argument(
        '--work', type=Path, help='completed training workspace, including timing weights'
    )
    flags.add_argument(
        '--archive', type=Path, help='recompute comparisons from recorded results without timing'
    )
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    if args.archive and args.output.name != 'comparison.csv':
        parser.error('--archive regenerates only comparison.csv, set --output accordingly')
    if not args.archive and args.output.name == 'comparison.csv':
        parser.error('Use a separate output name for metrics JSON')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    if not args.work and not args.archive:
        args.work = args.output.parent / 'fits'
        trainer = Path(__file__).with_name('repetition_neural.py')
        subprocess.run(
            [sys.executable, '-B', str(trainer), '--work', str(args.work), '--workers', '6'], check=True
        )
    data = collect(args.work) if args.work else json.loads(args.archive.read_text())
    rows = list(compare(data['runs'], data['timing']))
    if args.work:
        args.output.write_text(json.dumps(data, indent=1, allow_nan=False) + '\n')
        probe = next(
            r for r in data['runs'] if r['family'] == 'distance' and r['d'] == 5 and r['seed'] == 0
        )
        paired = latency(args.work, 5, probe, paired=True)
        (args.output.parent / 'd5_batch.json').write_text(json.dumps(paired, indent=1) + '\n')
    with (args.output.parent / 'comparison.csv').open('w') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    print(len(data['runs']), 'seed groups,', len(rows), 'comparisons')
