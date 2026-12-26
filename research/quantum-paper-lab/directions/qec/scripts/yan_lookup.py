"""Population error of exact-syndrome memorization on Yan Fig. 3a's d=3 channel."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np
import pymatching

from yan_figure3_mwpm import ROOT, circuit, read_axis, PANELS


def events(dem):
    """One independent event per instruction, even when graph edges are separated by ^."""
    if dem.num_observables != 1:
        raise ValueError('expected a single logical bit')
    rates = {}
    for op in dem.flattened():
        if op.type != 'error':
            continue
        mask = 0
        for t in op.targets_copy():
            if not t.is_separator():
                mask ^= 1 << (dem.num_detectors if t.is_logical_observable_id() else t.val)
        p, = op.args_copy()
        previous = rates.get(mask, 0.)
        rates[mask] = previous + p - 2 * previous * p
    return rates


def walsh(a):
    """In-place, unnormalized, with the same bit order as cat_concatenated.fwht."""
    size = 1
    while size < len(a):
        both = a.reshape(-1, 2, size)
        left, right = both[:, 0], both[:, 1]
        saved = left.copy()
        left += right
        np.subtract(saved, right, out=right)
        size *= 2


def distribution(bits, rates):
    """A parity gets a factor 1-2p for each fault that flips it."""
    logs = np.zeros(1 << bits)
    for mask, p in rates.items():
        if not 0 <= p < .5:
            raise ValueError('log characteristic function needs p below one half')
        logs[mask] = np.log1p(-2*p)
    walsh(logs)
    # Half the difference between the total and signed sum counts odd overlaps.
    logs -= logs[0].item()
    logs *= -.5
    np.exp(logs, out=logs)
    walsh(logs)
    logs /= len(logs)
    return logs.reshape(2, -1)


def pack(x):
    return np.packbits(x, bitorder='little', axis=1).astype(np.int32) @ np.array(
        [1, 256, 65536], dtype=np.int32)


def all_matching(matcher):
    output = np.empty(1 << 24, dtype=np.uint8)
    for start in range(0, len(output), 1 << 16):
        batch = output[start:start + (1 << 16)]
        keys = np.arange(start, start + len(batch), dtype='<u4')
        packed = keys.view('u1').reshape(-1, 4)[:, :3].copy()
        batch[:] = matcher.decode_batch(packed, bit_packed_shots=True)[:, 0]
    return output


def vote(keys, labels, size):
    hits = np.bincount(keys, minlength=size)
    ones = np.bincount(keys, weights=labels, minlength=size)
    return hits > 0, np.sign(2*ones - hits).astype(np.int8)


def evaluate(joint, base, seen, votes, samples):
    # Start at the error of always predicting 0. Each changed decision adds P(s,0)-P(s,1).
    p0, p1 = joint
    change = p0 - p1
    optimal = change < 0
    decisions = {'mwpm': base, 'vote_zero': votes > 0,
                 'vote_mwpm': np.where(votes == 0, base, votes > 0),
                 'ideal_seen_mwpm': np.where(seen, optimal, base), 'ideal': optimal}
    metrics = {}
    for method, pred in decisions.items():
        rate = p1.sum() + np.sum(change * pred)
        metrics[method] = dict(population_pct=100*float(rate), **{
            name+'_errors': int(np.count_nonzero(pred[k] != y)) for name, (k, y) in samples.items()})
    return metrics


def run():
    c = circuit(3)
    dem = c.detector_error_model(decompose_errors=True)
    raw = c.detector_error_model()
    rates, split = events(raw), events(dem)
    if rates.keys() != split.keys() or c.num_detectors != 24:
        raise ValueError('different fault sets')
    gap = max(abs(p-split[k]) for k, p in rates.items())
    joint = distribution(25, rates)
    mass, negative = float(joint.sum()), float(-joint[joint < 0].sum())
    if max(gap, abs(mass-1), negative) > 1e-9:
        raise ValueError('inconsistent distribution')
    matcher = pymatching.Matching.from_detector_error_model(dem)
    base = all_matching(matcher)
    info = dict(mass=mass, negative_mass=negative, joint_cells=joint.size,
                raw_events=raw.num_errors, decomposed_events=dem.num_errors, rate_gap=gap,
                mwpm_sha256=hashlib.sha256(base.tobytes()).hexdigest())
    inputs = {}
    expected = json.loads((ROOT/'yan-large-d3-100k-20261217/signature.json').read_text())['data']

    def sample(name, n, seed):
        x, y = c.compile_detector_sampler(seed=seed).sample(n, separate_observables=True)
        digest = hashlib.sha256(x.tobytes()+y.tobytes()).hexdigest()
        if name in expected and digest != expected[name]['xy_sha256']:
            raise ValueError('changed historical input')
        inputs[name] = dict(seed=seed, shots=n, xy_sha256=digest)
        keys = pack(x)
        if n == 50000 and not np.array_equal(matcher.decode_batch(x)[:, 0], base[keys]):
            raise ValueError('packed matching differs on sampled inputs')
        return keys, y[:, 0]

    samples = {s: sample(s, 50000, 20261103+i) for i, s in enumerate(('selection', 'final'))}
    rows, by_size = [], {}
    first = None
    for n, y in zip((100000, 500000, 1000000, 5000000), (118.207188, 150.629593, 155.326050, 161.594238)):
        keys, labels = sample('train' if n == 100000 else f'train{n}', n, 20261102)
        if first is None:
            first = keys, labels
        seen, votes = vote(keys, labels, len(base))
        stats = evaluate(joint, base, seen, votes, samples)
        by_size[n] = dict(distinct=int(seen.sum()), seen_pct=float(100*joint[:, seen].sum()),
                          tied_seen=int(np.count_nonzero(seen & (votes == 0))),
                          first_100k_identical=all(np.array_equal(a, b[:100000])
                                                   for a, b in zip(first, (keys, labels))))
        for name, item in stats.items():
            rows.append(dict(shots=n, method=name, paper_mlp_pct=read_axis(PANELS[0], y),
                             paper_mwpm_pct=read_axis(PANELS[0], PANELS[0][-1]), **item,
                             minus_mwpm_pp=item['population_pct']-stats['mwpm']['population_pct']))
        print(n, by_size[n], stats, flush=True)
    return dict(channel=info, data=inputs, coverage=by_size, comparison=rows)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    results = run()
    args.out.mkdir(exist_ok=True, parents=True)
    (args.out/'metrics.json').write_text(json.dumps(results, indent=2, allow_nan=False)+'\n')
    with (args.out/'comparison.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=results['comparison'][0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(results['comparison'])
