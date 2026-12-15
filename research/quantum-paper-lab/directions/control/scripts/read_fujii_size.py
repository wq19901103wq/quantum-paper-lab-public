"""Read square centres and upper SD bars in Fig. 8, arXiv:1602.08159v2."""
import argparse
import csv
import hashlib
from pathlib import Path
import re
import subprocess
import tempfile
from xml.etree import ElementTree

from read_fujii_chain import DIGEST

VS = (1, 2, 5, 10, 25, 50)


def points(d):
    return [(float(x), float(y)) for x, y in re.findall(r'[ML] ([-.0-9]+) ([-.0-9]+)', d)]


def read(svg):
    paths = list(ElementTree.parse(svg).iter('{http://www.w3.org/2000/svg}path'))
    rows = {}
    panels = {}
    for i, line in enumerate(paths):
        color = line.get('stroke')
        if color in (None, 'rgb(0%, 0%, 0%)'):
            continue
        sx, _, _, sy, tx, ty = map(float, line.get('transform')[7:-1].split(','))
        if sx > 1.1:  # Larger copies behind the shared legend.
            continue
        task, span = ('PC', 10) if ty > 250 else ('STM', 25)
        column = round((tx - 42.66) / 67.5)
        v = VS[column]
        series = points(line.get('d'))
        log_tau = round((114.1 - series[0][1]) / 7)
        if not 0 <= log_tau <= 7 or abs(114.1 - series[0][1] - 7*log_tau) > .01:
            raise ValueError("unexpected legend")
        tau = 2**log_tau
        # Axis and marker use different coordinate systems in the SVG.
        if tau == 1:
            frame = paths[i - (2 if task == 'PC' else 1)]
            tick0, _, top = points(frame.get('d'))[:3]
            panels[task, v] = tick0[1], top[1]
        origin, maximum = panels[task, v]
        if abs(origin-14) > .01 or abs(maximum-117.6) > .01:
            raise ValueError("unexpected panel bounds")
        scale = span / (maximum - origin)
        bars = {}
        for part in line.get('d').split("M ")[4:]:
            seg = points('M ' + part)
            if len(seg) == 2 and seg[0][0] == seg[1][0]:
                x = seg[0][0]
                bars[round((x-80.85)/9.9)+2] = max(y for _, y in seg)
        centres = {}
        for square in paths[i+1:i+7]:
            if square.get('fill') != color:
                break
            a, _, b = points(square.get('d'))[:3]
            x = ((a[0]+b[0])/2 - tx)/sx
            y = ((a[1]+b[1])/2 - ty)/sy
            n = round((x-80.85)/9.9)+2
            if n in centres or abs(x - 80.85 - 9.9*(n-2)) > .01:
                raise ValueError("unexpected marker")
            centres[n] = y
        if centres.keys() != bars.keys():
            raise ValueError((task, tau, v, centres, bars))
        for n in range(2, 8):
            key = task, tau, v, n
            if n not in centres:
                rows[key] = '', ''
                continue
            y = centres[n]
            if not origin-.005 <= y <= bars[n]+.005 or bars[n] >= maximum:
                raise ValueError((key, y, bars[n]))
            # Poppler rounds paths to 1/256 pt. Snap coincident marks only.
            rows[key] = (0. if abs(y-origin) < .005 else (y-origin)*scale,
                         0. if abs(bars[n]-y) < .005 else (bars[n]-y)*scale)
    if len(rows) != 576:
        raise ValueError("incomplete size grid")
    return rows


def main(pdf, output):
    if hashlib.sha256(pdf.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("expected arXiv:1602.08159v2")
    with tempfile.TemporaryDirectory() as folder:
        svg = Path(folder)/'fig8.svg'
        subprocess.run(['pdftocairo', '-svg', '-f', '11', '-l', '11', pdf, svg], check=True)
        data = read(svg)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open('w', newline='') as stream:
        w = csv.writer(stream, lineterminator='\n')
        w.writerow(('task', 'tau', 'v', 'n', 'paper', 'sd'))
        for key, row in sorted(data.items()):
            w.writerow((*key, *row))


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('pdf', type=Path)
    ap.add_argument('output', type=Path)
    args = ap.parse_args()
    main(args.pdf, args.output)
