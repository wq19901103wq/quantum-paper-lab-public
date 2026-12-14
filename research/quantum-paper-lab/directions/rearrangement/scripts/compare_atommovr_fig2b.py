#!/usr/bin/env python3
"""Compare the published and independently simulated final-filling distributions."""
import argparse
import ast
import json
from pathlib import Path
import shutil
import sys

from run_atommovr_fig4 import COMMIT, dump, environment, now, np, sha

BINS = np.linspace(85, 100, 25)  # Notebook cell 14, edges in percent.
ARCHIVE = 'fig2b_final_260505.nc'
ARCHIVE_SHA = 'e23fc483beb886f598d159a31ca808ebe55ce580fadf92e1ee8f69cd1493d2b1'
ARCHIVE_URL = f'https://raw.githubusercontent.com/bernienlab/atommovr/{COMMIT}/data/{ARCHIVE}'


def summarize(fractions, targets):
    if fractions.shape != (3, 1000) or targets.shape != fractions.shape or not np.all(targets == 1296):
        raise ValueError('Expected three groups of 1,000 shots with 1,296 target sites.')
    filled = np.rint(fractions * targets).astype(int)
    if not (np.all((fractions >= 0) & (fractions <= 1)) and np.allclose(fractions, filled / targets, rtol=0, atol=1e-12)):
        raise ValueError('Invalid site fractions.')
    groups = []
    for rounds, group in enumerate(fractions, 1):
        values = 100 * group
        counts = np.histogram(values, bins=BINS)[0]
        under = int(np.sum(values < BINS[0]))
        assert counts.sum() + under == len(group)
        groups.append(dict(num_rounds=rounds, shots=len(group), counts=counts,
                           below_85_pct=under, mean_pct=np.mean(values),
                           median_pct=np.median(values), full_shots=np.sum(group == 1),
                           mean_vacancies=np.mean(targets[rounds-1] - filled[rounds-1])))
    return dict(target_sites=1296, bin_edges_pct=BINS, groups=groups)


def extract(args):
    import xarray as xr

    if sha(args.source) != ARCHIVE_SHA:
        raise ValueError('Fig. 2b NetCDF SHA-256 mismatch.')
    args.output.mkdir(parents=True, exist_ok=True)
    source = args.output / ARCHIVE
    if args.source.resolve() != source.resolve():
        shutil.copyfile(args.source, source)
    with xr.open_dataset(source, engine='scipy') as ds:
        assert ds['num rounds'].values.tolist() == [1, 2, 3]
        assert ds['algorithm'].values.tolist() == ['Hungarian'] and ds['sys size'].values.tolist() == [50]
        def read_shots(field):
            return np.asarray([ast.literal_eval(str(ds[field].sel({'num rounds': r}).item())) for r in (1, 2, 3)])
        fractions = read_shots('filling fraction')
        targets = read_shots('n targets')
        np.testing.assert_allclose((fractions == 1).mean(axis=1), ds['success rate'].values.ravel(), atol=1e-12)
    dump(args.output / 'metrics.json', summarize(fractions, targets))
    dump(args.output / 'run.json', dict(status='passed', exit_code=0, run_format='standalone',
         scope='AtomMovr Fig. 2b author simulation archive, distribution recomputed from stored samples',
         identity='author_archive', paper_reproduced=False, completed_at=now(),
         command=[sys.executable, *sys.argv], source_url=ARCHIVE_URL, source_sha256=ARCHIVE_SHA,
         environment=environment(), completed_evaluations=0, archived_evaluations=fractions.size))


def plot(author, fresh, output):
    from matplotlib import pyplot as plt
    from matplotlib.ticker import NullLocator

    fig, axes = plt.subplots(1, 3, figsize=(10.5, 3.8), sharey=True, layout='constrained')
    for ax, published, local in zip(axes, author['groups'], fresh['groups']):
        # As in the paper, the 0.5-shot floor is only a rendering offset for the log axis.
        ax.bar(BINS[:-1], published['counts'], width=np.diff(BINS), align='edge', bottom=.5,
               color='#c5d9ed', edgecolor='#63809a', linewidth=.6, label='Paper archive')
        ax.stairs(np.asarray(local['counts']) + .5, BINS, baseline=.5, linewidth=1.8,
                  color='#a43d20', label='New simulation')
        r = published['num_rounds']
        ax.set_title(f'{r} round' if r == 1 else f'Up to {r} rounds', loc='left', fontweight='bold')
        ax.set_yscale('log')
        ax.set_ylim(.48, 1200)
        ax.set_xlim(85, 100)
        ax.set_xticks([85, 90, 95, 100])
        ax.set_yticks([1, 10, 100, 1000], ['1', '10', '100', '1,000'])
        ax.yaxis.set_minor_locator(NullLocator())
        ax.grid(axis='y', color='.9')
        ax.set_axisbelow(True)
        ax.spines[['top', 'right']].set_visible(False)
    axes[0].set_ylabel('Shots per bin (log scale)')
    axes[0].legend(loc='upper left', frameon=False, fontsize=9)
    fig.supxlabel('Final target filling (%)')
    fig.suptitle('AtomMovr Fig. 2b     |     1,000 shots per round limit', fontsize=14)
    for ext in ('png', 'pdf'):
        fig.savefig(output / f'comparison.{ext}', dpi=180)
    plt.close(fig)


def compare(args):
    author = json.loads((args.author_dir / 'metrics.json').read_text())
    with np.load(args.output / 'shots.npz', allow_pickle=False) as shots:
        assert shots['round_limits'].tolist() == [1, 2, 3]
        fresh = summarize(shots['filling_fraction'], shots['n_targets'])
    assert np.array_equal(author['bin_edges_pct'], BINS)
    deltas = []
    for paper, local in zip(author['groups'], fresh['groups']):
        counts = local['counts'] - np.asarray(paper['counts'])
        deltas.append(dict(num_rounds=local['num_rounds'], bin_delta_shots=counts,
                           below_85_delta_shots=local['below_85_pct'] - paper['below_85_pct'],
                           mean_delta_pp=local['mean_pct'] - paper['mean_pct'],
                           full_delta_shots=local['full_shots'] - paper['full_shots']))
    dump(args.output / 'metrics.json', fresh)
    dump(args.output / 'comparison.json', dict(paper=author, simulation=fresh, local_minus_paper=deltas))
    plot(author, fresh, args.output)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    cmds = parser.add_subparsers(dest='mode', required=True)
    archive = cmds.add_parser('author-data')
    archive.add_argument('--source', type=Path, required=True)
    archive.set_defaults(func=extract)
    comparison = cmds.add_parser('compare')
    comparison.add_argument('--author-dir', type=Path, required=True)
    comparison.set_defaults(func=compare)
    for sub in (archive, comparison):
        sub.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    args.func(args)
