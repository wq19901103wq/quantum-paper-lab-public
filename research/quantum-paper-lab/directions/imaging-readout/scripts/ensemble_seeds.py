"""Compare the released and retrained estimators on Anteneh v4, Fig. 5."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np
from scipy.stats import binomtest

from ensemble_holdout import DELTA, PLAN, old_metrics, summarize

SEEDS = tuple(range(260124, 260132))
ARCHIVE = Path(__file__).resolve().parents[1]/'results/ensemble-seeds-20261229'


def compare(values, logged):
    row = summarize(values)
    wins = values[:, :, 1] < values[:, :, 0]
    delta = values[0].mean(0) - logged
    gap = values[0, :, 1]-values[0, :, 0]
    row['win_contribution'] = float(np.minimum(gap, 0).mean())
    row['loss_contribution'] = float(np.maximum(gap, 0).mean())
    row.update(joint=bool(np.all(wins.sum(1) >= 21)), intersection=int(wins.all(0).sum()),
               vs_log=delta.tolist(), within_005=(abs(delta) <= .005).tolist())
    return row


def repeated(rows):
    counts = dict(complete=len(rows), rmse=sum(r['lower_rmse'] >= 21 for r in rows),
                  variance=sum(r['lower_variance'] >= 21 for r in rows),
                  joint=sum(r['joint'] for r in rows))
    if len(rows) == len(SEEDS):
        interval = binomtest(counts['joint'], len(rows)).proportion_ci(.95, method='exact')
        counts['exact_95'] = list(interval)
    return counts


def validate(study, scores):
    trials, members = study['trials'], study['members']
    if len(trials) != 20 or len(members) != 10 or study['condition'] != 'label':
        raise ValueError('incomplete label-noise search')
    for offset, rows in [(0, trials), (100, members)]:
        for j, row in enumerate(rows):
            history = row['validation_rmse']
            if (row['seed'] != study['seed']*1000 + offset+j or not np.isfinite(history).all()
                    or not history or len(history) != row['epochs']
                    or row['updates'] != len(history)*int(np.ceil(32000/row['params']['batch_size']))
                    or (j < 10 and row['stop'] == 'pruned')):
                raise ValueError('inconsistent training trace')
    eligible = [i for i, row in enumerate(trials) if row['stop'] != 'pruned']
    best = min(eligible, key=lambda i: trials[i]['validation_rmse'][-1])
    top = trials[best]
    if best != study['winner'] or any(m['stop'] != 'budget' or m['epochs'] != top['epochs']
                                      or m['params'] != top['params'] for m in members):
        raise ValueError('selection or ensemble duration changed')
    hashes = [m['weights_sha256'] for m in [top, *members]]
    if hashes != scores['weights'] or len(set(hashes)) != 11 or not all(hashes):
        raise ValueError('weights do not match the selected models')
    cost = dict(winner=best, duration=top['epochs'], pruned=20-len(eligible))
    for kind, group in [('search', trials), ('ensemble', members)]:
        for key in ('epochs', 'updates'):
            cost[kind+'_'+key] = sum(m[key] for m in group)
    return cost


def failure_cost(study):
    rows = study['completed']
    failed = study['failure']
    trials = [r for k, r in rows.items() if k.startswith('trial-')]
    members = [r for k, r in rows.items() if k.startswith('member-')]
    is_member = failed['model'].startswith('member-')
    if failed['model'] != (f'member-{len(members):02}' if is_member else f'trial-{len(trials):02}'):
        raise ValueError('interrupted training trace is incomplete')
    cost = dict(completed_trials=len(trials), completed_members=len(members),
                search_epochs=sum(t['epochs'] for t in trials),
                search_updates=sum(t['updates'] for t in trials),
                ensemble_epochs=sum(t['epochs'] for t in members),
                ensemble_updates=sum(t['updates'] for t in members))
    if is_member:
        if len(trials) != 20:
            raise ValueError('ensemble training requires the full search')
        winner = min((i for i, t in enumerate(trials) if t['stop'] != 'pruned'),
                     key=lambda i: trials[i]['validation_rmse'][-1])
        top = trials[winner]
        cost.update(winner=winner, duration=top['epochs'], pruned=sum(t['stop']=='pruned' for t in trials))
        cost['ensemble_epochs'] += failed['epoch']
        cost['ensemble_updates'] += failed['epoch']*int(np.ceil(32000/top['params']['batch_size']))
    return cost


def estimates(scores):
    rmse, var, bias = np.array([[scores[net+'_'+m] for net in ('single', 'ensemble')]
                               for m in ('rmse', 'variance', 'bias')], dtype=float).transpose(0, 2, 1)
    if (rmse.shape != (40, 2) or np.any(var < 0) or np.any(rmse < 0)
            or not np.isfinite([rmse, var, bias]).all()):
        raise ValueError('invalid test values')
    np.testing.assert_allclose(rmse**2, var+bias**2+1e-8, rtol=1e-11, atol=1e-15)
    return np.stack([rmse, var])


def run(archive, output, plot=False):
    search = json.loads((archive/'search.json').read_text())
    scores = json.loads((archive/'scores.json').read_text())
    expected = {f'label-{seed}': seed for seed in SEEDS}
    studies = search['studies']
    if {k: s['seed'] for k, s in studies.items()} != expected:
        raise ValueError('all eight planned seeds are required')
    failures = {k: s['failure'] for k, s in studies.items() if 'failure' in s}
    if set(scores['models']) != set(studies)-set(failures) or scores['n'] != 10000:
        raise ValueError('scores required for every completed search')
    np.testing.assert_allclose(scores['delta'], DELTA, atol=1e-14, rtol=0)
    reference = json.loads(PLAN.read_text())['author_test_rmse']
    logged = np.array([reference['single'], reference['ensemble']])
    old = json.loads(PLAN.with_name('metrics.json').read_text())['records']
    np.testing.assert_allclose([r['delta'] for r in old], DELTA, atol=1e-14, rtol=0)
    bayes = [r['bayes_rmse']['bayes_clean_500'] for r in old]
    values, costs = old_metrics(), {}
    for name in expected:
        if name in failures:
            continue
        test = scores['models'][name]
        costs[name] = validate(studies[name], test)
        values[name] = estimates(test)
    rows = {name: compare(v, logged) for name, v in values.items()}
    interrupted = {k: failure_cost(studies[k]) for k in failures}
    result = dict(author_test_rmse=reference, bayes_rmse=float(np.mean(bayes)), groups=rows,
                  interrupted=interrupted,
                  training=costs, failures=failures, new_seeds=repeated([rows[k] for k in costs]))
    output.parent.mkdir(exist_ok=True, parents=True)
    output.write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')
    with output.with_name('comparison.csv').open('w', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(['model', 'delta', 'bayes_rmse'] + [metric+'_'+key
            for metric in ('rmse', 'variance') for key in ('author_single', 'author_ensemble',
            'single', 'ensemble', 'single_vs_author', 'ensemble_vs_author', 'ensemble_minus_single')])
        for name in costs:
            for i, delta in enumerate(DELTA):
                line = [name, delta, bayes[i]]
                for ref, pair in zip(values['author'][:, i], values[name][:, i], strict=True):
                    line.extend([*ref, *pair, *(pair-ref), pair[1]-pair[0]])
                writer.writerow(line)
    if plot:
        draw(values, output.with_name('comparison.png'))
    return result


def draw(values, path):
    import matplotlib.pyplot as plt
    from matplotlib.colors import ListedColormap
    from matplotlib.patches import Patch

    palette = ['#e6a35c', '#e9edf2', '#087d79']
    fig, axes = plt.subplots(1, 2, figsize=(11, 5.25), sharey=True)
    fig.subplots_adjust(left=.12, right=.935, bottom=.17, top=.76, wspace=.22)
    fig.text(.06, .92, 'Does the ensemble win across detunings?', fontsize=17, weight='bold')
    fig.legend(handles=[Patch(color=c, label=t) for c, t in zip(palette,
               ['Single network lower', 'Tie', 'Ensemble lower'])],
               frameon=False, ncol=3, loc='center left', bbox_to_anchor=(.05, .86))
    names = ['author', *sorted((set(values)-{'author'}) | {f'label-{s}' for s in SEEDS})]
    for k, ax in enumerate(axes):
        signs = np.array([np.sign(values[n][k, :, 0]-values[n][k, :, 1]) if n in values
                          else np.full(40, np.nan) for n in names])
        ax.imshow(signs, aspect='auto', cmap=ListedColormap(palette), vmin=-1, vmax=1,
                  interpolation='nearest')
        ax.set_yticks(range(len(names)), ['Released' if n == 'author' else n[6:] for n in names])
        ax.set_xticks([0, 13, 26, 39], ['0', '0.7', '1.4', '2.1'])
        ax.set_xlabel(r'Detuning $\Delta/\gamma$')
        ax.set_title(['a    RMSE', 'b    Variance of estimates'][k], loc='left', weight='bold', size=11)
        for y in np.arange(.5, len(names)-1, 1):
            ax.axhline(y, linewidth=2.5 if y in (.5, 3.5) else .5, color='white')
        for j, total in enumerate((signs > 0).sum(1)):
            if names[j] not in values:
                ax.text(19.5, j, 'Training failed', va='center', ha='center', color='#8a3342')
                continue
            ax.text(40.4, j, str(total), va='center', color='#075f5d' if total > 20 else '#36424b',
                    weight='bold' if total > 20 else 'normal')
        ax.tick_params(length=0, pad=7)
        ax.spines[:].set_visible(False)
    fig.text(.06, .035, 'Counts show ensemble wins out of 40. Bold counts exceed 20.  '
             'The new searches start at 260124.', size=10)
    fig.savefig(path, dpi=160)
    plt.close(fig)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive', type=Path, default=ARCHIVE)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--plot', action='store_true')
    args = parser.parse_args()
    run(args.archive, args.output, args.plot)
