"""On fixed detector inputs, split the LER change by membership in BOTH training sets."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from yan_lookup import circuit, distribution, events, pack
from yan_scale import D5_HERE, HERE, SEEDS, SPLITS, read, summarize

SIZES = (100000, 500000)
GROUPS = ('neither', 'only_100k', 'only_500k', 'both')


def samples(c, ref):
    x, y = c.compile_detector_sampler(seed=ref['seed']).sample(ref['shots'], separate_observables=True)
    if hashlib.sha256(x.tobytes() + y.tobytes()).hexdigest() != ref['xy_sha256']:
        raise ValueError('sample or label changed')
    return x, y[:, 0]


def keys(x):
    # A fixed-length byte string also retains the high 96 bits at distance five.
    return [row.tobytes() for row in np.packbits(x, axis=1, bitorder='little')]


def membership(inputs, small, large):
    return np.array([int(k in small) + 2*int(k in large) for k in inputs], dtype=np.uint8)


def contributions(group, wrong, mwpm):
    n = len(group)
    rows = {}
    for i, label in enumerate(GROUPS):
        use = group == i
        counts = [w[:, use].sum(axis=1).tolist() for w in wrong]
        diff = sum(counts[0]) - sum(counts[1])
        rows[label] = dict(shots=int(use.sum()), mwpm_errors=int(mwpm[use].sum()),
                           errors_100k=counts[0], errors_500k=counts[1],
                           reduction_pp=100*diff/(len(SEEDS)*n))
    return rows


def population(c, trains, tests):
    """Use the complete d=3 channel, checking all six predictions on the sampled inputs."""
    bins = np.zeros(1 << 24, dtype=np.uint8)
    for i, x in enumerate(trains):
        bins[np.unique(pack(x))] |= 1 << i
    joint = distribution(25, events(c.detector_error_model()))
    if abs(joint.sum()-1) > 1e-9 or -joint[joint < 0].sum() > 1e-9:
        raise ValueError('invalid probability mass')
    masses = np.bincount(bins, weights=joint[0]+joint[1], minlength=4)
    totals = []
    reference = read(HERE/'population/metrics.json')['by_size']
    for size in SIZES:
        sums = []
        for seed, model in zip(SEEDS, reference[str(size)]['models'], strict=True):
            with np.load(HERE/'population'/f'{size}-{seed}.npz') as f:
                pred = np.unpackbits(f['bits'], bitorder='little')
                if model['seed'] != seed or f['weights'].item() != model['weights_sha256']:
                    raise ValueError('unexpected model')
            for split, (x, _) in tests.items():
                with np.load(HERE/str(size)/f'mlp-seed{seed}'/(split+'.npz')) as f:
                    if not np.array_equal(pred[pack(x)], f['neural'][:, 0]):
                        raise ValueError('inconsistent population and sample predictions')
            rates = 100*np.bincount(bins, weights=np.where(pred, joint[0], joint[1]), minlength=4)
            if abs(rates.sum()-model['population_pct']) > 1e-9:
                raise ValueError('different total LER')
            sums.append(rates)
        totals.append(np.mean(sums, axis=0))
    return {label: dict(mass_pct=100*m, contribution_100k_pp=a, contribution_500k_pp=b,
                        reduction_pp=a-b)
            for label, m, a, b in zip(GROUPS, masses, *totals, strict=True)}


def analyze(distance, root):
    metrics = summarize(root, distance=distance)
    c = circuit(distance)
    refs = [read(root/str(size)/'signature.json')['data'] for size in SIZES]
    training = [samples(c, ref['train']) for ref in refs]
    (a, y), (b, z) = training
    shared = np.all(a == b[:len(a)], axis=1) & (y == z[:len(a)])
    first = len(a) if shared.all() else int(np.argmax(~shared))
    small, large = (set(keys(x)) for x, _ in training)
    result = dict(common_prefix=first, unique_100k=len(small), unique_500k=len(large),
                  common_keys=len(small & large))
    tests = {s: samples(c, refs[0][s]) for s in SPLITS}
    for split, (x, labels) in tests.items():
        group = membership(keys(x), small, large)
        wrong = []
        for size in SIZES:
            models = []
            for seed in SEEDS:
                with np.load(root/str(size)/f'mlp-seed{seed}'/(split+'.npz')) as f:
                    if not np.array_equal(f['Y'][:, 0], labels):
                        raise ValueError('sample order changed')
                    models.append(f['neural'][:, 0] != labels)
                    mwpm = f['mwpm'][:, 0] != labels  # same for all models, verified by summarize
            wrong.append(np.stack(models))
        rows = contributions(group, wrong, mwpm)
        delta = metrics['paired'][split]['500k_minus_100k']['delta_pp']
        if abs(delta + sum(row['reduction_pp'] for row in rows.values())) > 1e-12:
            raise ValueError('group totals differ from paired sample')
        result[split] = rows
    if distance == 3:
        result['population'] = population(c, (a, b), tests)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--distance', choices=[3, 5], type=int, required=True)
    parser.add_argument('--data', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    folder = args.data or (D5_HERE if args.distance == 5 else HERE)
    report = analyze(args.distance, folder)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2, allow_nan=False)+'\n')
