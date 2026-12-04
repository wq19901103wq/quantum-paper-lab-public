"""Summarize saved author-simulator images; never resample or choose thresholds.

The primary error rates retain separate empty/occupied denominators. Zero
observed errors are plotted at zero, not replaced with a pseudocount. Site
errors need not be independent, so no binomial confidence interval is implied.
"""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    args = parser.parse_args()
    root = args.directory
    metrics = json.loads((root / 'metrics.json').read_text())
    run = json.loads((root / 'run.json').read_text())
    if run['status'] != 'completed':
        raise ValueError('This summary requires a completed run.')
    methods = list(dict.fromkeys(r['algorithm'] for r in metrics['records']))
    rows = {method: sorted([r for r in metrics['records'] if r['algorithm'] == method],
                           key=lambda r: r['exposure_ms']) for method in methods}
    # Each exposure contains the same number of test frames; this is the
    # arithmetic mean over all test frames, excluding calibration and setup.
    summary = {
        'source_metrics': 'metrics.json', 'paper_reproduced': False,
        'test_frames': len(run['config']['exposures_ms']) * run['config']['test_frames'],
        'calibration_frames': len(run['config']['exposures_ms']) * run['config']['calib_frames'],
        'wall_seconds': run['elapsed_seconds'], 'peak_rss_bytes': run['peak_rss_bytes'],
        'mean_test_seconds_per_frame': {
            method: float(np.mean([r['runtime_seconds'] for r in rows[method]])) for method in methods},
        'gn_photoelectron_slope': {},
        'limitations': ['Public configuration not confirmed as original paper configuration.',
                        'Known-phase SR and local GN; no full-paper reproduction.',
                        'Timing excludes setup/calibration/generation and shares the host with other jobs.',
                        'Zero observed errors do not imply zero underlying error probability.']}
    for method in ('gn_paper', 'gn_camera'):
        x = np.array([r['exposure_ms'] for r in rows[method]]) / 1000
        y = np.array([r['occupied_mean_e'] - r['empty_mean_e'] for r in rows[method]])
        slope, intercept = np.polyfit(x, y, 1)
        summary['gn_photoelectron_slope'][method] = {
            'electrons_per_second': float(slope), 'intercept_electrons': float(intercept),
            'fit': 'Unweighted affine fit of test conditional means, not paper histogram fits.',
            'paper_reported_approximately': 2881}
    (root / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5), layout='constrained')
    for ax, key, title in zip(axes, ('false_positive_rate', 'false_negative_rate'),
                              ('FP / empty sites', 'FN / occupied sites')):
        for method in methods:
            ax.plot([r['exposure_ms'] for r in rows[method]], [r[key] for r in rows[method]],
                    '.-', label=method, linewidth=1)
        ax.set(xlabel='Exposure (ms)', ylabel=title, title=title)
        ax.set_yscale('symlog', linthresh=1e-5)
        ax.set_ylim(0, 0.6)
        ax.grid(alpha=.2)
    axes[1].legend(fontsize=8, ncol=2)
    fig.suptitle('1024 × 1024, 40 × 40 sites, 100 test frames per exposure\n'
                 'Public configuration; empirical zeros shown as zero')
    fig.savefig(root / 'error-rates.png', dpi=180)
    plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2), layout='constrained')
    for method in ('gn_paper', 'gn_camera'):
        for kind, style in (('empty', '--'), ('occupied', '-')):
            axes[0].plot([r['exposure_ms'] for r in rows[method]],
                         [r[kind + '_var_e2'] for r in rows[method]],
                         style, label=method + ' ' + kind)
    axes[0].set(xlabel='Exposure (ms)', ylabel='Conditional variance (electrons²)',
                title='GN reconstructed amplitudes')
    axes[0].legend(fontsize=8)
    for method in methods:
        axes[1].plot([r['exposure_ms'] for r in rows[method]],
                     [r['runtime_seconds'] for r in rows[method]], '.-', label=method, linewidth=1)
    axes[1].set(xlabel='Exposure (ms)', ylabel='Mean test-frame time (s)',
                title='Local reconstruction time, shared host')
    axes[1].set_yscale('log')
    axes[1].legend(fontsize=8, ncol=2)
    for ax in axes:
        ax.grid(alpha=.2)
    fig.savefig(root / 'variance-and-cost.png', dpi=180)
    plt.close(fig)
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
