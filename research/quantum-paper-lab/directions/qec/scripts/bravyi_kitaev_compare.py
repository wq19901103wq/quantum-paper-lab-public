"""Compare two projected channels with Bravyi & Kitaev v2, Figs. 2–3 and §§V–VI."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import platform
import tarfile

import numpy as np

from bravyi_kitaev import distill, fifteen_to_one, five_to_one, threshold, weight_sums

# Name, source plot, horizontal plot origin, vertical range, equations.
PANELS = {
    "T_error": ("graph1.eps", 490, .5, 23),
    "T_success": ("graph2.eps", 574, .2, 22),
    "H_error": ("Fig3.eps", 490, .5, 36),
    "H_success": (None, None, None, 35),
}
GRID = np.linspace(0, .5, 100)
TOL = 1e-12


def paper(e):
    """Equations (22), (23), (35), (36), independent of the projection code."""
    p, t, z = 1 - e, e / (1 - e), 1 - 2 * e
    return dict(T_success=(e**5 + 5*e**2*p**3 + 5*e**3*p**2 + p**5)/6,
                T_error=(t**5 + 5*t**2)/(1 + 5*t**2 + 5*t**3 + t**5),
                H_success=(1 + 15*z**8)/16,
                H_error=(1 - 15*z**7 + 15*z**8 - z**15)/(2*(1 + 15*z**8)))


def vertices(eps, style):
    """Read the gnuplot moveto followed by relative vectors, without executing EPS."""
    lines = eps.split('\n' + style + '\n')[1].splitlines()
    points = []
    for line in lines:
        if line in ('1.000 UL', 'stroke'):
            break
        x, y, command = line.split()
        if command != ('V' if points else 'M'):
            raise ValueError(line)
        points.append([int(x), int(y)])
    if len(points) != len(GRID):
        raise ValueError(f"Expected 100 vertices for {style}, got {len(points)}")
    return np.cumsum(points, axis=0).T


def compare(source, curves, output):
    """Keep the original EPS coordinates, including both no-distillation lines."""
    reference = paper(GRID)
    summary, markers = {}, {}
    with tarfile.open(source) as tar, output.open('w', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(['series', 'epsilon', 'simulation', 'equation', 'formula', 'diff_formula',
                         'x', 'y', 'figure', 'diff_figure', 'tolerance', 'baseline_x', 'baseline_y'])
        for name, (file, x0, ymax, eq) in PANELS.items():
            sim, ref = curves[name], reference[name]
            delta = abs(sim - ref)
            info = summary[name] = dict(max_formula_diff=delta.max(),
                                        formula_matches=int(sum(delta <= TOL)))
            cols = [[''] * 7] * len(GRID)
            if file:
                data = tar.extractfile(file).read()
                eps = data.decode('latin1')
                x, y = vertices(eps, 'LT0')
                target_x = x0 + (6962 - x0) * GRID * 2
                dx = abs(x - target_x)
                fig = markers[name] = (y - 280) * ymax / 4592
                tol = .5 * ymax / 4592 + TOL
                diff = abs(sim - fig)
                peak = int(diff.argmax())
                bx, by = [''] * len(x), [''] * len(x)
                if name.endswith('error'):
                    bx, by = vertices(eps, 'LT1')
                    db = np.maximum(abs(bx - target_x), abs(by - 280 - 4592*GRID*2))
                    info.update(baseline_matches=int(sum(db <= .5 + TOL)),
                                max_baseline_units=db.max())
                info.update(file=file, sha256=hashlib.sha256(data).hexdigest(),
                            max_x_units=dx.max(), tolerance=tol, max_figure_diff=diff[peak],
                            peak_epsilon=GRID[peak], peak_simulation=sim[peak], peak_figure=fig[peak],
                            figure_matches=int(sum((dx <= .5 + TOL) & (diff <= tol))))
                cols = zip(x, y, fig, sim - fig, [tol] * len(x), bx, by)
            for e, a, b, col in zip(GRID, sim, ref, cols, strict=True):
                writer.writerow([name, e, a, eq, b, a - b, *col])
    return summary, markers


def analyze(sums):
    """Locate the fixed point and measure the first nonzero conditional error term."""
    root = threshold(sums)
    order = int(np.flatnonzero(sums[1] > TOL)[0])
    factor = sums[1, order] / sums[:, 0].sum()
    rate = distill(sums, 0)[0] / (sums.shape[1] - 1)
    sides = root + np.array([-1e-6, 0, 1e-6])
    trajectories = {}
    for initial in (.1, .15):
        e = initial
        rows = trajectories[str(initial)] = []
        for _ in range(4):
            ps, out = distill(sums, e)
            rows.append(dict(input=e, success=ps, joint_error=ps*out, error=out))
            e = out
    return dict(weight_sums=sums.tolist(), threshold=root, fidelity=math.sqrt(1-root),
                polarization=1-2*root, crossing_delta=(distill(sums, sides)[1] - sides).tolist(),
                low_error_order=order, coefficient=factor, limiting_yield=rate,
                exponent=math.log(order) / math.log(1/rate), rounds=trajectories)


def plot(curves, markers, results, output):
    """Use the source figure axes and mark the intersections with the identity line."""
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    fig, axes = plt.subplots(2, 2, figsize=(10, 7), sharex=True)
    for col, (kind, size, color) in enumerate([('T', 5, '#006d77'), ('H', 15, '#ad4b18')]):
        ax = axes[0, col]
        ax.set_title(f'{kind}-type   /   {size} to 1', loc='left', weight='bold', color=color)
        ax.plot(GRID, GRID, '--', color='#5c6570', lw=1)
        root = results[kind]['threshold']
        ax.annotate(f'{root:.3%}', (root, root), (.035, .32), color=color,
                    arrowprops=dict(arrowstyle='->', color=color))
        for row, metric in enumerate(['error', 'success']):
            ax = axes[row, col]
            key = kind + '_' + metric
            ax.plot(GRID, curves[key], lw=2, color=color)
            ax.scatter(GRID, markers.get(key, paper(GRID)[key]), s=12, facecolor='white',
                       edgecolor=color, linewidth=.85, marker='o' if key in markers else 's',
                       zorder=3, clip_on=False)
            src = {'T_error': 'Fig. 2 top', 'T_success': 'Fig. 2 bottom', 'H_error': 'Fig. 3',
                   'H_success': 'Eq. (35)'}[key]
            ax.text(.97, .06 if not row else .85, src, ha='right', transform=ax.transAxes)
            ax.set(xlim=(0, .5), ylim=(0, .5 if not row else (.2 if not col else 1)))
            ax.grid(color='#dfe6eb', lw=.6)
            ax.set_axisbelow(True)
            ax.spines[['top', 'right']].set_visible(False)
        axes[1, col].set_xlabel('Input error')
    axes[0, 0].set_ylabel('Output error given success')
    axes[1, 0].set_ylabel('Success probability')
    axes[1, 0].set_yticks(np.linspace(0, .2, 5))
    labels = [('Simulation', '-', ''), ('EPS vertices', '', 'o'),
              ('Formula only', '', 's'), ('No distillation', '--', '')]
    fig.legend(handles=[Line2D([], [], ls=ls, marker=m, mfc='white', color='#384956', label=l)
                        for l, ls, m in labels], loc='upper center', ncol=4, frameon=False)
    fig.tight_layout(rect=(0, 0, 1, .95), h_pad=1.8)
    fig.savefig(output, dpi=165)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=Path('.upstream/quant-ph-0403025v2.tar'))
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    folder = args.output.parent
    folder.mkdir(parents=True, exist_ok=True)
    if any(f.exists() for f in (args.output, folder/'comparison.csv', folder/'curves.png')):
        parser.error('Choose a fresh output directory')
    results, curves = {}, {}
    for kind, project in [('T', five_to_one), ('H', fifteen_to_one)]:
        sums = weight_sums(project())
        curves[kind+'_success'], curves[kind+'_error'] = distill(sums, GRID)
        results[kind] = analyze(sums)
    stats, markers = compare(args.source, curves, folder/'comparison.csv')
    plot(curves, markers, results, folder/'curves.png')
    results.update(series=stats, python=platform.python_version(), numpy=np.__version__,
                   source_sha256=hashlib.sha256(args.source.read_bytes()).hexdigest())
    args.output.write_text(json.dumps(results, indent=2, allow_nan=False) + '\n')


if __name__ == '__main__':
    main()
