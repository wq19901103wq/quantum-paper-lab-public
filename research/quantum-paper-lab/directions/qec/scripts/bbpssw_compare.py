"""Reproduce Bennett et al., quant-ph/9511027v2, Fig. 1 and Eqs. (7)–(10)."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import re

import numpy as np

from bbpssw import SINGLET, entropy, formation, simulate, step, werner

DATA = Path(__file__).resolve().parents[1] / 'results/bbpssw-20261214'
FIGURE_SHA = '471f884ef935b5a4465d66f31c12729750ca044144b06680219b60057fdbe859'
METHODS = ('DM', 'D0', 'DR', 'E')  # source order
HEIGHT = .618034
ROUNDING = 5e-6
HALF_WIDTH = .002


def vertices(path=None):
    if path is None:
        with (DATA / 'vertices.csv').open() as fp:
            for row in csv.DictReader(fp):
                yield row['method'], float(row['x']), float(row['y'])
        return
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != FIGURE_SHA:
        raise ValueError('Expected purification_figure.ps from quant-ph/9511027v2')
    # The four final paths are the data. Repeated move-to points resume a path.
    for method, path_data in zip(METHODS, raw.decode('latin1').split('.004  w')[-4:]):
        last = None
        for x, y in re.findall(r'^([\d.]+) +([\d.]+) +[mL]$', path_data, re.M):
            point = float(x), float(y)
            if point != last:
                yield method, *point
            last = point


def f_at(x):
    return .5 + .1 * 5**x


def yield_at(y):
    return 10**(3*y/HEIGHT - 3)


def compare(method, x, y):
    paper = yield_at(y)
    value, rounds = simulate(f_at(x), method)

    def intersects(dx, dy):
        # At a curved segment it suffices to bracket the printed ordinate.
        low = simulate(f_at(max(0., x-dx)), method)[0] if dx else value
        high = simulate(f_at(min(1., x+dx)), method)[0] if dx else value
        return min(low, value, high) <= yield_at(y+dy) and max(low, value, high) >= yield_at(y-dy)

    rounded = intersects(ROUNDING, ROUNDING)
    visual = intersects(0, HALF_WIDTH) or intersects(HALF_WIDTH, 0)
    return dict(method=method, x=x, y=y, F=f_at(x), paper=paper, simulation=value,
                delta=value-paper, rounds=rounds, rounded=bool(rounded), visual=bool(visual))


def formula_checks(f):
    rho = werner(f)
    p, updated = step(rho)
    fid = (SINGLET @ updated @ SINGLET).real
    expected_p = f*f + (2*f*(1-f))/3 + 5*(1-f)**2/9
    expected_fid = (f*f + (1-f)**2/9)/expected_p
    expected_net = 1 + f*math.log2(f) + ((1-f)*math.log2((1-f)/3) if f < 1 else 0)
    net = 1 - entropy(rho)
    t = .5 + math.sqrt(f*(1-f))
    expected_e = -sum(i*math.log2(i) for i in (t, 1-t) if i > 0)
    entanglements, mixture = formation(f)
    return dict(F=f, p_reference=expected_p, p=p, p_delta=p-expected_p,
                F1_reference=expected_fid, F1=fid, F1_delta=fid-expected_fid,
                net_reference=expected_net, net=net, net_delta=net-expected_net,
                E_reference=expected_e, E=entanglements.mean(),
                E_max_error=max(abs(entanglements-expected_e)),
                mixture_max_error=np.max(abs(mixture-rho)))


def root(func, target):
    lo, hi = .5, 1.
    for _ in range(55):
        mid = (lo+hi)/2
        if func(mid) < target:
            lo = mid
        else:
            hi = mid
    return (lo+hi)/2


def frame(rows):
    """Post-hoc diagnostics. Never replace the direct comparisons at the frame."""
    diagnostics = {}
    for method in METHODS:
        start = next(row for row in rows if row['method'] == method)
        if method == 'D0':
            # The left sample has nonpositive net yield, so a log segment
            # cannot be reconstructed. Compare the printed onset and y=.001.
            x = math.log((.8107-.5)/.1, 5)
            crossing = root(lambda f: simulate(f, method)[0], .001)
            diagnostics[method] = dict(x_print=start['x'], x_from_text_threshold=x,
                                       x_delta=x-start['x'], F_at_001=crossing,
                                       x_at_001=math.log((crossing-.5)/.1, 5))
            continue
        # Visible x values suggest a coarse grid 1-F = j*0.49/24.
        j = 17 if method == 'DR' else 20
        f1, f2 = (1-k*.49/24 for k in (j, j-1))
        x1, x2 = (math.log((f-.5)/.1, 5) for f in (f1, f2))
        y1, y2 = (HEIGHT*(1+math.log10(simulate(f, method)[0])/3) for f in (f1, f2))
        if method == 'DR':
            coord, clipped = 'x', x1-y1*(x2-x1)/(y2-y1)
        else:
            coord, clipped = 'y', y1-x1*(y2-y1)/(x2-x1)
        diagnostics[method] = dict(F1=f1, F2=f2, axis=coord, printed=start[coord],
                                   clipped=clipped, delta=clipped-start[coord])
    return diagnostics


def summarize(rows, checks):
    curves = {}
    for method in METHODS:
        subset = [r for r in rows if r['method'] == method]
        curves[method] = dict(points=len(subset), rounded=sum(r['rounded'] for r in subset),
                              visual=sum(r['visual'] for r in subset),
                              max_abs_delta=max(abs(r['delta']) for r in subset))
    threshold = root(lambda f: 1-entropy(werner(f)), 0.)
    errors = {k: max(abs(r[k]) for r in checks)
              for k in ('p_delta', 'F1_delta', 'net_delta', 'E_max_error', 'mixture_max_error')}
    p_min = min(r['p'] for r in checks)
    analytic = (max(errors.values()) <= 1e-12 and abs(threshold-.8107) <= 5e-5
                and p_min >= 5/9 - 1e-12)
    visual = all(r['visual'] for r in rows)
    return dict(paper_reproduced=bool(analytic and visual), figure1_all_visual=bool(visual),
                points=len(rows), curves=curves, formula_points=len(checks),
                formulas_pass=bool(analytic), max_absolute_errors=errors,
                threshold=threshold, threshold_delta=threshold-.8107,
                min_success=p_min, min_success_delta=p_min-5/9,
                half_width=HALF_WIDTH, rounding=ROUNDING, frame_diagnostics=frame(rows))


def plot(rows, out):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FixedLocator, FormatStrFormatter, NullFormatter

    colors = {'D0': '#6c54a3', 'DR': '#097c7c', 'DM': '#cf591f', 'E': '#345580'}
    fig, (ax, zoom) = plt.subplots(1, 2, figsize=(10, 4.7), width_ratios=(1.6, 1),
                                   layout='constrained')
    for method, color in colors.items():
        points = [r for r in rows if r['method'] == method]
        f = np.linspace(.6, 1., 801)
        if method == 'D0':
            f = np.unique(np.r_[f, np.linspace(.81071, .812, 101)])
        values = np.array([simulate(t, method)[0] for t in f])
        ax.loglog(f-.5, np.ma.masked_less_equal(values, 0), color=color, lw=1.8, label=method)
        ax.scatter([p['F']-.5 for p in points], [p['paper'] for p in points], s=22,
                   facecolor='none', edgecolor=color, linewidth=.9, clip_on=False)
    ax.set(xlim=(.1, .5), ylim=(.001, 1.), xlabel='Singlet fraction F − 0.5',
           ylabel='Entanglement per input pair', title='Fig. 1   Lines: simulation  /  Circles: paper')
    ax.xaxis.set_major_locator(FixedLocator([.1, .2, .3, .4, .5]))
    ax.xaxis.set_major_formatter(FormatStrFormatter('%.1f'))
    ax.xaxis.set_minor_formatter(NullFormatter())
    ax.legend(loc='upper left', ncol=2, frameon=False)

    start = next(r for r in rows if r['method'] == 'DM')
    f = np.linspace(1-20*.49/24, 1-19*.49/24, 200)
    xx = np.log((f-.5)/.1)/math.log(5)
    yy = [HEIGHT*(1+math.log10(simulate(t, 'DM')[0])/3) for t in f]
    zoom.axvline(0, color='#aab0b9', linewidth=1)
    zoom.plot(xx, yy, c=colors['DM'], lw=2, label='Direct DM')
    zoom.plot(xx[[0, -1]], [yy[0], yy[-1]], '--', color='#284763', label='Inferred chord')
    zoom.errorbar(0, start['y'], yerr=HALF_WIDTH, fmt='o', mfc='white', c='black',
                  capsize=4, label='Paper ± half width')
    zoom.set(xlim=(-.018, .025), ylim=(.052, .079), xlabel='Plot coordinate x',
             ylabel='Plot coordinate y', title='DM at the left edge (F = 0.6)')
    zoom.legend(loc='upper left', frameon=False, fontsize=9)
    for panel in (ax, zoom):
        panel.grid(alpha=.17)
        panel.spines[['top', 'right']].set_visible(False)
    fig.savefig(out / 'figure1.png', dpi=170)
    plt.close(fig)


def write_csv(path, rows):
    with path.open('w', newline='') as fp:
        writer = csv.DictWriter(fp, fieldnames=rows[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--figure', type=Path, help='purification_figure.ps from arXiv v2')
    dest = parser.add_mutually_exclusive_group(required=True)
    dest.add_argument('--out', type=Path)
    dest.add_argument('--output', type=Path, help='Path to metrics.json')
    args = parser.parse_args()
    if args.output:
        args.out = args.output.parent
    args.out.mkdir(parents=True, exist_ok=True)
    points = list(vertices(args.figure))
    write_csv(args.out / 'vertices.csv', [dict(method=m, x=x, y=y) for m, x, y in points])
    rows = [compare(*point) for point in points]
    write_csv(args.out / 'figure1.csv', rows)
    checks = [formula_checks(i/200) for i in range(100, 201)]
    write_csv(args.out / 'formulas.csv', checks)
    examples = []
    for f in (.6, .8, .9):
        for method in METHODS:
            value, n = simulate(f, method)
            examples.append(dict(F=f, method=method, value=value, rounds=n))
    write_csv(args.out / 'examples.csv', examples)
    metrics = summarize(rows, checks)
    (args.output or args.out / 'metrics.json').write_text(json.dumps(metrics, indent=2, allow_nan=False)+'\n')
    print(json.dumps(metrics, indent=2))
    plot(rows, args.out)


if __name__ == '__main__':
    main()
