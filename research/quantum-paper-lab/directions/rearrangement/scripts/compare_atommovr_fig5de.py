"""Compare AtomMovr Fig. 5d/e on the author notebook's exact display slices."""
import argparse
import ast
import csv
import json
from pathlib import Path
import shutil
import sys

from run_atommovr_fig5de import ALGOS, LAYOUTS, PROBS
from run_atommovr_fig4 import COMMIT, dump, now, np, sha

ARCHIVE = 'fig5de_260513.nc'
DIGEST = '1b64799d31b4caf2e30ac34aefb4a614c1e4ac91e1f3c058989f260aa44a8314'
SHOTS = 400
SHAPE = (len(ALGOS), len(LAYOUTS), len(PROBS))


def metrics(identity, count, mean_ms, sufficient):
    assert count.shape == mean_ms.shape == sufficient.shape == SHAPE
    np.testing.assert_array_equal(np.isfinite(mean_ms), count > 0)
    assert ((count >= 0) & (count <= SHOTS)).all() and np.all(mean_ms[count > 0] > 0)
    return dict(identity=identity, array_order='algorithm, layout, loading probability',
                algorithms=ALGOS, layouts=LAYOUTS, probabilities=PROBS, shots_per_cell=SHOTS,
                successes=count, failures=SHOTS-count, success_rate=count/SHOTS,
                mean_success_time_ms=mean_ms, upstream_sufficient_rate=sufficient,
                time_note='Mean physical time conditional on full success. Undefined with zero successes.')


def author_data(source, out):
    import xarray as xr
    if sha(source) != DIGEST:
        raise ValueError('Fig. 5d/e archive hash mismatch')
    with xr.open_dataset(source) as dataset:
        assert dataset['algorithm'].values.tolist() == ALGOS
        assert dataset['target'].values.tolist() == ['Custom0', 'Custom1', 'Custom2']
        for label, expected in [('sys size', [20]), ('error model', ['ZeroNoise']), ('num rounds', [1])]:
            assert dataset[label].values.tolist() == expected
        dims = ('algorithm', 'target', 'physical params')
        ds = dataset.isel({'sys size':0, 'error model':0, 'num rounds':0}).transpose(*dims)
        counts = np.empty(SHAPE, dtype=int)
        for k in np.ndindex(SHAPE):
            fractions = np.array(ast.literal_eval(ds['filling fraction'].values[k]))
            targets = np.array(ast.literal_eval(ds['n targets'].values[k]))
            assert fractions.shape == targets.shape == (SHOTS,) and np.all(targets == 100)
            assert ((fractions >= 0) & (fractions <= 1)).all()
            counts[k] = np.count_nonzero(fractions == 1)
        np.testing.assert_array_equal(ds['success rate'].values, counts/SHOTS)
        data = metrics('author_data_recalculation', counts, ds['time'].values*1000, ds['sufficient rate'].values)
    out.mkdir(exist_ok=True, parents=True)
    dest = out/ARCHIVE
    if dest.resolve() != source.resolve():
        shutil.copyfile(source, dest)
    dump(out/'metrics.json', data)
    dump(out/'run.json', dict(status='passed', exit_code=0, run_format='standalone',
        scope='AtomMovr Fig. 5d/e published archive, counts and conditional mean times.',
        identity=data['identity'], paper_reproduced=False, command=[sys.executable, *sys.argv],
        completed_at=now(), source_file=ARCHIVE, source_sha256=DIGEST, upstream_commit=COMMIT,
        source_url=f'https://raw.githubusercontent.com/bernienlab/atommovr/{COMMIT}/data/{ARCHIVE}',
        archived_evaluations=counts.size*SHOTS, new_simulation_shots=0))


def time_slice(algo, layout):
    # Cell 44, including the special right endpoint of the ParHungarian zones curve.
    return slice(4, -4 if (algo, layout) == (1, 2) else None)


def draw(paper, fresh, out):
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    from matplotlib.ticker import PercentFormatter, ScalarFormatter, NullFormatter
    fig, axes = plt.subplots(2, 3, figsize=(13.1, 7.1), layout='constrained')
    x = 100*np.asarray(PROBS)
    colors = ['#126c85', '#a54d20']
    for layout, label in enumerate(['Checkerboard', 'Horizontal stripes', 'Separate zones']):
        axd, axe = axes[:, layout]
        axd.set_title(label, loc='left', weight='bold')
        for dataset, marker, style in [(paper, 'o', '-'), (fresh, 'x', '--')]:
            axd.plot(x, dataset['upstream_sufficient_rate'][0,0]*100, color='#333333',
                     ls=':' if marker == 'o' else '-.', lw=1, zorder=4, alpha=.65)
            for algo, color in enumerate(colors):
                counts = dataset['successes'][algo, layout]
                y = counts*100/SHOTS
                axd.errorbar(x, y, yerr=y/np.sqrt(SHOTS), fmt=marker, ls=style,
                             color=color, ms=5 if marker=='o' else 4, mfc='none', lw=.95, elinewidth=.55)
                s = time_slice(algo, layout)
                y = dataset['mean_success_time_ms'][algo, layout,s]
                n = counts[s]
                bars = np.divide(y, np.sqrt(n), out=np.full_like(y, np.nan), where=n>0)
                axe.errorbar(x[s], y, yerr=bars, fmt=marker, ls=style, color=color, mfc='none',
                             ms=5 if marker=='o' else 4, lw=.95, elinewidth=.55)
        axd.set_ylim(-4, 109)
        axd.set(xlim=(6,104), xticks=[10,25,50,75,100], yticks=[0,25,50,75,100])
        axd.yaxis.set_major_formatter(PercentFormatter(100))
        axe.set(xscale='linear', yscale='log', xlim=(24,103), xticks=[25,50,75,100],
                ylim=(27,255), yticks=[30,50,100,200], xlabel='Initial loading (%)')
        axe.yaxis.set_major_formatter(ScalarFormatter())
        axe.yaxis.set_minor_formatter(NullFormatter())
        for ax in (axd, axe):
            ax.grid(axis='y', alpha=.2)
    axes[0,0].set_ylabel('5d   Full target success')
    axes[1,0].set_ylabel('5e   Mean time on success (ms)')
    handles = [Line2D([], [], color=c, label=l) for c,l in zip(colors,['InsideOut','ParHungarian'])]
    handles += [Line2D([],[],color='#333',ls=ls,marker=m,mfc='none',label=l)
                for ls,m,l in [('-','o','Paper archive'),('--','x','Fresh simulation'),
                               (':',None,'Supply (paper)'),('-.',None,'Supply (fresh)')]]
    fig.legend(handles=handles, loc='outside lower center', ncol=6, frameon=False)
    fig.suptitle('AtomMovr Fig. 5d/e    |    400 trials per point', fontsize=16)
    fig.savefig(out/'comparison.png',dpi=165)
    fig.savefig(out/'comparison.pdf')
    plt.close(fig)


def compare(author, out):
    run = json.loads((out/'run.json').read_text())
    assert run['status'] == 'passed' and run['completed_evaluations'] == 40800
    paper = json.loads((author/'metrics.json').read_text())
    assert paper['identity'] == 'author_data_recalculation'
    for key in ['successes','mean_success_time_ms','upstream_sufficient_rate']:
        paper[key] = np.array(paper[key], dtype=int if key=='successes' else float)
    with np.load(out/'shots.npz') as data:
        for key, labels in [('algorithms', ALGOS), ('layouts', LAYOUTS), ('probabilities', PROBS)]:
            np.testing.assert_array_equal(data[key], labels)
        success = data['filled']==100
        assert success.shape == (*SHAPE, SHOTS)
        count = success.sum(axis=-1)
        summed = np.where(success, data['time_s'], 0.).sum(axis=-1)*1000
        mean = np.divide(summed, count, out=np.full(SHAPE,np.nan), where=count>0)
        fresh = metrics('fresh_simulation', count, mean, data['sufficient_count']/SHOTS)
        fresh['before_moves_sufficient_count'] = (data['species_counts']>=50).all(axis=-1).sum(axis=-1)
    dump(out/'metrics.json', fresh)
    rows = []
    for a, l, p in np.ndindex(SHAPE):
        rc, fc = int(paper['successes'][a,l,p]), int(count[a,l,p])
        rt, ft = paper['mean_success_time_ms'][a,l,p], mean[a,l,p]
        rows.append(dict(algorithm=ALGOS[a], layout=LAYOUTS[l], loading_probability=PROBS[p],
                         paper_successes=rc, fresh_successes=fc, shots_per_cell=SHOTS,
                         paper_success_pct=rc/4, fresh_success_pct=fc/4, delta_success_pp=(fc-rc)/4,
                         paper_time_ms=rt, fresh_time_ms=ft, delta_time_ms=ft-rt,
                         fig5e_in_notebook_slice=p in range(len(PROBS))[time_slice(a,l)]))
    dump(out/'comparison.json', dict(rows=rows, delta='fresh minus paper',
         paper_sufficient_rate=paper['upstream_sufficient_rate'][0,0],
         fresh_sufficient_rate=fresh['upstream_sufficient_rate'][0,0],
         initial_supply_rate=fresh['before_moves_sufficient_count']/SHOTS))
    with (out/'comparison.csv').open('w',newline='') as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        for row in rows:
            writer.writerow({k:'' if isinstance(v, float) and not np.isfinite(v) else v for k,v in row.items()})
    draw(paper, fresh, out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest='mode',required=True)
    archive = modes.add_parser('author-data')
    archive.add_argument('--source',type=Path,required=True)
    comp = modes.add_parser('compare')
    comp.add_argument('--author-dir',type=Path,required=True)
    for sub in (archive, comp):
        sub.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.mode=='author-data':
        author_data(args.source, args.output)
    else:
        compare(args.author_dir, args.output)


if __name__=='__main__':
    main()
