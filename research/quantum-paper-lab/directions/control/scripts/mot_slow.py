"""Fig. 5a slow drifts, with explicit deployment files and a strict 110,000-episode comparison."""
import argparse
import json
import math
from pathlib import Path

import numpy as np

from mot_timing import RATES, save_csv
from mot_fig5a_compare import load_paper, smooth

ROOT = Path(__file__).resolve().parents[1] / 'results'
OUT = ROOT / 'mot-slow-20261226'
GRID = np.arange(31000, 140001, 1000)
EPISODES = np.arange(30001, 140001)


def trace(directory, mode, rate):
    """Reject partial, out-of-order or mislabelled deployments before smoothing."""
    metrics = json.loads((directory/'metrics.json').read_text())
    cfg = metrics['config']
    if (metrics['status'] != 'passed' or metrics['completed_episodes'] != EPISODES[-1]
            or metrics['gradient_updates'] != 139000 or metrics['rate_Gamma_per_1e4'] != rate
            or cfg['rate_Gamma_per_1e4'] != rate or cfg.get('offset_mode', 'add') != mode
            or cfg['initial_episodes'] != 30000 or cfg['seed'] != 42
            or cfg['exploration'] or not cfg['learning']):
        raise ValueError(f'incomplete or wrong deployment: {directory.name}')
    rewards = np.empty(len(EPISODES))
    with (directory/'deployment.jsonl').open() as f:
        for i, (ep, line) in enumerate(zip(range(30001, 140001), f, strict=True)):
            row = json.loads(line)
            drift = min(5, max(-5, rate*(ep-30000)/10000))*6.063
            total = drift + (row['random_offset_MHz'] if mode == 'add' else 0)
            if (row['episode'] != ep or row['rate'] != rate or row['updates'] != ep-1000
                    or not math.isclose(row['total_offset_MHz'], total, rel_tol=0, abs_tol=1e-11)
                    or not math.isclose(row['drift_MHz'], drift, rel_tol=0, abs_tol=1e-11)
                    or not math.isfinite(row['reward'])):
                raise ValueError(f'{directory.name} invalid row at {ep}')
            rewards[i] = row['reward']
    return rewards


def longest_zero(rewards):
    edges = np.flatnonzero(np.diff(np.r_[False, rewards == 0., False]))
    if not len(edges):
        return None
    a, b = max(edges.reshape(-1, 2), key=lambda pair: pair[1]-pair[0])
    return [int(EPISODES[a]), int(EPISODES[b-1]), int(b-a)]


def ratio(numer, denom):
    ok = np.isfinite(denom) & (denom > 0)
    return np.divide(numer, denom, out=np.full(len(numer), np.nan), where=ok)


def summary(x, y):
    valid = np.isfinite(y)
    i = np.nanargmin(y) if valid.any() else None
    return dict(minimum=float(y[i]) if i is not None else None,
                at=int(x[i]) if i is not None else None,
                end=float(y[-1]) if valid[-1] else None, undefined=int(sum(~valid)))


def folder(mode, rate, slow_date):
    prefix = 'mot-fig5a-rep-r' if mode == 'replace' else 'mot-fig5a-r'
    date = slow_date if mode == 'replace' and abs(rate)==.33 else '20261224'
    return ROOT/f'{prefix}{rate:g}-{date}'


def compare(mode, paper, slow_date='20261226', rates=RATES):
    """All 110 fixed points are kept, including those with undefined ratios."""
    index = GRID - EPISODES[0]
    reference = trace(folder(mode, 0., slow_date), mode, 0.)
    base = smooth(reference)
    # Long window is a density diagnostic only. Never treat training as evaluation.
    wide = smooth(reference, 32*210)
    zero = np.array([paper['0.0'][ep] for ep in GRID])
    rows, result = [], {}
    for rate in rates:
        path = folder(mode, rate, slow_date)
        raw = reference if rate == 0 else trace(path, mode, rate)
        local = ratio(smooth(raw), base)
        grid = local[index]
        target = ratio(np.array([paper[str(rate)][ep] for ep in GRID]), zero)
        orig, measured = summary(GRID, target), summary(GRID, grid)
        entry = dict(directory=path.name, longest_raw_zero=longest_zero(raw),
                     paper=orig, local=measured, all_episodes=summary(EPISODES,local))
        for key in ('minimum','end'):
            value = measured[key]
            entry[key+'_difference'] = value-orig[key] if value is not None else None
        if abs(rate)==.33:
            broad = ratio(smooth(raw, 32*210), wide)
            entry['wide_grid'] = summary(GRID, broad[index])
            if measured['minimum'] is not None and measured['minimum'] < orig['minimum']:
                entry['passes'] = False
            else:
                entry['passes'] = None if measured['undefined'] else True
        result[str(rate)] = entry
        for ep, target_y, y in zip(GRID, target, grid):
            rows.append([mode, rate, ep, target_y, y if np.isfinite(y) else '',
                         y-target_y if np.isfinite(y) else ''])
    return rows, result


def plot(rows, path):
    """Keep large ratios visible and break the line wherever the denominator vanishes."""
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(2, 1, figsize=(10.4, 6.7), sharex=True, sharey=True)
    fig.subplots_adjust(left=.09, right=.965, bottom=.12, top=.84, hspace=.25)
    fig.text(.085, .94, 'Slow detuning drift   /   Fig. 5a', weight='bold', size=16)
    fig.text(.085, .897, 'Relative to zero drift at each episode   ·   Log scale   ·   Gaps mark undefined ratios',
             color='#45566b', size=10)
    for ax, rate in zip(axes, (.33, -.33)):
        ax.set_yscale('log')
        ax.set_axisbelow(True)
        ax.set_ylim(.015, 16)
        ax.set_yticks([.02,.05,.1,.25,.5,1,2,5,10], ['.02','.05','.1','.25','.5','1','2','5','10'])
        ax.minorticks_off()
        ax.tick_params(length=0, pad=6, labelsize=9)
        ax.grid(axis='y', color='#dde4e8', linewidth=.65)
        ax.spines[:].set_visible(False)
        ax.set_xlim(30, 141)
        ax.set_title(f'{rate:+.2f} Γ / 10,000 episodes', loc='left', size=11, weight='bold')
        for mode, col, label, color in [('add', 4, 'Add', '#167c7b'),
                                         ('replace', 4, 'Replace', '#bc4827'),
                                         ('add', 3, 'Paper height', '#162539')]:
            y = [r[col] if r[col] != '' else np.nan for r in rows if r[0]==mode and r[1]==rate]
            ax.plot(GRID/1000, y, label=label, color=color, linewidth=1.6 if col==4 else 2)
    axes[0].legend(loc='lower right', bbox_to_anchor=(1, 1.02), ncol=3, frameon=False, fontsize=9)
    axes[1].set_xlabel('Total episodes (thousands)', labelpad=10)
    fig.savefig(path, dpi=140)
    plt.close(fig)


def run(out, slow_date):
    out.mkdir(exist_ok=True, parents=True)
    paper = load_paper(ROOT/'mot-fig5a-20261211/drift-and-paper-curves.csv')
    rows, result = [], {}
    for mode in ['add','replace']:
        subset, result[mode] = compare(mode, paper, slow_date)
        rows.extend(subset)
    save_csv(out/'comparison.csv', 'mode rate episode paper local diff', rows)
    plot(rows, out/'comparison.png')
    result.update(window=32, sensitivity_window=32*210, paper_reproduced=False)
    (out/'metrics.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=OUT)
    parser.add_argument('--slow-date', default='20261226', help='directory date of replacement ±0.33 runs')
    args = parser.parse_args()
    run(args.output, args.slow_date)
