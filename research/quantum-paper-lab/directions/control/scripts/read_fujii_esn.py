"""Recover Fig. 14 squares and SDs from 1602.08159v2 (Poppler 26.06.0)."""
import argparse
import csv
import hashlib
from pathlib import Path
import subprocess
import tempfile
from xml.etree import ElementTree

from read_fujii_size import DIGEST, points


def read(svg):
    paths = list(ElementTree.parse(svg).iter('{http://www.w3.org/2000/svg}path'))
    frame = paths[302]
    (x0, y0), _, (x1, y1) = points(frame.get('d'))[:3]
    if max(abs(x0-18.9), abs(y0-14), abs(x1-203.35), abs(y1-167.95)) > .01:
        raise ValueError('unexpected plot frame')
    dx, dy = 18/(x1-x0), 8/(y1-y0)
    sx, _, _, sy, tx, ty = map(float, frame.get('transform')[7:-1].split(','))
    for k in range(16):
        i = 303 + 43*k
        case, color = ('II', 'rgb(100%, 0%, 0%)') if k < 8 else ('I', 'rgb(0%, 0%, 100%)')
        size = (10, 20, 30, 50, 100, 200, 300, 500)[k % 8]
        lines = paths[i:i+3]
        if any(p.get('transform') != frame.get('transform') or p.get('stroke') != color
               for p in lines):
            raise ValueError('unexpected path layout')
        # Poppler splits each series across three paths, sometimes between the end caps.
        bars = [points('M '+part) for p in lines for part in p.get('d').split('M ')[1:]]
        if len(bars) != 240 or any(len(b) != 2 for b in bars):
            raise ValueError('incomplete error bars')
        for j, marker in enumerate(paths[i+3:i+43]):
            (x, lo), (xx, hi) = bars[3*j]
            (left, y), (right, yy) = bars[120+3*j]
            (a, b), _, (c, d) = points(marker.get('d'))[:3]
            if (marker.get('fill') != color or x != xx or y != yy or right < left or hi < lo
                    or abs(((a+c)/2-tx)/sx-x) > .01 or abs(((b+d)/2-ty)/sy-y) > .01
                    or max(abs(left+right-2*x), abs(lo+hi-2*y)) > .065):
                raise ValueError((case, size, j, x, y, lo, hi, left, right))
            yield (case, size, j+1, (x-x0)*dx+2, (y-y0)*dy-1, (right-left)*dx/2, (hi-lo)*dy/2)


def extract(pdf, output):
    if hashlib.sha256(pdf.read_bytes()).hexdigest() != DIGEST:
        raise ValueError('expected arXiv:1602.08159v2')
    with tempfile.TemporaryDirectory() as folder:
        svg = Path(folder)/'fig14.svg'
        subprocess.run(['pdftocairo', '-svg', '-f', '17', '-l', '17', pdf, svg], check=True)
        rows = list(read(svg))
    if len(rows) != 640:
        raise ValueError('incomplete figure')
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open('w', newline='') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(('case', 'size', 'point', 'stm', 'pc', 'stm_sd', 'pc_sd'))
        writer.writerows(rows)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pdf', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    extract(args.pdf, args.output)
