"""Additional vector paths in Fig. 6 and 7. Retain off-axis data separately."""
import argparse
import csv
import hashlib
from pathlib import Path
import re
import subprocess
import tempfile
from xml.etree import ElementTree

import read_detection_variance as fig


def extract(svg):
    previous = fig.PANELS
    try:
        fig.PANELS = {'175.554': (6, 1000, {fig.BLUE: 'roi'}),
                      '515.739': (7, 1000, {fig.BLUE: 'unsupervised', fig.RED: 'wiener35',
                                             fig.GREEN: 'wiener3', fig.BROWN: 'wiener10'})}
        rows = [(*r, 'visible') for r in fig.curves(svg)]
    finally:
        fig.PANELS = previous
    # ROI2 squares are covered by the legend or clipped after 15 ms.
    paths = list(ElementTree.parse(svg).iter('{http://www.w3.org/2000/svg}path'))
    panel = [p for p in paths if p.get('transform', '').endswith('175.554)')]
    def pairs(p):
        return [(float(x), float(y)) for x, y in re.findall(
            r'[ML] ([-.0-9]+) ([-.0-9]+)', p.get('d'))]
    ticks = [pairs(p)[:6:2] for p in panel if p.get('stroke') == 'rgb(50%, 50%, 50%)'
             and len(pairs(p)) == 12 and pairs(p)[0][0] == pairs(p)[2][0]]
    (axis,) = ticks
    y0, dy = axis[0][1], (axis[-1][1]-axis[0][1])/1000
    for dashed, kind in enumerate(('empty','occupied')):
        def path_for(color):
            return next(p for p in panel if p.get('fill') == 'none' and
                        p.get('stroke') == color and len(pairs(p)) == 12 and
                        bool(p.get('stroke-dasharray')) == bool(dashed))
        red, blue = path_for(fig.RED), path_for(fig.BLUE)
        width = float(red.get('stroke-width'))
        markers = [p for p in panel if p.get('stroke') == fig.RED and 'Z' in p.get('d')
                   and ('C' in p.get('d')) == (kind == 'empty')]
        if width != .3985 or len(markers) != (7 if dashed else 12):
            raise ValueError('unexpected linewidth or marker count')
        for i,(ms,(x,y),(bx,_)) in enumerate(zip(fig.EXPOSURES,pairs(red),pairs(blue),strict=True)):
            if abs(x-bx) > .005:
                raise ValueError('exposure mismatch')
            if i < len(markers):
                coords = [float(t) for t in re.findall(r'[-.0-9]+',markers[i].get('d'))]
                for v, center in [(coords[::2], x),(coords[1::2],y)]:
                    if abs((max(v)+min(v))/2-center) > .005:
                        raise ValueError('marker mismatch')
            status = 'visible' if not dashed or ms <= 15 else 'legend' if ms <= 30 else 'partial' if ms == 35 else 'clipped'
            rows.append((6,'roi2',kind,ms,(y-y0)/dy,width/(2*dy),status))
    return sorted(rows)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('pdf', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    if hashlib.sha256(args.pdf.read_bytes()).hexdigest() != fig.PDF_SHA:
        raise ValueError('expected arXiv:2409.16856v1')
    with tempfile.TemporaryDirectory() as folder:
        svg = Path(folder)/'page6.svg'
        subprocess.run(['pdftocairo','-svg','-f','6','-l','6',args.pdf,svg],check=True)
        rows = extract(svg)
    if len({r[:4] for r in rows}) != 144 or len(rows) != 144:
        raise ValueError('unexpected points')
    with args.output.open('w',newline='') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow(('figure','method','kind','exposure_ms','paper','tolerance','visibility'))
        w.writerows(rows)


if __name__ == '__main__':
    main()
