"""Compare four-qubit simulations to Deutsch et al., quant-ph/9604039v1."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import re
import tarfile

import numpy as np

from dejmps import trajectory


GRID = np.arange(10, 21) / 20
TOL1, TOL2 = .015, 1 / 147
HASHES = {
    "QPAfig1.ps": "97a3c9af5c6c4ff7f25c564c0055d5a8f662063cab066fc6be53db470032a915",
    "QPAfig2.ps": "ef36728185be7854b718eb0d943cf5da9f9885f8ecc61bcef38bf63ea2498f23",
}


def load_objects(source):
    """Read the two vector files without executing PostScript."""
    with tarfile.open(source) as tar:
        for name, sha in HASHES.items():
            data = tar.extractfile(name).read()
            if hashlib.sha256(data).hexdigest() != sha:
                raise ValueError(f"unexpected source for {name}")
            yield {int(obj.split(':')[0]): np.array(re.findall(
                r'^([\d.]+) ([\d.]+) (?:move|line)to', obj, re.M), dtype=float)
                for obj in data.decode("latin1").split("Object #")[1:]}


def read_surface(objects):
    # The eight corners of the bounding box define a 3D perspective camera.
    # Coordinates in the unit cube: iteration, initial fidelity, vertical axis.
    xyz = np.array([[i, j, k, 1] for i in range(2) for j in range(2) for k in range(2)])
    # The two faces are outlined in opposite directions in the source.
    corners = np.vstack([objects[68][[0, 1, 3, 2]], objects[69][[0, 3, 1, 2]]])
    design = np.vstack([np.r_[np.kron(np.eye(2)[axis], v), -p * v[:3]]
                        for v, point in zip(xyz, corners) for axis, p in enumerate(point)])
    matrix = np.r_[np.linalg.lstsq(design, corners.ravel(), rcond=None)[0], 1].reshape(3, 4)

    def height(x, y, u, v):
        # Recover z from both projected coordinates at fixed x, y.
        a, b, c = matrix @ [x, y, 0, 1]
        dx, dy, dz = matrix[:, 2]
        slope = np.array([dx - u * dz, dy - v * dz])
        return slope @ [c*u - a, c*v - b] / (slope @ slope)

    # Frame extends beyond tick marks. Read 0.52 to 1.00 every 0.04.
    ticks = sorted((objects[i][0] for i in range(55, 68)), key=lambda pt: pt[1])
    heights = [height(0, 0, *pt) for pt in ticks]
    calibration = np.polyfit(heights, np.arange(13, 26) / 25, 1)
    # Reassemble the 10x10 outlined quadrilaterals; each shared corner must agree.
    mesh = {}
    for i in range(100):
        row, col = divmod(i, 10)
        for (dx, dy), point in zip(((1, 0), (1, 1), (0, 1), (0, 0)), objects[73 + 2*i]):
            key = (col + dx, 9 - row + dy)
            if not np.array_equal(mesh.setdefault(key, point), point):
                raise ValueError("inconsistent mesh")
    return {key: (*xy, np.polyval(calibration, height(key[0]/10, key[1]/10, *xy)))
            for key, xy in mesh.items()}


def read_efficiency(objects):
    y0, y1 = (objects[i][0, 1] for i in (35, 45))
    # Each circle starts on its right-hand edge; radius is 2.5.
    xy = np.array([objects[i][0] for i in range(70, 81)]) - [2.5, 0]
    ticks = [objects[i][0, 0] for i in range(2, 13, 2)]
    expected = np.interp(np.arange(11), np.arange(0, 11, 2), ticks)
    np.testing.assert_allclose(xy[:, 0], expected, atol=.5, rtol=0)
    return [(x, y, (y - y0) / (y1 - y0)) for x, y in xy]


def coordinates(source):
    """Keep numerical paths, without the source archive or PostScript program."""
    first, second = load_objects(source)
    return [
        {i: first[i][:4].tolist() for i in [*range(55, 70), *range(73, 272, 2)]},
        {i: second[i][0:1].tolist() for i in [*range(2, 13, 2), 35, 45, *range(70, 81)]},
    ]


def paper(paths):
    first, second = [{int(i): np.array(points) for i, points in obj.items()} for obj in paths]
    return read_surface(first), read_efficiency(second)


def equations(initial, rounds):
    """Independent recursion, Deutsch (7), (10) and Bennett (7)."""
    a = f = initial
    b = c = d = (1 - a) / 3
    for _ in range(rounds):
        n = (a + b)**2 + (c + d)**2
        a, b, c, d = np.array([a*a + b*b, 2*c*d, c*c + d*d, 2*a*b]) / n
        r = (1 - f) / 3
        p = (f + r)**2 + 4*r*r
        f = (f*f + r*r) / p
        yield a, b, c, d, n, f, p


def summary(rows, tolerance):
    errors = np.abs([r['difference'] for r in rows])
    peak = rows[errors.argmax()]
    return dict(points=len(rows), matched=int(sum(errors <= tolerance)), tolerance=tolerance,
                max_abs=errors.max(), peak={k: peak[k] for k in
                ('initial', 'round', 'paper', 'simulation', 'difference')})


def compare(surface, efficiency):
    fig1, fig2, residuals = [], [], []
    for j, initial in enumerate(GRID):
        reference = iter(equations(initial, 10))
        for i, (current, baseline) in enumerate(zip(trajectory(initial, 10),
                trajectory(initial, 10, bennett=True), strict=True)):
            populations, prob, fraction = current
            other, p, remaining = baseline
            if i:
                residuals.append(np.r_[populations, prob, other[1], p] - next(reference))
            x, y, value = surface[i, j]
            fig1.append(dict(initial=initial, round=i, ps_x=x, ps_y=y, paper=value,
                simulation=populations[0], difference=populations[0] - value,
                B=populations[1], C=populations[2], D=populations[3], acceptance=prob,
                fraction=fraction, bennett_fidelity=other[1], bennett_acceptance=p,
                bennett_fraction=remaining))
        x, y, value = efficiency[j]
        scaled = fraction * 2**10
        fig2.append(dict(initial=initial, round=10, ps_x=x, ps_y=y, paper=value,
            simulation=scaled, difference=scaled - value, fraction=fraction,
            fidelity=populations[0], bennett_fraction=remaining, bennett_fidelity=other[1],
            ratio=fraction / remaining))
    errors = np.abs(residuals)
    checks = dict(rounds=len(errors), tolerance=1e-12,
                  deutsch_populations_max_abs=errors[:, :4].max(),
                  deutsch_acceptance_max_abs=errors[:, 4].max(),
                  bennett_fidelity_max_abs=errors[:, 5].max(),
                  bennett_acceptance_max_abs=errors[:, 6].max())
    metrics = dict(figure1=summary(fig1, TOL1), figure2=summary(fig2, TOL2), formulas=checks,
                   source='https://arxiv.org/src/quant-ph/9604039v1', sha256=HASHES)
    metrics['matched'] = bool(errors.max() <= checks['tolerance'] and
        all(metrics[k]['points'] == metrics[k]['matched'] for k in ('figure1', 'figure2')))
    return fig1, fig2, metrics


def sensitivity():
    """Fixed rounds and first crossings are different stopping rules."""
    rows = []
    for initial in (.501, .505, .51, .525, .55):
        runs = [[(i, weights[b], fraction)
                 for i, (weights, _, fraction) in enumerate(trajectory(initial, 100, bennett=bool(b)))]
                for b in (0, 1)]
        for target in (None, .9, .99, .999):
            (n, f, y), (k, g, z) = [run[10] if target is None else
                next((r for r in run if r[1] >= target), (None, None, None)) for run in runs]
            rows.append(dict(initial=initial, rule='ten_rounds' if target is None else 'first_hit',
                target=target, round=n, fidelity=f, fraction=y, bennett_round=k,
                bennett_fidelity=g, bennett_fraction=z, ratio=y/z if y and z else None))
    return rows


def save_csv(path, rows):
    with path.open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def plot(path, fig1, fig2):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D

    fig, (ax, right) = plt.subplots(1, 2, figsize=(11, 4.6))
    cmap = plt.get_cmap('viridis')
    colors = cmap(np.linspace(.05, .90, len(GRID)))
    for initial, color in zip(GRID, colors):
        rows = [r for r in fig1 if r['initial'] == initial]
        ax.plot(range(11), [r['simulation'] for r in rows], color=color, lw=1.6)
        ax.scatter(range(11), [r['paper'] for r in rows], facecolors='white',
                   edgecolors=color, zorder=3, s=15)
    ax.set(xlabel='Rounds', ylabel='Fidelity of retained pairs', ylim=(.475, 1.03))
    ax.set_title('Fig. 1   /   Fidelity by initial value', loc='left', weight='bold')
    cbar = fig.colorbar(matplotlib.cm.ScalarMappable(
        norm=matplotlib.colors.Normalize(.5, 1), cmap=matplotlib.colors.ListedColormap(colors)),
        ax=ax, ticks=GRID[::2], pad=.02)
    cbar.set_label('Initial fidelity')
    right.set_title('Fig. 2   /   Efficiency after 10 rounds', loc='left', weight='bold')
    right.plot(GRID, [r['simulation'] for r in fig2], color='#006d77', lw=2)
    right.scatter(GRID, [r['paper'] for r in fig2], facecolors='white',
                  edgecolors='#006d77', zorder=3, s=30)
    right.plot(GRID, [r['bennett_fraction'] * 2**10 for r in fig2], '--', color='#b24a23')
    right.set(xlabel='Initial fidelity', ylabel='Fraction retained $/ 2^{-10}$')
    for panel in (ax, right):
        panel.spines[['right', 'top']].set_visible(False)
        panel.grid(color='#e4e9ed', lw=.7)
        panel.set_axisbelow(True)
    handles = [Line2D([], [], color=c, ls=s, marker=m, mfc='white', label=l)
               for c, s, m, l in [('#35485e', '-', '', 'DEJMPS simulation'),
                                    ('#35485e', '', 'o', 'Source figure'),
                                    ('#b24a23', '--', '', 'Bennett et al. (local comparison)')]]
    fig.legend(handles=handles, loc='upper center', ncol=3, frameon=False)
    fig.tight_layout(rect=(0, 0, 1, .91), w_pad=1.7)
    fig.savefig(path, dpi=160)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, help='Re-extract points from quant-ph/9604039v1')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    folder = args.output.parent
    folder.mkdir(exist_ok=True, parents=True)
    if args.output.exists() or any((folder / f).exists() for f in (
            'paper.json', 'figure1.csv', 'figure2.csv', 'sensitivity.csv', 'comparison.png')):
        parser.error('Choose a new output directory')
    archive = Path(__file__).resolve().parents[1] / 'results/dejmps-20261214/paper.json'
    paths = coordinates(args.source) if args.source else json.loads(archive.read_text())
    fig1, fig2, metrics = compare(*paper(paths))
    (folder / 'paper.json').write_text(json.dumps(paths) + '\n')
    save_csv(folder / 'figure1.csv', fig1)
    save_csv(folder / 'figure2.csv', fig2)
    save_csv(folder / 'sensitivity.csv', sensitivity())
    plot(folder / 'comparison.png', fig1, fig2)
    args.output.write_text(json.dumps(metrics, indent=2, allow_nan=False) + '\n')
    if not metrics['matched']:
        raise SystemExit('Outside prespecified tolerance')


if __name__ == '__main__':
    main()
