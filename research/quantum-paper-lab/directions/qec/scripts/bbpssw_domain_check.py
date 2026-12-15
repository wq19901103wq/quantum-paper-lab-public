"""Rebuild Fig. 1 with density matrices and score the original v2 protocol."""
import argparse
from collections import Counter
import json
import math
from pathlib import Path

import bbpssw as gates
from bbpssw_compare import (HALF_WIDTH, HEIGHT, METHODS, ROUNDING, f_at, formula_checks,
                            root, vertices, write_csv, yield_at)


def xy(f, rate):
    return math.log((f - .5) * 10, 5), HEIGHT * (1 + math.log10(rate) / 3)


def sample(method):
    """Use no paper vertices. Bisect in yield before taking logs at an onset."""
    def at(f):
        return float(gates.simulate(f, method)[0])

    def interior(a, b, depth=0):
        f, (x, y) = a
        g, (u, v) = b
        if depth >= 12 or not (0 <= x < u <= 1 and 0 <= y <= HEIGHT and 0 <= v <= HEIGHT):
            return
        h = (f + g) / 2
        z, w = xy(h, at(h))
        if abs(w - (y + (v - y) * (z - x) / (u - x))) > .001:
            mid = h, (z, w)
            yield from interior(a, mid, depth + 1)
            yield z, w
            yield from interior(mid, b, depth + 1)

    previous = None
    for j in range(24, -1, -1):
        f = (2400 - 49*j) / 2400
        rate = at(f)
        if rate <= 0:
            if previous:
                raise ValueError("Unexpected nonmonotone onset")
            continue
        if j < 24 and previous is None:
            if rate < .001:
                raise ValueError("Unbracketed onset on this grid")
            entry = root(at, .001)
            if not (f - 49/2400 <= entry <= f):
                raise ValueError("Entry outside the crossing interval")
            previous = entry, xy(entry, .001)
            yield previous[1]
        current = f, xy(f, rate)
        if previous:
            yield from interior(previous, current)
        yield current[1]
        previous = current


def clip(nodes):
    """Clip the monotone paths to the published log frame."""
    line = []
    for a, b in zip(nodes, nodes[1:]):
        if b[0] < 0 or b[1] < 0:
            continue
        if min(a) < 0:
            t = max(-a[k]/(b[k]-a[k]) for k in (0, 1) if a[k] < 0)
            a = tuple(max(0., x + t*(y-x)) for x, y in zip(a, b))
        if not line:
            line.append(a)
        line.append(b)
    return [(min(1., x), min(HEIGHT, y)) for x, y in line]


def distances(point, line):
    """Closest axis-only distance, and independently the smallest square radius.

    Absolute affine distances change slope at a zero. Their maximum can also
    have minima at equal magnitudes. Test all these breakpoints and endpoints.
    """
    axis = square = math.inf
    for a, b in zip(line, line[1:]):
        x, y = a[0] - point[0], a[1] - point[1]
        dx, dy = b[0] - a[0], b[1] - a[1]
        for t in (0., 1.):
            u, v = abs(x + dx*t), abs(y + dy*t)
            square = min(square, max(u, v))
            if min(u, v) < 1e-14:
                axis = min(axis, max(u, v))
        for i, (r, slope) in enumerate(((x, dx), (y, dy), (x+y, dx+dy), (x-y, dx-dy))):
            if slope and 0 <= (t := -r/slope) <= 1:
                dist = max(abs(x + dx*t), abs(y + dy*t))
                square = min(square, dist)
                if i < 2:
                    axis = min(axis, dist)
    return axis, square


def score(paths, points):
    if Counter(m for m, _, _ in points) != dict(DM=36, D0=26, DR=31, E=21):
        raise ValueError("Incomplete Fig. 1")
    rows = []
    for method, curve in paths.items():
        targets = [(x, y) for m, x, y in points if m == method]
        mids = [((a+c)/2, (b+d)/2) for (a, b), (c, d) in zip(targets, targets[1:])]
        for kind, coords in [('vertex', targets), ('midpoint', mids)]:
            for x, y in coords:
                axis, box = distances((x, y), curve)
                rate, n = gates.simulate(f_at(x), method)
                rows.append(dict(method=method, kind=kind, x=x, y=y, F=f_at(x),
                                 paper=yield_at(y), continuous=rate, rounds=n,
                                 direct_delta=rate-yield_at(y), axis_distance=axis,
                                 visual=axis <= HALF_WIDTH, box_distance=box,
                                 rounded=box <= ROUNDING))
    return rows


def summary(rows, checks):
    result = {}
    for kind in ('vertex', 'midpoint'):
        group = [r for r in rows if r['kind'] == kind]
        result[kind] = dict(count=len(group), visual=sum(r['visual'] for r in group),
                            rounded=sum(r['rounded'] for r in group),
                            max_axis_distance=max(r['axis_distance'] for r in group))
    errors = {k: float(max(abs(r[k]) for r in checks)) for k in
              ('p_delta', 'F1_delta', 'net_delta', 'E_max_error', 'mixture_max_error')}
    threshold = root(lambda f: 1-gates.entropy(gates.werner(f)), 0.)
    minimum = float(min(r['p'] for r in checks))
    analytic = (len(checks) == 101 and max(errors.values()) <= 1e-12
                and abs(threshold - .8107) <= 5e-5 and minimum >= 5/9 - 1e-12)
    result.update(formula_points=len(checks), max_absolute_errors=errors,
                  threshold=threshold, threshold_delta=threshold-.8107,
                  minimum_success=minimum, minimum_delta=minimum - 5/9,
                  half_width=HALF_WIDTH, rounding=ROUNDING,
                  paper_reproduced=analytic and result['vertex']['visual'] == 114)
    return result


def plot(paths, rows, out):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    fig, (left, right) = plt.subplots(1, 2, figsize=(11, 4.6), layout='constrained')
    for method, color in zip(METHODS, ('#c45022', '#7154aa', '#008578', '#27527e')):
        x, y = zip(*paths[method])
        left.plot(x, y, lw=1.65, color=color, label=method)
        group = [r for r in rows if r['method'] == method]
        for kind, marker, fill in [('vertex', 'o', 'white'), ('midpoint', 'x', color)]:
            sub = [r for r in group if r['kind'] == kind]
            if kind == 'vertex':
                left.plot([r['x'] for r in sub], [r['y'] for r in sub], 'o',
                          ms=3.7, color=color, mfc='white', mew=.9, clip_on=False)
            right.plot([r['x'] for r in sub], [1000*r['axis_distance'] for r in sub],
                       marker, ms=4, color=color, mfc=fill, mew=.95,
                       label=kind.title() if method == 'DM' else None)
    left.set(xlim=(0, 1), ylim=(0, HEIGHT), ylabel='Entanglement per input pair',
             title='Fig. 1   Gate simulation and paper vertices')
    left.set_xticks([math.log(i, 5) for i in range(1, 6)], ['0.1','0.2','0.3','0.4','0.5'])
    left.set_yticks([HEIGHT*i/3 for i in range(4)], ['0.001','0.01','0.1','1'])
    left.set_xlabel('Singlet fraction F − 0.5')
    right.axhline(2, ls='--', lw=1.3, color='#263746', label='Half width')
    right.set(title='Distance along the closer axis', xlabel='Plot coordinate x',
              ylabel='Distance in plot units × 1,000')
    for ax in (left, right):
        ax.legend(loc='upper left' if ax == left else 'upper right',
                  frameon=False, ncol=2 if ax == left else 1, fontsize=9)
        ax.grid(alpha=.15)
        ax.spines[['top','right']].set_visible(False)
    fig.savefig(out/'gates.png', dpi=160)
    plt.close(fig)


def run(out, figure=None):
    paths = {m: clip(list(sample(m))) for m in METHODS}
    checks = [formula_checks(i/200) for i in range(100, 201)]
    examples = [dict(F=f, method=m, value=val, rounds=n)
                for f in (.6, .8, .9) for m in METHODS for val, n in [gates.simulate(f, m)]]
    rows = score(paths, list(vertices(figure)))
    metrics = summary(rows, checks)
    out.mkdir(parents=True, exist_ok=True)
    write_csv(out/'gate_points.csv', rows)
    write_csv(out/'gate_nodes.csv', [dict(method=m, x=x, y=y)
                                     for m in METHODS for x, y in paths[m]])
    write_csv(out/'gate_formulas.csv', checks)
    write_csv(out/'gate_examples.csv', examples)
    (out/'gates.json').write_text(json.dumps(metrics, indent=2, allow_nan=False)+'\n')
    plot(paths, rows, out)
    return metrics


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--figure', type=Path, help='v2 purification_figure.ps')
    parser.add_argument('--outdir', required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(run(args.outdir, args.figure)))


if __name__ == '__main__':
    main()
