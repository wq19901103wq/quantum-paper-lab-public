"""Extract numeric traces from the APS version, p.8. Poppler 26.06.0 and NumPy."""
import argparse
import csv
import hashlib
from pathlib import Path
import subprocess
import tempfile
import xml.etree.ElementTree as ET

import numpy as np

SHA = "c3e3bc681d994f445df1d45a91de917e28617e7e184ed99f2b4f5e7b135eac58"
# PDF page coordinates: start and end in x, vertical origin, points per unit.
PANELS = {
    'c0_sq': (233, 90.915, 170.105, 535.510, 58.710),
    'cx_sq': (548, 207.036, 286.607, 534.748, 58.709),
    'cy_sq': (895, 90.915, 170.105, 626.154, 50.255/.04),
    'cz_sq': (947, 207.036, 286.607, 626.154, 50.255/.04),
    'log10_error': (1113, 354.673, 545.881, 118.667, 6.615),
}


def points(path):
    tokens = iter(path.get('d').split())
    def pair():
        return np.array([float(next(tokens)), float(next(tokens))])
    result = []
    t = np.arange(1, 129)[:, None]/128
    for op in tokens:
        if op in ('M', 'L'):
            if op == 'M' and result:
                raise ValueError('unexpected subpath')
            result.append(pair())
        elif op == 'C':
            a, b, c, d = result[-1], pair(), pair(), pair()
            result.extend((1-t)**3*a + 3*(1-t)**2*t*b + 3*(1-t)*t*t*c + t**3*d)
        elif op == 'Z':
            result.append(result[0])
        else:
            raise ValueError(op)
    v = np.array(result)
    if path.get('transform'):
        a, b, c, d, x, y = map(float, path.get('transform')[7:-1].split(','))
        if (a, b, c, d) != (1, 0, 0, -1):
            raise ValueError('Unexpected transform')
        v = v*[1, -1]+[x, y]
    return v


def cross(v, x):
    a, b = v[:-1], v[1:]
    mask = (a[:, 0] <= x) != (b[:, 0] <= x)
    start, end = a[mask], b[mask]
    return start[:, 1]+(x-start[:, 0])*(end[:, 1]-start[:, 1])/(end[:, 0]-start[:, 0])


def extract(pdf, source, dest):
    if hashlib.sha256(pdf.read_bytes()).hexdigest() != SHA:
        raise ValueError('Expected APS article 034070')
    with tempfile.TemporaryDirectory() as td:
        svg = Path(td)/'8.svg'
        subprocess.run(['pdftocairo', '-svg', '-f', '8', '-l', '8', pdf, svg], check=True)
        paths = [e for e in ET.parse(svg).iter() if e.tag.endswith('path')]
    if len(paths) != 1167:
        raise ValueError('Check Poppler version')
    dest.mkdir(parents=True, exist_ok=True)
    controls, references = [], []
    for k in range(11):
        color = paths[1005+k].get('stroke')
        for kind, i, x0, x1, y0, scale in [
                ('A', 1005, 354.673, 437.015, 61.095, 42.981/4),
                ('phase', 1049, 463.141, 545.880, 66.559, 30.596/4)]:
            if paths[i+k].get('stroke') != color:
                raise ValueError('Pulse color mismatch')
            x, y = points(paths[i+k]).T
            if not np.all(np.diff(x) > 0) or max(abs(x[0]-x0), abs(x[-1]-x1)) > .005:
                raise ValueError('Unexpected pulse grid')
            controls.extend((k, kind, round((u-x0)/(x1-x0)-.5, 10), round((y0-v)/scale, 10))
                            for u, v in zip(x, y))
        for label, (i, x0, x1, y0, scale) in PANELS.items():
            indices = range(1113, 1132) if i == 1113 else [i+k]
            curves = [(points(paths[j]), paths[j].get('fill') == 'none') for j in indices
                      if color in (paths[j].get('fill'), paths[j].get('stroke'))]
            if not curves:
                raise ValueError('Reference color mismatch')
            for step in range(-39, 40):
                x = (x0+x1)/2 + step*(x1-x0)/80
                intervals = []
                for curve, line in curves:
                    ys = sorted(cross(curve, x))
                    if line:
                        half = .3795 if label == 'log10_error' else .365
                        intervals.extend((y-half, y+half) for y in ys)
                    else:
                        if len(ys) % 2:
                            raise ValueError('Open polygon')
                        intervals.extend(zip(ys[::2], ys[1::2]))
                if not intervals:
                    bounds = ('', '', '', '')
                else:
                    intervals.sort()
                    ranges = []
                    for a, b in intervals:
                        if ranges and a <= ranges[-1][1]:
                            ranges[-1][1] = max(ranges[-1][1], b)
                        else:
                            ranges.append([a, b])
                    if len(ranges) > 2:
                        raise ValueError('Unexpected stroke crossings')
                    bounds = [round((y0-y)/scale, 10) for pair in reversed(ranges)
                              for y in reversed(pair)]
                    bounds += ['']*(4-len(bounds))
                references.append((k, step/20, label, *bounds))
    for name, header, rows in [('pulse.csv', ('k', 'variable', 'time_over_T', 'value'), controls),
                               ('reference.csv', ('k', 'delta', 'metric', 'low', 'high', 'low2', 'high2'), references)]:
        with (dest/name).open('w', newline='') as f:
            writer = csv.writer(f, lineterminator='\n')
            writer.writerow(header)
            writer.writerows(rows)
    if source is None:
        return
    with np.load(source, allow_pickle=False) as z:
        np.savez_compressed(dest/'local.npz', **{key: z['pulse_'+key]
                            for key in ('time', 'theta', 'amplitude', 'phase')})


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('pdf', type=Path)
    p.add_argument('--source', type=Path, help='Optional archived curves.npz for local baseline')
    p.add_argument('dest', type=Path)
    opts = p.parse_args()
    extract(opts.pdf, opts.source, opts.dest)
