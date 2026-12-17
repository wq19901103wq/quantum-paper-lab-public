"""Post-hoc checks of the Yan Large CNN error bars with fixed models and shared shots."""
import argparse
import json
from pathlib import Path
import numpy as np
import yan_large_compare as y

SPLITS = ('selection', 'final')
DRAWS = 100000
# Columns encode an error in each CNN, then an MWPM error, on the same shot.
BITS = (np.arange(16)[:, None] >> np.arange(4)) & 1


def joint_counts(folder, split):
    codes = np.zeros(50000, dtype=np.uint8)
    for i, seed in enumerate(y.SEEDS):
        with np.load(folder/f'cnn-seed{seed}'/(split+'.npz')) as f:
            if not i:
                labels, baseline = f['Y'], f['mwpm']
                codes |= (baseline != labels).ravel().astype(np.uint8) << 3
            if not np.array_equal(labels, f['Y']) or not np.array_equal(baseline, f['mwpm']):
                raise ValueError('unpaired shots')
            codes |= (f['neural'] != labels).ravel().astype(np.uint8) << i
    return np.bincount(codes, minlength=16).tolist()


def validate(counts, records, split):
    if (len(counts) != 16 or any(type(n) is not int or n < 0 for n in counts)
            or sum(counts) != 50000):
        raise ValueError('incomplete joint histogram')
    for i, r in enumerate(records):
        both = np.array(counts) @ (BITS[:, i]*BITS[:, 3])
        neural, mwpm = np.array(counts) @ BITS[:, [i, 3]]
        row = r['sets'][split]
        if (neural, mwpm, both) != (row['errors'], row['mwpm_errors'], row['paired_both_wrong']):
            raise ValueError('marginals differ from stored paired counts')


def statistics(counts):
    pct = np.asarray(counts) @ BITS / 500
    average = pct[..., :3].mean(axis=-1)
    return dict(mean_pct=average, range_pp=np.ptp(pct[..., :3], axis=-1),
                vs_mwpm_pp=average-pct[..., 3])


def diagnostic(hist, folder=y.HERE):
    ref = y.summarize(folder)
    upper = y.percentage(y.Y['max']-.5)
    result = dict(draws=DRAWS, paper_upper_incl_reading_pct=upper, epochs=[])
    for seed in y.SEEDS:
        rows = y.read(folder/f'cnn-seed{seed}'/'history.json')
        best = min(rows, key=lambda r: r['errors'])
        loss = min(rows, key=lambda r: r['selection_loss'])
        result['epochs'].append(dict(seed=seed, best=best['epoch'], errors=best['errors'],
                                     ties=sum(r['errors'] == best['errors'] for r in rows),
                                     min_loss=loss['epoch'], min_loss_errors=loss['errors'],
                                     last_errors=rows[-1]['errors']))
    for j, split in enumerate(SPLITS):
        counts = hist[split]
        validate(counts, ref['records'], split)
        rng = np.random.default_rng(20261217+j)
        samples = rng.multinomial(50000, np.array(counts)/50000, size=DRAWS)
        point, draws = statistics(counts), statistics(samples)
        out = dict(seed=20261217+j, all_cnn_wrong=counts[7]+counts[15])
        for key, value in point.items():
            lo, hi = np.percentile(draws[key], [2.5, 97.5])
            out[key] = dict(observed=float(value), p025=float(lo), p975=float(hi))
        result[split] = out
    return result


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--raw', type=Path, help='training output folder containing all six prediction archives')
    ap.add_argument('--output', type=Path, required=True)
    args = ap.parse_args()
    if args.raw:
        y.summarize(args.raw, raw=True)
        histogram = {s: joint_counts(args.raw, s) for s in SPLITS}
    else:
        histogram = y.read(y.HERE/'spread.json')['joint_counts']
    data = dict(joint_counts=histogram, **diagnostic(histogram, args.raw or y.HERE))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(data, indent=2, allow_nan=False)+'\n')
