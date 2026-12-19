"""Lougovski et al., Figs. 10–12. Distinguish a fixed phase choice from a minimum."""
import argparse
import csv
import hashlib
import itertools
import json
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from w_state_loss import BASE, LIMIT, cw, matrix

REFERENCE = Path(__file__).resolve().parents[1] / 'results/w-phases-20261219/added.csv'
Q = 0.1
CUTS = ('separable', '1+3', '2+2')
PDF_SHA = {'8a2df15e34ae329310297c09c2c8fcb79c74ab25957974c1385c8bd688ed3fb6',
           'dbd860768c170d7d624411d5b73d5131fb8d965b4adb6ca3473c91531b398346'}


def write_csv(path, rows):
    with path.open('w', newline='') as out:
        writer = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def archived():
    with (BASE / 'original.csv').open() as f:
        return {(int(r['figure']), r['series'][7:], float(r['x'])): float(r['paper'])
                for r in csv.DictReader(f) if r['series'].startswith('device/')}


def digitize_added(pdf):
    """Read the interleaved grid and require a round trip of the original readings."""
    from digitize import paths
    if hashlib.sha256(pdf.read_bytes()).hexdigest() not in PDF_SHA:
        raise ValueError('Expected the archived Caltech or arXiv v1 PDF')
    with TemporaryDirectory() as tmp:
        pages = {i: paths(pdf, i, Path(tmp) / f'w{i}.svg') for i in (9, 10)}
    recovered, added = {}, []
    for fig, page, axis, spans in (
        (10, 9, 192, [(217, 241), (264, 290), (241, 264)]),
        (11, 9, 322, [(347, 377), (399, 429), (377, 399)]),
        (12, 10, 201, [(226, 255), (280, 305), (255, 280)]),
    ):
        src = pages[page]
        x0, x1 = src[axis][:, 0]
        y0, y1 = src[axis][0, 1], src[axis+13][0, 1]
        for cut, (start, stop) in zip(CUTS, spans):
            v = np.vstack([src[i] for i in range(start, stop)])
            v = (v - [x0, y0]) / [x1 - x0, (y1 - y0) / .75]
            x, y = v[v[:, 0].argsort()].T
            for j in range(1, 20):
                R = j / 20
                i = np.searchsorted(x, R)
                if 0 < i < len(x) and x[i] - x[i-1] < .05:
                    target = round(float(np.interp(R, x, y)), 8)
                    if j % 2:
                        added.append(dict(figure=fig, cut=cut, R=R, paper=target))
                    else:
                        recovered[fig, cut, R] = target
    if recovered != archived():
        raise ValueError('Old grid changed. Check the PDF, Poppler and path indices.')
    return added


def network(fig, port, mode):
    if fig == 10:
        return np.array(cw.w.network(.55))
    return matrix(fig, 'input', port - 1, mode)


@lru_cache(maxsize=2)
def directions(n):
    return np.array([(i, j, k, n-i-j-k) for i in range(n+1)
                     for j in range(n-i+1) for k in range(n-i-j+1)], float)


def envelope(m, n, projectors):
    # Same q and small-excitation branch as compare_w, restricted here to one orthant.
    extra = np.vstack((m, np.linalg.inv(m).T))
    a = np.vstack((directions(n), extra[np.min(extra, axis=1) >= 0]))
    a /= np.linalg.norm(a, axis=1)[:, None]
    squares = a*a
    s = np.full(len(a), Q)
    for _ in range(24):
        s = Q * np.prod(1 + s[:, None] * squares, axis=1)
    p = Q/s
    if np.max(abs(p * np.prod(1 + s[:, None]*squares, axis=1) - 1)) > 1e-12:
        raise ArithmeticError('product normalization')
    R = np.round(8*p*(1-Q-p)/(3*Q**2), 12)
    y = cw.variance_and_descent(a @ m.T, projectors)[0]
    # Merge equal abscissas before taking the lower convex hull.
    indices = np.lexsort((y, R))
    lowest = indices[np.r_[True, np.diff(R[indices]) != 0]]
    return cw.w.hull(list(zip(R[lowest], y[lowest])))


def blocks(m, size, R, steps, projectors):
    masks = np.array([[i in block for i in range(4)]
                      for block in itertools.combinations(range(4), size)])
    starts = np.vstack((np.ones(4), abs(m), abs(np.linalg.inv(m).T), np.eye(4)+.001))
    mask = np.tile(np.repeat(masks, len(starts), axis=0), (2, 1))
    u = (1 - np.sqrt(1-1.5*R))/2
    weight = np.repeat([u, 1-u], len(starts)*len(masks))[:, None]

    def project(a):
        # Small positive floor also defines a direction if an entire block vanishes.
        a = np.maximum(a, 1.e-14)
        left = (a*a*mask).sum(axis=1, keepdims=True)
        right = (a*a*~mask).sum(axis=1, keepdims=True)
        return a * np.sqrt(np.where(mask, weight/left, (1-weight)/right))

    a = project(np.tile(starts, (2*len(masks), 1)))
    best = np.inf
    for _ in range(steps):
        y, gradient = cw.variance_and_descent(a @ m.T, projectors)
        best = min(best, y.min())
        a = project(a + .6*gradient @ m)
    return float(best)


def estimate(m, points, n, mode):
    signed, eq30 = mode == 'signed', mode == 'eq30'
    curve = (cw.product_envelope if signed else envelope)(m, n, eq30)
    solve = cw.bisect_boundary if signed else blocks
    return [float(cw.interp(x, curve) if cut == 'separable'
                  else solve(m, int(cut[0]), x, 2*n, eq30)) for cut, x in points]


def separable(R):
    r = ((1-Q)-np.sqrt((1-Q)**2 - 1.5*Q*Q*R))/2
    p = 1-Q-r
    s = Q/p
    b2 = cw.w.root(lambda x: (1+s-3*x)*(1+x)**3 - 1/p, 0., s/4)
    return np.sqrt([s-3*b2, b2, b2, b2])


def ideal_family(m, points):
    """Insert the positive, equal-amplitude families of Sec. III without reoptimizing."""
    b = np.linspace(0, .25, 801)
    a = np.column_stack([np.sqrt(1-3*b)] + [np.sqrt(b)]*3)
    s = np.full(len(a), Q)
    for _ in range(24):
        s = Q * np.prod(1 + s[:, None]*a*a, axis=1)
    p = Q/s
    y = cw.variance_and_descent(a @ m.T, False)[0]
    curve = cw.w.hull(list(zip(8*p*(1-Q-p)/(3*Q**2), y)))
    result = []
    for cut, R in points:
        if cut == 'separable':
            value = cw.interp(R, curve)
        else:
            u = (1-np.sqrt(1-1.5*R))/2
            weights = [u]+[(1-u)/3]*3 if cut == '1+3' else [(1-u)/2]*2+[u/2]*2
            value = cw.w.detected(np.sqrt(weights), m)
        result.append(float(value))
    return result


def product_state(eps, pair=False):
    blocks = ((0, 1), (2, 3)) if pair else ((0,), (1,), (2,), (3,))
    psi = np.array([1.])
    for group in blocks:
        local = np.zeros(2**len(group))
        local[0] = 1
        local[[1 << i for i in range(len(group))]] = eps[list(group)]
        psi = np.kron(local, psi)
    psi /= np.linalg.norm(psi)
    single = psi[[1, 2, 4, 8]]
    p = psi[0]**2
    q = single @ single
    r = sum(v*v for i, v in enumerate(psi) if i.bit_count() > 1)
    return single / np.sqrt(q), dict(psi=psi.tolist(), p=p, q=q, r=r, R=8*p*r/(3*q*q))


def witness(fig, stage, mode, R, port=1):
    """Physical input states for five exclusions and an attained lower bound for the sixth."""
    m = matrix(fig, stage, port-1, mode)
    pair = stage == 'output' or (stage == 'internal' and mode == 'click')
    if pair:
        u = (1+np.sqrt(1-1.5*R))/2
        r = ((1-Q)-np.sqrt((1-Q)**2 - 1.5*Q*Q*R))/2
        eps = np.sqrt(np.array([u, u, 1-u, 1-u]) * Q/(2*(1-Q-r)))
        if mode == 'click' and stage == 'output':
            eps[2:] *= -1
    else:
        eps = np.roll(separable(R), port-1)
        if fig == 12:
            # Choose phases aligning the four contributions at the strongest path.
            eps *= np.sign(m[np.argmax(abs(m[:, port-1]))])
    a, details = product_state(eps, pair)
    if max(abs(details['q']-Q), abs(details['R']-R)) > 1.e-10:
        raise ArithmeticError('invalid witness')
    prob = (m @ a)**2
    if mode == 'click':
        prob /= prob.sum()
    delta = float(prob @ (1-prob))
    lower = stage == 'output' and mode == 'eq30'
    if lower and abs(delta - (.5-.75*R)) > 1.e-12:
        raise ArithmeticError('unattained bound')
    return dict(figure=fig, stage=stage, mode=mode, port=port, cut='2+2' if pair else 'separable',
                bound='lower' if lower else 'upper', eps=eps.tolist(), projections=prob.tolist(),
                delta=delta, **details)


def exclusions(targets):
    checks = []
    for spec in [(12,'input','click',.4,2), (11,'input','eq30',.1),
                 (11,'internal','click',.4), (11,'internal','eq30',.1),
                 (11,'output','click',.1), (11,'output','eq30',.4)]:
        row = witness(*spec)
        paper = targets[row['figure'], row['cut'], spec[3]]
        gap = row['delta'] - paper
        row.update(paper=paper, difference=gap,
                   excluded=bool(gap > LIMIT if row['bound']=='lower' else gap < -LIMIT))
        checks.append(row)
    return checks


def calculate(added):
    old = archived()
    extra = {(int(row['figure']), row['cut'], float(row['R'])): float(row['paper']) for row in added}
    if len(old) != 55 or len(extra) != 61 or old.keys() & extra.keys():
        raise ValueError('Unexpected figure coverage')
    data = old | extra
    metrics = dict(tolerance=LIMIT, counterexamples=exclusions(old), counts={},
                   phase_test=[witness(12, 'input', 'click', x, port)
                               for port in range(1, 5) for x in (.1,.2,.3,.4,.5,.6,.7,.8,.9)])
    for proof in metrics['phase_test']:
        paper = old[12, 'separable', round(proof['R'], 1)]
        peak = max(proof['projections'])
        upper = 1-peak**2-(1-peak)**2/3
        proof.update(paper=paper, phase_independent_upper=upper,
                     excluded=bool(upper < paper-LIMIT))
    rows = []
    for fig in (10, 11, 12):
        points = [(cut, x) for f, cut, x in data if f == fig]
        family = ideal_family(network(fig, 2, 'click'), points)
        configs = [('click', 2), ('signed', 2)]
        if fig != 10:
            configs.extend([('click', 1), ('click', 3), ('click', 4), ('eq30', 2)])
        for mode, port in configs:
            m = network(fig, port, mode)
            coarse, fine = (estimate(m, points, n, mode) for n in (48, 96))
            for (cut, x), a, b, base in zip(points, coarse, fine, family):
                key = (fig, cut, x)
                sample = 'original' if key in old else 'added'
                difference = b-data[key]
                name = f'{fig}/{mode}/{port}/{sample}'
                counts = metrics['counts'].setdefault(name, dict(total=0, within=0, max_error=0., change=0.))
                counts['total'] += 1
                counts['within'] += int(abs(difference) <= LIMIT)
                counts['max_error'] = max(counts['max_error'], abs(difference))
                counts['change'] = max(counts['change'], abs(b-a))
                rows.append(dict(figure=fig, mode=mode, input_port=port if fig != 10 else '',
                                 sample=sample, cut=cut, R=x, paper=data[key], coarse=a, fine=b,
                                 difference=difference, tolerance=LIMIT, within=int(abs(difference) <= LIMIT),
                                 fixed_family_port2=base if port == 2 and mode == 'click' else ''))
    return metrics, rows


def plot(rows, dest):
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    for ax, number in zip(axes, (11, 12)):
        data = [r for r in rows if r['figure'] == number and r['input_port'] == 2
                and r['cut'] == 'separable']
        for mode, color, label in [('click', '#00776c', 'Nonnegative inputs'),
                                   ('signed', '#bc4b19', 'Signs allowed')]:
            series = sorted((r for r in data if r['mode'] == mode), key=lambda r: r['R'])
            x = np.array([r['R'] for r in series])
            diff = np.array([r['difference'] for r in series])
            ax.plot(x, diff, color=color, lw=2, label=label,
                    linestyle='--' if mode == 'signed' else '-')
            ax.scatter(x, diff, color=color, marker='x' if mode == 'signed' else 'o', s=21)
        ax.axhspan(-LIMIT, LIMIT, color='#e6edf3', zorder=-1)
        ax.axhline(0, lw=.8, color='#567080', zorder=0)
        ax.set(xlim=(0,1), ylim=(-.08, .03), xlabel='R',
               title=f'Fig. {number}   /   ' + ('50:50' if number == 11 else '55:45'))
        ax.spines[['right','top']].set_visible(False)
    axes[0].set_ylabel('Variance minus paper')
    axes[0].legend(loc='lower left', frameon=False)
    fig.suptitle('Fully separable states   /   60% transmission on input 2', weight='bold')
    fig.tight_layout()
    fig.savefig(dest, dpi=160)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--pdf', type=Path, help='Rebuild and check both grids using the original PDF')
    parser.add_argument('--plot', action='store_true')
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    if args.pdf:
        added = digitize_added(args.pdf)
        write_csv(args.output.with_name('added.csv'), added)
    else:
        with REFERENCE.open() as f:
            added = list(csv.DictReader(f))
    metrics, rows = calculate(added)
    if args.plot:
        plot(rows, args.output.with_name('comparison.png'))
    write_csv(args.output.with_name('comparison.csv'), rows)
    args.output.write_text(json.dumps(metrics, indent=2, allow_nan=False)+'\n')


if __name__ == '__main__':
    main()
