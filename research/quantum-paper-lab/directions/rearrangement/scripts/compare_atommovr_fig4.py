#!/usr/bin/env python3
"""Compare completed Fig. 4 runs without drawing new samples."""
import argparse
from pathlib import Path
import json
import numpy as np
from run_atommovr_fig4 import ALGORITHMS, ERRORS, LIFETIMES, dump, sha


def compare(author_dir, fresh_dir, out):
    author = json.loads((author_dir / 'metrics.json').read_text())
    fresh = json.loads((fresh_dir / 'metrics.json').read_text())
    assert author['identity'] == 'author_data_recalculation'
    assert fresh['identity'] == 'fresh_simulation'
    for record in (author, fresh):
        assert record['algorithms'] == ALGORITHMS
        assert record['shots_per_algorithm_point'] == 400
        np.testing.assert_array_equal(record['tweezer_errors'], ERRORS)
        np.testing.assert_array_equal(record['vacuum_lifetimes_s'], LIFETIMES)
    a, b = (np.asarray(r['success_rate']) for r in (author, fresh))
    assert a.shape == b.shape == (2, 20, 20)
    assert np.all(np.isfinite(a)) and np.all(np.isfinite(b))
    assert np.all((a >= 0) & (a <= 1)) and np.all((b >= 0) & (b <= 1))
    delta = b - a
    descriptors = {}
    for i, name in enumerate(ALGORITHMS):
        descriptors[name] = dict(
            mean_signed_difference=float(delta[i].mean()),
            mean_absolute_difference=float(np.abs(delta[i]).mean()),
            root_mean_square_difference=float(np.sqrt((delta[i] ** 2).mean())),
            max_absolute_difference=float(np.abs(delta[i]).max()),
            surface_correlation=float(np.corrcoef(a[i].ravel(), b[i].ravel())[0, 1]))
    sign_a, sign_b = np.sign(a[0] - a[1]), np.sign(b[0] - b[1])
    both_nontie = (sign_a != 0) & (sign_b != 0)
    corners = []
    for ei in (0, 19):
        for li in (0, 19):
            corners.append(dict(tweezer_error=ERRORS[ei], lifetime_s=LIFETIMES[li],
                                author_success_rates=a[:, ei, li],
                                fresh_success_rates=b[:, ei, li]))
    result = dict(
        identity='supplemental_comparison_no_new_sampling',
        source_metrics={str(d): sha(d / 'metrics.json') for d in (author_dir, fresh_dir)},
        algorithms=ALGORITHMS, shots_per_algorithm_point=400,
        difference_definition='fresh minus author; probabilities in [0, 1]',
        descriptors=descriptors, corners=corners,
        ranking=dict(same_sign_including_ties=int(np.sum(sign_a == sign_b)),
                     both_nontie_points=int(both_nontie.sum()),
                     same_sign_among_nonties=int(np.sum((sign_a == sign_b) & both_nontie)),
                     opposite_sign_points=int(np.sum(sign_a * sign_b == -1))),
        linecut_lifetime_s=LIFETIMES[8],
        linecut=dict(author_ratio=author['linecut_ratio'], fresh_ratio=fresh['linecut_ratio'],
                     author_error=author['linecut_author_style_error'],
                     fresh_error=fresh['linecut_author_style_error']),
        notes=[
            'Descriptive surface differences; no global significance test or post-hoc pass threshold.',
            'Parameter cells share an initial pool and are not independent repetitions.',
            'Resampling insufficient arrays prevents fully paired algorithm comparisons.',
            'Linecut bars retain the paper ratio/sqrt(400), not 95% confidence intervals.',
            'Original seed and data-generating code/dependency versions are unknown.',
        ])
    out.mkdir(parents=True, exist_ok=False)
    dump(out / 'comparison.json', result)
    plot(delta, author, fresh, out)
    print(json.dumps(dict(output=str(out), descriptors=descriptors, ranking=result['ranking'])))


def plot(delta, author, fresh, out):
    import matplotlib.pyplot as plt
    from matplotlib.ticker import NullFormatter
    fig, axs = plt.subplots(1, 3, figsize=(14, 4.6), constrained_layout=True)
    bound = float(np.max(np.abs(delta))) * 100
    for i, ax in enumerate(axs[:2]):
        im = ax.pcolormesh(ERRORS * 100, LIFETIMES, delta[i].T * 100,
                           shading='auto', cmap='RdBu_r', vmin=-bound, vmax=bound)
        fig.colorbar(im, ax=ax, label='Fresh minus archived [percentage points]')
        ax.set(xscale='log', yscale='log', xlabel='Tweezer error [%]',
               ylabel='Lifetime [s]', title=ALGORITHMS[i])
        ax.set_xlim(ERRORS[-1] * 100, ERRORS[0] * 100)
        ax.set_ylim(LIFETIMES[0], LIFETIMES[-1])
    for record, label, color in [(author, 'Author archive', '#3455a4'),
                                  (fresh, 'Fresh simulation', '#b13e31')]:
        axs[2].errorbar(ERRORS * 100, record['linecut_ratio'],
                       yerr=record['linecut_author_style_error'], fmt='o-',
                       color=color, ms=3, lw=1, label=label)
    axs[2].axhline(1, color='gray', linestyle='--', lw=.8)
    axs[2].set(xscale='log', xlabel='Tweezer error [%]', ylabel='rH / rBC',
               title=f'Lifetime = {LIFETIMES[8]:.2f} s; 400 shots / point')
    axs[2].legend(fontsize=9)
    for ax in axs:
        ax.set_xticks([.05, .1, .5], labels=['0.05', '0.1', '0.5'])
        ax.xaxis.set_minor_formatter(NullFormatter())
    fig.suptitle('atommovr Fig. 4 comparison — linecut bars = ratio / sqrt(400), not 95% CI')
    for ext in ('png', 'pdf'):
        fig.savefig(out / f'comparison.{ext}', dpi=180)
    plt.close(fig)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--author', type=Path, required=True)
    parser.add_argument('--fresh', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    compare(args.author, args.fresh, args.output)
