#!/usr/bin/env python3
"""Reconstruct the archived AtomMovr Fig. 2a, then compare the fresh simulation."""
import argparse
import ast
import json
from pathlib import Path
import shutil
import sys

from scipy.optimize import curve_fit
from scipy.special import expit

from run_atommovr_fig2a import COMMIT, LIFETIMES, SIDES, TARGETS, dump, now, np, sha

AUTHOR_FILE = 'fig2a_final_260505.nc'
AUTHOR_SHA = 'cc281b73460fa9fad592c09d0c30ca4732bc973dca18a6b0f7ccdac48464be33'
P0 = ((300, .03), (1000, .003), (2000, .001), (3900, .001))
SHOTS = 500


def sigmoid(sites, threshold, slope):
    return expit((threshold - sites) * slope)


def log_curve(t, a, b, c):
    # curve_fit explores values outside the logarithm's domain.
    with np.errstate(invalid='ignore'):
        return c * np.log(a * (t - b))


def metrics(successes, identity):
    rates = np.asarray(successes) / SHOTS
    assert rates.shape == (len(SIDES), len(LIFETIMES)) and np.all((rates >= 0) & (rates <= 1))
    sizes = np.asarray(TARGETS[1:])
    fits = []
    for series, lifetime, p0 in zip(rates[1:].T, LIFETIMES, P0):
        options = {'maxfev': 1000000} if lifetime == 10 else {}
        params, cov = curve_fit(sigmoid, sizes, series, p0=p0, **options)
        fits.append(dict(lifetime_s=lifetime, threshold_sites=params[0], slope_per_site=params[1],
                         threshold_se_sites=np.sqrt(cov[0, 0]),
                         extrapolated=not (sizes.min() <= params[0] <= sizes.max())))
    thresholds = [f['threshold_sites'] for f in fits]
    coeffs, _ = curve_fit(log_curve, LIFETIMES, thresholds, p0=[.01, 0, 1500], maxfev=1000)
    return dict(identity=identity, shots_per_point=SHOTS, reservoir_sides=SIDES, target_sites=TARGETS,
                lifetimes_s=LIFETIMES, axes=['target_size', 'lifetime'], successes=successes,
                success_rate=rates, fitted_sizes=TARGETS[1:], sigmoid_fits=fits,
                inset_log_fit=dict(zip(['a', 'b_s', 'c_sites'], coeffs)),
                error_bars='point: p/sqrt(500), threshold: sqrt(covariance[0,0])')


def author_data(source, out):
    import xarray as xr
    if sha(source) != AUTHOR_SHA:
        raise ValueError('Unexpected Fig. 2a archive hash')
    with xr.open_dataset(source) as ds:
        assert ds['algorithm'].values.tolist() == ['Balance & Compact']
        assert list(ds['sys size'].values) == list(SIDES) and list(ds['num rounds'].values) == [1]
        assert list(ds['error model'].values) == ['UniformVacuumTweezerError'] * 4
        archived = ds['success rate'].values.squeeze()
        successes = np.zeros((len(SIDES), len(LIFETIMES)), dtype=int)
        for i, j in np.ndindex(successes.shape):
            fraction = np.array(ast.literal_eval(ds['filling fraction'].values[0, 0, i, j, 0, 0]))
            targets = np.array(ast.literal_eval(ds['n targets'].values[0, 0, i, j, 0, 0]))
            assert fraction.shape == targets.shape == (SHOTS,) and np.all(targets == TARGETS[i])
            assert np.all((fraction >= 0) & (fraction <= 1))
            successes[i, j] = np.count_nonzero(fraction == 1)
        np.testing.assert_array_equal(archived, successes / SHOTS)
    out.mkdir(exist_ok=True, parents=True)
    dest = out / AUTHOR_FILE
    if dest.resolve() != source.resolve():
        shutil.copyfile(source, dest)
    dump(out / 'metrics.json', metrics(successes, 'author_data_recalculation'))
    dump(out / 'run.json', dict(identity='author_data_recalculation', run_format='standalone',
        scope='AtomMovr Fig. 2a: success rates and thresholds from archived filling fractions.',
        status='passed', paper_reproduced=False, exit_code=0, completed_at=now(),
        command=[sys.executable, *sys.argv], source_file=AUTHOR_FILE, source_sha256=AUTHOR_SHA,
        upstream_commit=COMMIT, archived_evaluations=successes.size*SHOTS, new_simulation_shots=0,
        source_url=f'https://raw.githubusercontent.com/bernienlab/atommovr/{COMMIT}/data/{AUTHOR_FILE}'))


def plot(paper, fresh, out):
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    from matplotlib.ticker import PercentFormatter, MaxNLocator

    fig = plt.figure(figsize=(13.3, 7.6), layout='constrained')
    sub = fig.add_gridspec(2, 3, width_ratios=[1, 1, 1.15])
    colors = ('#1c5c86', '#b34515')
    markers = ('o', 'x')
    styles = ('-', '--')
    sizes = np.asarray(TARGETS[1:])
    for j, lifetime in enumerate(LIFETIMES):
        ax = fig.add_subplot(sub[j//2, j%2])
        ax.set_title(f'Lifetime {lifetime:,} s', loc='left', fontsize=12)
        ax.axhline(.5, color='#969fa5', linewidth=.8, zorder=0)
        ax.set_ylim(-.055, 1.08)
        ax.yaxis.set_major_formatter(PercentFormatter(1))
        ax.set(xlabel='Target sites', ylabel='Full-array success rate')
        xmax = max(sizes[-1], *(d['sigmoid_fits'][j]['threshold_sites'] * 1.06 for d in (paper, fresh)))
        if xmax > sizes[-1]:
            ax.axvspan(sizes[-1], xmax, color='#f1ece7', zorder=-1)
            ax.text(.97, .08, 'Beyond sampled sizes', transform=ax.transAxes, ha='right', fontsize=8)
        ax.set_xlim(0, xmax*1.015)
        x = np.linspace(sizes[0], xmax, 500)
        for dataset, color, marker, style in zip((paper, fresh), colors, markers, styles):
            fit = dataset['sigmoid_fits'][j]
            series = np.asarray(dataset['success_rate'])[1:, j]
            ax.plot(x, sigmoid(x, fit['threshold_sites'], fit['slope_per_site']),
                    color=color, ls=style, lw=1.3)
            ax.errorbar(sizes, series, yerr=series/np.sqrt(SHOTS), fmt=marker, ms=5,
                        mfc='none', color=color, alpha=.9, elinewidth=.75)
            ax.plot(fit['threshold_sites'], .5, marker=marker, color=color, mfc='none', ms=7)
        ax.xaxis.set_major_locator(MaxNLocator(5, integer=True))
        ax.grid(axis='y', alpha=.17)
    ax = fig.add_subplot(sub[:, 2])
    ax.set_title('Target size at 50% success', loc='left', fontsize=12)
    ax.set(xlabel='Vacuum lifetime (1,000 s)', ylabel='Target sites (1,000s)')
    ax.axhline(sizes[-1]/1000, color='#787878', ls=':', lw=1)
    ax.text(9.9, sizes[-1]/1000+.12, 'Largest simulated target', ha='right', color='#555', fontsize=9)
    for dataset, color, marker, style in zip((paper, fresh), colors, markers, styles):
        pars = dataset['inset_log_fit']
        t = np.linspace(5, 10000, 800)
        t = t[pars['a'] * (t-pars['b_s']) > 0]
        ax.plot(t/1000, log_curve(t, pars['a'], pars['b_s'], pars['c_sites'])/1000,
                color=color, ls=style, lw=1.55)
        fits = dataset['sigmoid_fits']
        ax.errorbar(np.asarray(LIFETIMES)/1000, [f['threshold_sites']/1000 for f in fits],
                    yerr=[f['threshold_se_sites']/1000 for f in fits], fmt=marker,
                    ms=7, mfc='none', color=color, capsize=3)
    ax.set_ylim(bottom=0)
    ax.grid(axis='y', alpha=.17)
    handles = [Line2D([], [], marker=m, mfc='none', color=c, ls=s, label=l) for m,c,s,l in
               zip(markers, colors, styles, ('Paper archive', 'Fresh simulation'))]
    ax.legend(handles=handles, loc='lower right', frameon=False)
    fig.suptitle('AtomMovr Fig. 2a  |  Defect-free arrays under finite vacuum lifetime', fontsize=16)
    fig.savefig(out / 'comparison.png', dpi=165)
    fig.savefig(out / 'comparison.pdf')
    plt.close(fig)


def compare(author_dir, out):
    paper = json.loads((author_dir / 'metrics.json').read_text())
    assert paper['identity'] == 'author_data_recalculation'
    run = json.loads((out / 'run.json').read_text())
    assert run['status'] == 'passed' and run['completed_evaluations'] == len(SIDES)*len(LIFETIMES)*SHOTS
    with np.load(out / 'shots.npz') as data:
        for name, expected in [('sides', SIDES), ('lifetimes_s', LIFETIMES), ('target_sites', TARGETS)]:
            np.testing.assert_array_equal(data[name], expected)
        vacancies = data['vacancies']
        assert vacancies.shape == (len(SIDES), len(LIFETIMES), SHOTS)
        assert np.all((vacancies >= 0) & (vacancies <= np.asarray(TARGETS)[:, None, None]))
        fresh = metrics(np.sum(vacancies == 0, axis=2), 'fresh_simulation')
    dump(out / 'metrics.json', fresh)
    delta = (fresh['successes'] - np.asarray(paper['successes'])) * (100 / SHOTS)
    d_threshold = [new['threshold_sites'] - old['threshold_sites']
                   for new, old in zip(fresh['sigmoid_fits'], paper['sigmoid_fits'])]
    dump(out / 'comparison.json', dict(paper=paper, simulation=fresh, delta_success_pp=delta,
         delta_threshold_sites=d_threshold, max_abs_delta_plotted_pp=np.max(np.abs(delta[1:])),
         mean_abs_delta_plotted_pp=np.abs(delta[1:]).mean()))
    plot(paper, fresh, out)
    run['scope'] = 'AtomMovr Fig. 2a: single-round BCv2 success rates and 50% thresholds at four vacuum lifetimes.'
    dump(out / 'run.json', run)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest='mode', required=True)
    author = modes.add_parser('author-data')
    author.add_argument('--source', required=True, type=Path)
    comp = modes.add_parser('compare')
    comp.add_argument('--author-dir', required=True, type=Path)
    for sub in (author, comp):
        sub.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    if args.mode == 'author-data':
        author_data(args.source, args.output)
    else:
        compare(args.author_dir, args.output)


if __name__ == '__main__':
    main()
