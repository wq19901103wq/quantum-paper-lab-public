"""Aggregate independent two-level neural-pulse seeds and compare with Fig. 4.

Reads archived per-seed outputs produced by robust_gate.py (no retraining).
Uses only the Python standard library and NumPy.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import platform
import sys

import numpy as np

# Main text Fig. 4: detuning band (MHz, 60 ns pulse) where max(p_1) > 0.99.
PAPER_FIG4_BAND_MHZ = (-16.5, 22.0)
# Training detuning range in units of Omega_2pi: delta/(Omega_2pi) in [-0.8, 1.1].
TRAIN_BAND = (-0.8, 1.1)


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def interval_above(x, y, mask, threshold=0.99):
    """Return the contiguous [low, high] x interval around zero where y > threshold."""
    idx = np.flatnonzero(mask)
    zero = idx[np.argmin(np.abs(x[idx]))]
    if y[zero] <= threshold:
        return None
    lo = zero
    while lo > 0 and mask[lo - 1] and y[lo - 1] > threshold:
        lo -= 1
    hi = zero
    while hi + 1 < len(y) and mask[hi + 1] and y[hi + 1] > threshold:
        hi += 1
    return [float(x[lo]), float(x[hi])]


def load_seed(folder):
    folder = Path(folder)
    metrics = json.loads((folder / 'metrics.json').read_text())
    config_path = folder / 'config.json'
    seed = json.loads(config_path.read_text())['seed'] if config_path.exists() else json.loads((folder / 'run.json').read_text())['seed']
    with np.load(folder / 'curves.npz') as z:
        mhz = z['delta_mhz_60ns']
        transfer = z['neural_max_transfer']
    band = (mhz >= TRAIN_BAND[0] / 0.06) & (mhz <= TRAIN_BAND[1] / 0.06)
    above = (transfer > 0.99) & band
    neural = metrics['records']['neural']['train_range']
    return {
        'seed': seed,
        'mean_loss': neural['loss']['mean'],
        'mean_process_fidelity_xy': neural['process_fidelity_xy']['mean'],
        'min_process_fidelity_xy': neural['process_fidelity_xy']['min'],
        'mean_max_transfer': neural['max_transfer']['mean'],
        'min_max_transfer': neural['max_transfer']['min'],
        'band_mhz_min_transfer': float(transfer[band].min()),
        'fig4_gt099_interval_mhz': interval_above(mhz, transfer, (mhz >= -25.0) & (mhz <= 30.0)),
        'config_sha256': sha256(folder / 'config.json'),
        'curves_sha256': sha256(folder / 'curves.npz'),
    }


def aggregate(seed_dirs):
    rows = [load_seed(d) for d in seed_dirs]
    intervals = [r['fig4_gt099_interval_mhz'] for r in rows]
    if any(iv is None for iv in intervals):
        raise ValueError('a seed has no contiguous >0.99 interval around zero detuning')
    iv = np.asarray(intervals)
    keys = ('mean_loss', 'mean_process_fidelity_xy', 'min_process_fidelity_xy',
            'mean_max_transfer', 'min_max_transfer', 'band_mhz_min_transfer')
    summary = {k: {'mean': float(np.mean([r[k] for r in rows])),
                   'std': float(np.std([r[k] for r in rows], ddof=1)) if len(rows) > 1 else 0.0,
                   'min': float(np.min([r[k] for r in rows])),
                   'max': float(np.max([r[k] for r in rows]))} for k in keys}
    summary['fig4_gt099_interval_mhz'] = {
        'mean': [float(iv[:, 0].mean()), float(iv[:, 1].mean())],
        'std': [float(iv[:, 0].std(ddof=1)), float(iv[:, 1].std(ddof=1))] if len(rows) > 1 else [0.0, 0.0],
        'paper': list(PAPER_FIG4_BAND_MHZ),
        'mean_minus_paper': [float(iv[:, 0].mean() - PAPER_FIG4_BAND_MHZ[0]),
                             float(iv[:, 1].mean() - PAPER_FIG4_BAND_MHZ[1])],
    }
    return rows, summary


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--seeds-dir', type=Path, required=True, help='directory containing seed-* folders')
    ap.add_argument('--output', type=Path, required=True, help='metrics.json output path')
    args = ap.parse_args()
    seed_dirs = sorted(p for p in args.seeds_dir.glob('seed-*') if p.is_dir())
    if len(seed_dirs) < 2:
        ap.error('need at least two seed-* directories')
    rows, summary = aggregate(seed_dirs)
    comparison = args.output.with_name('comparison.csv')
    with comparison.open('w', newline='') as f:
        fields = ['seed', 'mean_loss', 'mean_process_fidelity_xy', 'min_process_fidelity_xy',
                  'mean_max_transfer', 'min_max_transfer', 'band_mhz_min_transfer',
                  'fig4_low_mhz', 'fig4_high_mhz']
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator='\n')
        writer.writeheader()
        for r in rows:
            writer.writerow({**{k: r[k] for k in fields if k in r},
                             'fig4_low_mhz': r['fig4_gt099_interval_mhz'][0],
                             'fig4_high_mhz': r['fig4_gt099_interval_mhz'][1]})
    result = {
        'scope': 'Independent 10,000-update two-level neural-pulse seeds (Appendix E.2 setup, batch 128, lr 0.001)',
        'seed_count': len(rows),
        'seeds': [r['seed'] for r in rows],
        'training_budget': '10,000 Adam updates per seed; last iterate kept, no test-set selection',
        'fig4_reference': {'max_p1_gt_099_mhz': list(PAPER_FIG4_BAND_MHZ),
                           'note': 'Paper Fig. 4 main text; DRAG 20 ns band [-13.5, 5] MHz not simulated (three-level AC Stark calibration missing).'},
        'summary': summary,
        'per_seed': rows,
        'paper_reproduced': False,
        'missing_conditions': [
            'Paper repeats 10 GRAPE and 20 neural runs per lambda; this run covers 5 two-level neural seeds at one local batch/lr setting.',
            'Three-level continuation and DRAG calibration are not specified enough in the paper to reproduce without local assumptions.',
        ],
        'versions': {'python': platform.python_version(), 'numpy': np.__version__},
    }
    args.output.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
