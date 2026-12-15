"""Extract visible QR markers and their standard deviations from Fig. 10."""
import argparse
import csv
import hashlib
from pathlib import Path
import subprocess
import tempfile
from xml.etree import ElementTree

from read_fujii_size import DIGEST, points

SIGMAS = (0., 1e-6, 1e-5, 1e-4, 1e-3)


def read(svg):
    paths = list(ElementTree.parse(svg).iter('{http://www.w3.org/2000/svg}path'))
    series = [(i, p) for i, p in enumerate(paths)
              if p.get('stroke') not in (None, 'rgb(0%, 0%, 0%)')]
    if len(series) != 20:
        raise ValueError("expected four paths for each of five legend entries")
    frame = paths[series[0][0]-1]
    (x0, y0), (xm, _), (_, ym) = points(frame.get('d'))[:3]
    if max(abs(x0-18.9), abs(xm-203.35), abs(y0-14), abs(ym-167.95)) > .005:
        raise ValueError("unexpected axes")
    dx, dy = 25 / (xm-x0), 5 / (ym-y0)
    # Legend samples are three horizontal-bar segments at the start of a path.
    colors = {}
    for _, line in series:
        x, y = points(line.get('d'))[0]
        if x > 174.99 and y > 130:
            index = round((161.30-y)/7)
            if index not in range(5) or abs(y-161.30+7*index) > .005:
                raise ValueError("unrecognised legend")
            colors[line.get('stroke')] = index
    if sorted(colors.values()) != list(range(5)):
        raise ValueError("incomplete legend")

    clouds = [[] for _ in SIGMAS]
    for i, line in series:
        color = line.get('stroke')
        sx, _, _, sy, tx, ty = map(float, line.get('transform')[7:-1].split(','))
        # Each error bar consists of the spine followed by two caps.
        bars = [points('M '+s) for s in line.get('d').split('M ')[1::3]]
        legend = len(bars) % 2
        bars = bars[legend:]
        n = len(bars)//2
        for j, (vertical, horizontal) in enumerate(zip(bars[:n], bars[n:])):
            (x, bottom), (x2, top) = vertical
            (left, y), (right, y2) = horizontal
            square = paths[i+1+j]
            a, _, b = points(square.get('d'))[:3]
            cx, cy = ((a[0]+b[0])/2-tx)/sx, ((a[1]+b[1])/2-ty)/sy
            if (square.get('fill') != color or x != x2 or y != y2
                    or abs(x-cx) > .005 or abs(y-cy) > .005
                    or not x0 < left <= x <= right < xm
                    or not y0 <= bottom <= y <= top < ym):
                raise ValueError((i, j, 'marker/bar mismatch', x, y, cx, cy, vertical, horizontal))
            # Bottom bars clipped at PC=0 cannot be used to estimate SD.
            if abs(left+right-2*x) > .06 or (bottom > y0 and abs(top+bottom-2*y) > .06):
                raise ValueError("asymmetric error bar")
            clouds[colors[color]].append(((x-x0)*dx, (y-y0)*dy, (right-left)*dx/2, (top-y)*dy))
    if [len(c) for c in clouds] != [21, 24, 24, 22, 22]:
        raise ValueError("incomplete clouds")
    return clouds


def main(pdf, output):
    if hashlib.sha256(pdf.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("expected arXiv:1602.08159v2")
    with tempfile.TemporaryDirectory() as folder:
        svg = Path(folder)/'fig10.svg'
        subprocess.run(['pdftocairo', '-svg', '-f', '13', '-l', '13', pdf, svg], check=True)
        clouds = read(svg)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open('w', newline='') as stream:
        w = csv.writer(stream, lineterminator='\n')
        w.writerow(('sigma', 'point', 'stm', 'pc', 'stm_sd', 'pc_sd'))
        for sigma, cloud in zip(SIGMAS, clouds):
            for j, row in enumerate(cloud, 1):
                w.writerow((sigma, j, *row))


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('pdf', type=Path)
    ap.add_argument('output', type=Path)
    args = ap.parse_args()
    main(args.pdf, args.output)
