"""Read the eight solid pulse traces in PRApplied 26, 034070, Fig. 16 (top)."""
import argparse
import csv
import hashlib
import math
from pathlib import Path
import subprocess
import tempfile
import xml.etree.ElementTree as ET

PDF_SHA256 = "c3e3bc681d994f445df1d45a91de917e28617e7e184ed99f2b4f5e7b135eac58"
# Page coordinates from the frame, tick marks and solid strokes, in points.
WIDTH, ZERO, SCALE = 193.688, 95.642, 38.078
LIMIT = 0.767 / (2 * SCALE)
# Distinguish the two components by path origins, not by fitting the simulation.
TRACES = {
    "rgb(0%, 0%, 0%)": ("neural", 77.638, 105.041),
    "rgb(0%, 0%, 100%)": ("3", 58.055, 101.548),
    "rgb(100%, 0%, 0%)": ("4", 60.543, 107.802),
    "rgb(0%, 49.803162%, 0%)": ("5", 67.637, 116.074),
}
FREQUENCIES = range(-50, 51)


def segments(path):
    words = iter(path.split())
    if next(words) != 'M':
        raise ValueError('missing path origin')
    start = float(next(words)), float(next(words))
    for cmd in words:
        if cmd not in ('L', 'C'):
            raise ValueError(f'unexpected SVG operator {cmd}')
        pts = [start]
        for _ in range(1 if cmd == 'L' else 3):
            pts.append((float(next(words)), float(next(words))))
        if any(a[0] > b[0] for a, b in zip(pts, pts[1:])) or pts[0][0] == pts[-1][0]:
            raise ValueError('non-monotone abscissa')
        yield pts
        start = pts[-1]


def ordinate(pts, x):
    """Invert a monotone segment in x. Bezier control points are not data."""
    if not pts[0][0] <= x <= pts[-1][0]:
        raise ValueError('outside path')
    if len(pts) == 2:
        (x0, y0), (x1, y1) = pts
        return y0 + (y1 - y0) * ((x - x0) / (x1 - x0))

    def cubic(t, axis):
        u = 1 - t
        a, b, c, d = (point[axis] for point in pts)
        return u**3*a + 3*u*u*t*b + 3*u*t*t*c + t**3*d

    lo, hi = 0., 1.
    for _ in range(55):
        mid = (lo + hi) / 2
        if cubic(mid, 0) < x:
            lo = mid
        else:
            hi = mid
    return cubic((lo + hi) / 2, 1)


def extract(svg):
    traces = {}
    for node in ET.parse(svg).iter('{http://www.w3.org/2000/svg}path'):
        a = node.attrib
        transform = a.get('transform', '')
        if (a.get('stroke') not in TRACES or 'stroke-dasharray' in a or
                not transform.startswith('matrix(1, 0, 0, -1, 90.527, ') or len(a['d']) <= 400):
            continue
        n, top, bottom = TRACES[a['stroke']]
        ty = float(transform.split(', ')[-1][:-1])
        key = n, {top: 'c0', bottom: 'cz'}[ty]
        if key in traces or float(a['stroke-width']) != 0.767:
            raise ValueError('unexpected trace or stroke width')
        parts = list(segments(a['d']))
        left, right = parts[0][0][0], parts[-1][-1][0]
        if abs(left) > 0.001 or abs(right - WIDTH) > 0.001:
            raise ValueError('unexpected horizontal span')
        traces[key] = []
        for mhz in FREQUENCIES:
            x = min(right, max(left, WIDTH * (mhz + 50) / 100))
            pts = next(p for p in parts if p[-1][0] >= x)
            traces[key].append((ZERO - ty + ordinate(pts, x)) / SCALE)
    if len(traces) != 8:
        raise ValueError('expected eight traces, check PDF and Poppler version')
    return traces


def compare(reference, schemes, selected, propagate, output):
    with open(reference, newline='') as stream:
        rows = list(csv.DictReader(stream))
    expected = [(n, name, f) for n in ('3', '4', '5', 'neural') for name in ('c0', 'cz') for f in FREQUENCIES]
    if [(r['scheme'], r['component'], int(r['MHz'])) for r in rows] != expected:
        raise ValueError('incomplete or reordered Fig. 16 reference')
    # Read only existing grid points, never interpolate a fitted local curve.
    import numpy as np
    with np.load(Path(reference).parents[1] / "robust-qubit-20261102/curves.npz",
                 allow_pickle=False) as archived:
        mhz_grid = archived["delta_mhz_60ns"][::12]
        neural = archived["neural_coefficients"][::12]
    if neural.shape != (101, 4) or not np.allclose(mhz_grid, list(FREQUENCIES), rtol=0, atol=1e-10):
        raise ValueError("unexpected neural evaluation grid")
    groups, flipped = {}, {}
    with open(output, 'w', newline='') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(['scheme', 'seed', 'component', 'MHz', 'paper', 'computed',
                         'delta', 'half_width', 'within'])
        for (n, name, mhz), row in zip(expected, rows):
            axis = 0 if name == 'c0' else 3
            if n == 'neural':
                seed = ''
                value = float(neural[mhz + 50, axis])
            else:
                seed = selected[n]
                parameters = schemes[f'composite_n{n}_seed{seed}']['parameters']
                value = propagate(parameters, mhz * 0.06)[axis]
            paper = float(row['paper'])
            delta = value - paper
            if not math.isfinite(delta):
                raise ValueError('nonfinite comparison')
            writer.writerow([n, seed, name, mhz, paper, value, delta, LIMIT, abs(delta) <= LIMIT])
            key = f'{n}_{name}'
            groups.setdefault(key, []).append(abs(delta))
            if name == 'cz':
                flipped.setdefault(key, []).append(abs(value + paper))
    return dict(pdf_sha256=PDF_SHA256, tolerance=LIMIT, points=len(rows),
                within=sum(d <= LIMIT for group in groups.values() for d in group),
                cz_sign_diagnostic={k: dict(within=sum(d <= LIMIT for d in v), mae=sum(v)/len(v))
                                    for k, v in flipped.items()},
                traces={k: dict(within=sum(d <= LIMIT for d in v), mae=sum(v)/len(v),
                                max_abs=max(v), worst_mhz=FREQUENCIES[v.index(max(v))])
                        for k, v in groups.items()})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pdf', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if hashlib.sha256(args.pdf.read_bytes()).hexdigest() != PDF_SHA256:
        raise ValueError('expected published PDF')
    with tempfile.TemporaryDirectory() as tmp:
        svg = Path(tmp) / 'page.svg'
        subprocess.run(['pdftocairo', '-f', '14', '-l', '14', '-svg', args.pdf, svg], check=True)
        traces = extract(svg)
    args.output.parent.mkdir(exist_ok=True, parents=True)
    with args.output.open('w', newline='') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(['scheme', 'component', 'MHz', 'paper'])
        for (n, name), values in sorted(traces.items()):
            for mhz, value in zip(FREQUENCIES, values):
                writer.writerow([n, name, mhz, value])


if __name__ == '__main__':
    main()
