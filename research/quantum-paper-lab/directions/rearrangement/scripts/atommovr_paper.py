"""Offline AtomMovr Fig. 4 contours and Fig. 5 common setting."""
import argparse
import ast
import csv
import json
import math
import struct
from pathlib import Path
from zipfile import ZipFile

from atommovr_pairs import ROOT, read_npy, require
from atommovr_time import validate, visible


def folder(fig, author=False):
    date = '20261106' if fig == '4' or (author and fig == '5c') else '20261210'
    return ROOT / 'results' / f"atommovr-fig{fig}-{'author-' if author else ''}{date}"


def metrics(fig, author):
    return json.loads((folder(fig, author) / 'metrics.json').read_text())


def smooth(grid):
    weights = [math.exp(-k*k/2) for k in range(-4, 5)]
    for _ in range(2):
        out = []
        for column in zip(*grid):
            padded = column[:4][::-1] + column + column[-4:][::-1]
            out.append([math.fsum(w*x for w, x in zip(weights, padded[i:i+9])) /
                        math.fsum(weights) for i in range(len(column))])
        grid = out
    return grid


def roots(x, y):
    """Keep both ends of exact unity intervals and every intermediate tie."""
    found = []
    for i, r in enumerate(y):
        if r == 1:
            found.append(x[i])
        elif i and (r-1)*(y[i-1]-1) < 0:
            found.append(x[i-1] + (1-y[i-1])*(x[i]-x[i-1])/(r-y[i-1]))
    return found


def figure4(author):
    d = metrics('4', author)
    e, t = d['tweezer_errors'], d['vacuum_lifetimes_s']
    require(len(e) == len(t) == 20 and d['shots_per_algorithm_point'] == 400
            and d['algorithms'] == ['Hungarian', 'Balance & Compact'], 'Fig4 axes')
    h, b = d['success_rate']
    if not author:
        with ZipFile(folder('4') / 'points.zip') as z:
            for k in range(400):
                p = json.loads(z.read(f'points/{k:03}.json'))
                i, j = divmod(k, 20)
                require((p['point'], p['tweezer_error'], p['lifetime_s'], p['algorithms'])
                        == (k, e[i], t[j], d['algorithms']), 'point order')
                for a, grid in enumerate((h, b)):
                    f = p['results'][a]['filling_fraction']
                    require(len(f) == 400 and f.count(1)/400 == grid[i][j], 'Fig4 count')
    r = [[h[i][j]/b[i][j] for j in range(20)] for i in range(20)]
    require(r == d['ratio_h_over_bc'], 'ratio')
    return e, t, r, smooth(r)


def filled():
    with ZipFile(folder('5de') / 'shots.npz') as z:
        raw = z.read('filled.npy')
    end = 10 + int.from_bytes(raw[8:10], 'little')
    require(raw[:8] == b'\x93NUMPY\x01\x00' and ast.literal_eval(raw[10:end].decode()) ==
            dict(descr='<i2', fortran_order=False, shape=(2, 3, 17, 400)), 'filled format')
    return struct.unpack('<40800h', raw[end:])


def figure5(author):
    c, d = metrics('5c', author), metrics('5de', author)
    validate(d)
    require(c['algorithms'] == d['algorithms'] and c['n_targets'] == [4,16,36,64,100,144]
            and c['shots_per_algorithm_point'] == 1000 and d['shots_per_cell'] == 400, 'Fig5')
    if not author:
        with ZipFile(folder('5c') / 'arrays.npz') as z:
            shape, f = read_npy(z.read('filling_fraction.npy'))
        require(shape == (2, 6, 1000), '5c shape')
        g = filled()
        counts = [f[i:i+1000].count(1) for i in range(0, len(f), 1000)]
        require(counts == sum(c['successes'], []), '5c counts')
        counts = [g[i:i+400].count(100) for i in range(0, len(g), 400)]
        require(counts == [n for algo in d['successes'] for row in algo for n in row], '5d counts')
    ps = d['probabilities']
    diff = [(layout, p, n, visible(1, l, p)) for l, layout in enumerate(d['layouts'])
            for p, n in zip(ps, d['successes'][1][l]) if visible(1, l, p) != (n > 10)]
    common = {}
    for a, name in enumerate(c['algorithms']):
        x, y = c['successes'][a][4], d['successes'][a][2][ps.index(.6)]
        common[name] = dict(c=x, d=y, d_minus_c_pp=y/4-x/10)
    return dict(common=common, caption_disagreements=diff,
                eligible_outside_slice=sum(n > 10 and not shown for _, _, n, shown in diff),
                undefined_inside_slice=sum(n == 0 and shown for _, _, n, shown in diff),
                defined_below_cut_inside_slice=sum(0 < n <= 10 and shown for _, _, n, shown in diff))


def analyze():
    e, t, a, sa = figure4(True)
    errors, times, b, sb = figure4(False)
    require((e, t) == (errors, times), 'grid mismatch')
    rows = []
    def compare(kind, coordinate, x, u, v):
        left, right = roots(x, u), roots(x, v)
        delta = right[0]-left[0] if len(left) == len(right) == 1 else None
        rows.append(dict(series=kind, fixed=coordinate, author=left, local=right, delta=delta))
    for i, error in enumerate(e):
        compare('raw_s', error, t, a[i], b[i])
        compare('smooth_s', error, t, sa[i], sb[i])
    compare('cut_error_pct', t[8], [100*p for p in e], [r[8] for r in a], [r[8] for r in b])
    # A raw cut can cross unity more than once. Never choose one crossing by proximity.
    contour = [r for r in rows if r['series'] == 'smooth_s' and r['delta'] is not None]
    deltas = [abs(r['delta']) for r in contour]
    pairs = [(u, v) for ar, br in zip(a, b) for u, v in zip(ar, br)]
    stats = dict(raw_author_ties=sum(u == 1 for u, _ in pairs),
                 raw_local_ties=sum(v == 1 for _, v in pairs),
                 raw_reversals=sum((u-1)*(v-1) < 0 for u, v in pairs),
                 unique_smooth_pairs=len(contour),
                 bc_to_hungarian=all(r[0] < 1 < r[-1] for r in sa + sb),
                 mean_abs_s=math.fsum(deltas)/len(deltas) if deltas else None,
                 max_abs_s=max(deltas, default=None))
    return dict(paper_reproduced=False, figure4_stats=stats, contours=rows,
                author=figure5(True), local=figure5(False))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    path = parser.parse_args().output
    result = analyze()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, indent=2, allow_nan=False) + '\n')
    with path.with_name('comparison.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=result["contours"][0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(result['contours'])
        for algo in result['author']['common']:
            for key, scale in [('c', 10), ('d', 4), ('d_minus_c_pp', 1)]:
                x, y = [result[src]['common'][algo][key]/scale for src in ('author', 'local')]
                writer.writerow(dict(series='5'+key, fixed=algo, author=x, local=y, delta=y-x))
