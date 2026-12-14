"""Reproduce the additional four-level curves in quant-ph/0309133v2."""
import argparse
from collections import defaultdict
import csv
from functools import lru_cache
import json
from pathlib import Path

import numpy as np

from boozer_curves import PANELS, LOG_Y, display, full_scale, extract
from boozer_laser import I3_POINTS, semiclassical_state
from boozer_scaling import solve
from read_optics_curves import write_csv

ARCHIVE = Path(__file__).resolve().parents[1]/'results/boozer-scaling-20261215'


def grid(panel):
    if panel.startswith('2'):
        return np.arange(1, 21) / (10 if panel[-1] in 'ac' else 2)
    if panel == '4d':
        return [1, 2, 3, *range(5, 101, 5)]
    if panel.startswith('4'):
        return np.arange(1, 21)/20
    if panel[0] in '56':
        return sorted((*I3_POINTS, 4, 6, 7, 8, 9))
    if panel[0] == '9':
        return np.geomspace(.025, 9.9, 41)
    end = 28 if panel == '11a' else 21
    return np.arange(-end, end+1)


def reference(path):
    curves = defaultdict(list)
    with path.open() as stream:
        for panel, name, x, y in list(csv.reader(stream))[1:]:
            curves[panel, name].append((float(x), float(y)))
    return {key: np.transpose(rows) for key, rows in curves.items()}


def interpolate(curves, panel, name, x):
    xs, ys = curves[panel, name]
    if not xs[0] <= x <= xs[-1]:
        return None
    if panel.startswith('9'):
        xs, x = np.log10(xs), np.log10(x)
    y = np.interp(x, xs, display(panel, ys))
    return 10**y if panel in LOG_Y else y


def conditions(panel, name, x):
    if panel.startswith('11'):
        return float(name), .5 if panel == '11b' else 3., 1.
    if panel.startswith('9'):
        return 3., 3., x**-2
    f = {'4a': 2500, '4b': 100, '5': 2500, '6': 100}
    return x, 2. if panel[0] == '4' else 3., f.get(panel, f.get(panel[0], 1))


def compare(curves, rate):
    convergence = []
    scales = {}

    @lru_cache(None)
    def quantum(i3, i4, f, spectrum=None):
        low, high = (160, 200) if f > 400 else (50, 70) if f > 20 else (12, 16)
        freq = grid(spectrum) if spectrum else None
        a, _ = solve(i3, i4, f, rate, low, freq)
        b, checks = solve(i3, i4, f, rate, high, freq)
        if spectrum:
            for k, values in zip((low, high), (a, b)):
                if spectrum == '11a':
                    # Compute the common scale from the I3=10 run at this cutoff.
                    if i3 == 10:
                        scales[k] = interpolate(curves, '11a', '10', 0)/values['spectrum'][freq == 0][0]
                    factor = scales[k]
                else:
                    factor = 1/values['spectrum'].max()
                values['spectrum'] *= factor
        change = max(np.max(np.abs(b[key]-a[key])) for key in a)
        convergence.append((rate, i3, i4, f, spectrum, low, high, change, *checks.values(),
                            *([] if spectrum else [None])))
        b['Q+1'] = b['Q']+1
        return b

    @lru_cache(None)
    def semiclassical(i3, i4):
        return semiclassical_state(i3, kappa_mhz=rate, i4=i4)

    rows = []
    for panel, settings in PANELS.items():
        names = list(settings[-1])
        if panel == '11a':
            names.reverse()
        for name in names:
            for idx, x in enumerate(grid(panel)):
                i3, i4, f = conditions(panel, name, x)
                paper = interpolate(curves, panel, name, x)
                if panel[0] == '2' or name == 'semiclassical':
                    key = 'normalized' if name == 'semiclassical' else name
                    value = semiclassical(i3, i4)[key]
                elif panel.startswith('11'):
                    value = quantum(i3, i4, f, panel)['spectrum'][idx]
                else:
                    value = quantum(i3, i4, f)[name]
                delta = error = within = None
                status = 'outside'
                if paper is not None:
                    delta = value-paper
                    error = abs(display(panel, value)-display(panel, paper))/full_scale(panel)
                    if panel == '11a' and name == '10' and x == 0:
                        status = 'calibration'
                    else:
                        status, within = 'compared', bool(error <= .02)
                rows.append((panel, name, x, i3, i4, f, rate, paper, value, delta, error, within, status))
    return rows, convergence


def summary(rows, convergence):
    def count(group):
        valid = [r for r in group if r[-1] == 'compared']
        return dict(passed=sum(r[-2] for r in valid), compared=len(valid),
                    outside=sum(r[-1] == 'outside' for r in group),
                    calibration=sum(r[-1] == 'calibration' for r in group),
                    max_error=max(r[-3] for r in valid))
    figures = {p[:-1]: None for p in PANELS}
    for fig in figures:
        figures[fig] = count([r for r in rows if r[0][:-1] == fig])
    change = max(r[7] for r in convergence)
    check = max(x for r in convergence for x in r[8:] if x is not None)
    return dict(total=count(rows), figures=figures,
                panels={p: count([r for r in rows if r[0] == p]) for p in PANELS},
                max_change=change, max_residual=check, converged=bool(change <= 1e-6 and check < 1e-8))


def plot(curves, rows, path):
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(6, 4, figsize=(15, 17), layout='constrained')
    for ax, (panel, spec) in zip(axes.flat, PANELS.items()):
        for name in spec[-1]:
            xs, ys = curves[panel, name]
            color = ax.plot(xs, ys, lw=1.2, label=name)[0].get_color()
            data = [(r[2], r[8]) for r in rows if r[0:2] == (panel, name) and r[7] is not None]
            ax.scatter(*zip(*data), s=11, facecolors='none', edgecolors=color, lw=.8)
        if panel in LOG_Y:
            ax.set_yscale('log')
        if panel.startswith('9'):
            ax.set_xscale('log')
        ax.set_title('Fig. '+panel)
        ax.set_xlabel('offset (MHz)' if panel.startswith('11') else
                      r'$f^{-1/2}$' if panel.startswith('9') else r'$I_3$')
        ax.legend(fontsize=8, framealpha=.7)
        ax.grid(alpha=.15)
    for ax in axes.flat[len(PANELS):]:
        ax.remove()
    fig.suptitle('Boozer et al.   |   Four-level model   |   lines: PDF   •   circles: simulation (4.2 MHz)')
    fig.savefig(path, dpi=145)
    plt.close(fig)


def cutoff_diagnostic(rows, rate, cutoff):
    """Repeat Fig. 5 on a deliberately limited photon basis, post hoc only."""
    output = []
    states = {}
    for panel, name, x, i3, i4, f, _, paper, value, *_ in rows:
        if not panel.startswith('5') or paper is None:
            continue
        if name != 'semiclassical':
            if i3 not in states:
                states[i3] = solve(i3, i4, f, rate, cutoff)[0]
            value = states[i3][name]
        error = abs(value-paper)/full_scale(panel)
        output.append((rate, cutoff, panel, name, i3, paper, value,
                       value-paper, error, bool(error <= .02)))
    return output


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--pdf', type=Path)
    args = parser.parse_args()
    out = args.output.parent
    out.mkdir(parents=True, exist_ok=True)
    ref = ARCHIVE/'reference.csv'
    if args.pdf:
        ref = out/'reference.csv'
        write_csv(ref, 'panel name x paper', extract(args.pdf))
    curves = reference(ref)
    rows, checks, limited = [], [], []
    result = dict(source='quant-ph/0309133v2', paper_reproduced=False, tolerance=.02)
    for key, rate in [('main_4.2', 4.2), ('diagnostic_4.0', 4.)]:
        data, convergence = compare(curves, rate)
        result[key] = summary(data, convergence)
        print(key, result[key]['total'], result[key]['max_change'], flush=True)
        diagnostic = {}
        for cutoff in (30, 40, 49, 50, 60):
            reduced = cutoff_diagnostic(data, rate, cutoff)
            diagnostic[str(cutoff)] = sum(r[-1] for r in reduced)
            limited.extend(reduced)
        result[key]['post_hoc_fig5_passed_by_nmax'] = diagnostic
        rows.extend(data)
        checks.extend(convergence)
        if rate == 4.2:
            plot(curves, data, out/'comparison.png')
    write_csv(out/'cutoffs.csv', 'kappa_MHz nmax panel metric I3 paper value delta full_scale_error within', limited)
    write_csv(out/'comparison.csv', 'panel metric x I3 I4 f kappa_MHz paper value delta full_scale_error within status', rows)
    write_csv(out/'convergence.csv', 'kappa_MHz I3 I4 f spectrum low high max_change trace residual flux negative_part hermiticity time_zero', checks)
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')
    if not all(result[key]['converged'] for key in ('main_4.2', 'diagnostic_4.0')):
        raise ArithmeticError('Increase cutoff or check residuals')


if __name__ == '__main__':
    main()
