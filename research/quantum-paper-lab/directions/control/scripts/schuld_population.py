"""Bound mean error over every 80/20 split of the two Table 2 feature-map tasks."""
import argparse
import csv
import json
from math import comb, fsum
from pathlib import Path

import numpy as np

import schuld_iris as iris

CIRCLES = (Path(__file__).resolve().parents[3] /
           'docs/comparisons/quantum-interference-classifier/results.json')
SCALE = 1024
HELD = 19  # The current query is already in the 20-point test set.


def counts(weights, held):
    """Count subsets by size and rounded total vote, once per class."""
    if len(weights) > 50 or not np.all(np.isfinite(weights)) or not np.all(
            (-1e-12 <= weights) & (weights <= 1 + 1e-12)):
        raise ValueError('expected at most 50 unit-range votes per class')
    bins = np.rint(weights * SCALE).astype(int)
    # Each class has at most 2^50 subsets. Never store cross-class totals in int64.
    hist = [np.zeros(k * SCALE + 1, dtype=np.int64) for k in range(held + 1)]
    hist[0][0] = 1
    for i, w in enumerate(bins):
        for k in range(min(held, i + 1), 0, -1):
            prev = hist[k-1]
            hist[k][w:w+len(prev)] += prev
    if any(int(row.sum()) != comb(len(weights), k) for k, row in enumerate(hist)):
        raise ArithmeticError('incomplete class histogram')
    return hist


def errors(own, other, held=HELD):
    """Count definite and possible mistakes conditional on each test class count."""
    a, b = counts(own, held), counts(other, held)
    total = round(SCALE * (fsum(own) - fsum(other)))
    # The rounded total and each removed vote contribute at most half a bin.
    # Include both endpoints as uncertain, even for a tie.
    radius = (held + 1) // 2
    for k in range(held+1):
        x = np.flatnonzero(a[k])
        prefix = np.cumsum(b[held-k])
        ways = comb(len(own), k) * comb(len(other), held-k)

        def above(minimum):
            """Sum counts with rounded held-out difference x - y >= minimum."""
            ix = x[x >= minimum]
            terms = prefix[np.minimum(ix-minimum, len(prefix)-1)]
            # Convert before multiplication. C(99,19) exceeds 64-bit integers.
            return sum(i*j for i, j in zip(a[k][ix].tolist(), terms.tolist()))

        low, high = above(total+radius+1), above(total-radius)
        if not 0 <= low <= high <= ways:
            raise ArithmeticError('invalid error bounds')
        yield k, low, high, ways


def population(v):
    """Average over test queries and all compatible splits, including imbalanced ones."""
    if v.shape[0] != 100 or not np.allclose((v*v).sum(1), 1, atol=1e-12, rtol=0):
        raise ValueError('expected 100 unit vectors in class order')
    w = (1 + v @ v.T) / 2
    labels = np.arange(100) // 50
    rows = []
    minima = []
    for i, votes in enumerate(w):
        own = votes[(labels == labels[i]) & (np.arange(100) != i)]
        other = votes[labels != labels[i]]
        strata = list(errors(own, other))
        # Even allowing a different training set per query cannot yield less
        # than its 80 smallest contributions to the acceptance rate.
        minima.append(float(np.sort(np.r_[own, other])[:80].mean()))
        for split in ('random', 'balanced'):
            if split == 'random':
                lo, hi, n = (sum(r[j] for r in strata) for j in (1, 2, 3))
                p = (own.sum()+other.sum())/99
            else:
                _, lo, hi, n = strata[9]  # 10 held out per class, query included
                p = (own.mean()+other.mean())/2
            rows.append(dict(split=split, query=i, lower_count=lo, upper_count=hi,
                             selections=n, expected_acceptance=float(p),
                             min_unrestricted_acceptance=minima[-1]))
    stats = {}
    for split, size in [('random', comb(100, 20)), ('balanced', comb(50, 10)**2)]:
        group = [r for r in rows if r['split'] == split]
        n = sum(r['selections'] for r in group)
        if n != 20*size:
            raise ArithmeticError('missing predictions')
        stats[split] = dict(splits=size, predictions=n,
                           error=[sum(r[f'{side}_count'] for r in group)/n for side in ('lower','upper')],
                           p_acc=fsum(r['expected_acceptance'] for r in group)/100)
    stats['any_split_p_acc_lower'] = fsum(sorted(minima)[:20])/20
    return stats, rows


def contributions(rows):
    """Rank Iris queries after scoring, without dropping any rows or changing the training set."""
    by_row = {}
    for r in rows:
        if (r['task'], r['split']) == ('iris23', 'random'):
            group = by_row.setdefault(r['query']+51, {})
            group[r['mode']] = [r[key]/r['selections'] for key in ('lower_count', 'upper_count')]
    diffs = []
    for i, row in by_row.items():
        a, b = row['linear'], row['map_first']
        diffs.append(dict(uci=i, linear=a, mapped=b, change=[b[0]-a[1], b[1]-a[0]]))
    diffs.sort(key=lambda r: r['change'][0], reverse=True)

    def share(group):
        # Each row has weight 1/100. Express its contribution in percentage points.
        return [fsum(r['change'][j] for r in group) for j in (0,1)]

    return dict(largest_three=diffs[:3], three_pp=share(diffs[:3]), remaining_pp=share(diffs[3:]))


def plot(result, path):
    """Show the all-split error bounds and the largest individual changes in risk."""
    import matplotlib.pyplot as plt
    from matplotlib.ticker import PercentFormatter
    table = result['tasks']['iris23']
    fig, (a, b) = plt.subplots(1, 2, figsize=(11.6, 4.2), layout='constrained')
    fig.suptitle('Iris classes 2 and 3   /   All equally likely 80:20 splits', weight='bold', fontsize=15)
    for ax in (a,b):
        ax.spines[['top','right','left']].set_visible(False)
        ax.grid(axis='x', color='#e1e7ed')
        ax.set_axisbelow(True)
        ax.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
        ax.tick_params(length=0, pad=6)
        ax.set_ylim(-.58, 2.78)
    colors = ['#275e87', '#c05730', '#674e93']
    for y, (mode, color) in enumerate(zip(iris.MODES, colors)):
        lo, hi = table[mode]['random']['error']
        a.barh(2-y, lo, color=color, height=.33)
        a.barh(2-y, hi-lo, left=lo, color='#333a44', height=.33)
        a.text(hi+.016, 2-y, f'{100*lo:.2f}–{100*hi:.2f}%', va='center', fontsize=10)
    a.set_yticks([2,1,0], ['Baseline', 'Map first', 'Two copies'])
    a.set(xlim=(0,.83), xlabel='Mean test error', title='Bounds over all splits')
    for j, row in enumerate(result['iris_diagnostic']['largest_three']):
        x, y = np.mean(row['linear']), np.mean(row['mapped'])
        b.hlines(2-j, x, y, lw=2, color='#99abb9')
        for k, val in enumerate((x,y)):
            b.scatter(val, 2-j, s=68, zorder=3, color=colors[k])
            b.text(val, 2-j+.22, f'{100*val:.1f}%', ha='center', color=colors[k], fontsize=10)
    b.set_yticks([2,1,0], [f"UCI {r['uci']}" for r in result['iris_diagnostic']['largest_three']])
    b.set(xlim=(-.055,1.05), xlabel='Error conditional on testing this flower', title='Largest increases after mapping first')
    fig.text(.5, -.05, 'Points show midpoints of counting bounds. Blue = baseline, orange = map before standardizing.',
             ha='center', fontsize=10, color='#435766')
    fig.savefig(path, bbox_inches='tight', dpi=145)
    plt.close(fig)


def run(output, draw=False):
    """Keep the paper-budget simulation separate from the all-split expectation."""
    circles = json.loads(CIRCLES.read_text())['fig4_left_centers_relative_to_origin_pdf_units']
    result = dict(scale=SCALE, held=HELD, tasks={})
    records = []
    for task, x in [('iris23', iris.iris()), ('circles', np.array(circles))]:
        table = result['tasks'][task] = {}
        for mode in iris.MODES:
            v = iris.encode(x, np.arange(100), mode)
            table[mode], rows = population(v)
            records.extend(dict(task=task, mode=mode, **r) for r in rows)
            if mode == 'linear':
                continue
            for scheme in ('random', 'balanced'):
                base = table['linear'][scheme]['error']
                cell = table[mode][scheme]
                lo, hi = cell['error']
                cell['change'] = [lo-base[1], hi-base[0]]
        print(task, {k: v['random']['error'] for k,v in table.items()}, flush=True)
    result['iris_diagnostic'] = contributions(records)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')
    with output.with_name('queries.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(records[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(records)
    if draw:
        plot(result, output.with_name('comparison.png'))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--plot', action='store_true')
    args = p.parse_args()
    run(args.output, args.plot)
