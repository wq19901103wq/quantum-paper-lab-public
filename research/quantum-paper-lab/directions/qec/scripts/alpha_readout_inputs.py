"""Digitize Nature Extended Data Fig. 2a from PMC11602728.1 via Poppler 26.06.0."""
import argparse
from bisect import bisect_left
import csv
import hashlib
from pathlib import Path
import subprocess
import tempfile
import xml.etree.ElementTree as ET

PDF_HASH = '565794ee61a72c7d62a6e094dbd60ed826ddced241bcb7c7d810ae18cc830e28'
# PDF page points from labelled grid lines z=-1,3, density=1,1e-5,
# posterior=1,0. Convert the local SVG paths to page coordinates first.
X0, X3 = 199.640093, 417.772801
LOG_TOP, LOG_BOTTOM = 70.464565, 136.028378
TOP, BOTTOM = 153.655987, 153.655987 + 65.368733 * .998785


def vertices(element):
    a, b, c, d, dx, dy = map(float, element.get('transform')[7:-1].split(','))
    data = element.get('d').split(' Z')[0].split()
    if b or c or data[0] != 'M' or set(data[3::3]) != {'L'}:
        raise ValueError('Expected a simple polyline')
    return [(dx+a*float(x), dy+d*float(y)) for x, y in zip(data[1::3], data[2::3])]


def interpolate(points, x):
    i = bisect_left(points, (x,))
    if i == 0 or i == len(points):
        raise ValueError('Outside sampled path')
    a, b = points[i-1]
    c, d = points[i]
    return b + (d-b)*(x-a)/(c-a)


def extract(svg):
    paths = list(ET.parse(svg).iter())
    density, fills = [[vertices(e) for e in paths if e.get('stroke-width') == width]
                      for width in ('0.611', '0.408')]
    if len(density) != 3 or list(map(len, fills)) != [202, 348, 149]:
        raise ValueError('Unexpected paths. Check PDF and pdftocairo version.')

    def z(x):
        return 4*(x-X0)/(X3-X0)-1

    for state, points in enumerate(density):
        for x, y in points:
            if -1.5 <= z(x) <= 3.5 and 64.21027 <= y <= LOG_BOTTOM:
                yield 'log10_density', state, z(x), (LOG_TOP-y)*5/(LOG_BOTTOM-LOG_TOP)

    # Stack from the top. The green polygon shares the other two boundaries.
    blue, purple = fills[0][1:], sorted([fills[2][0], *fills[2][2:]])
    for boundary in (blue, purple):
        if any(a[0] >= b[0] for a, b in zip(boundary, boundary[1:])):
            raise ValueError('Non-monotone boundary')
    for x in sorted({x for x, _ in blue+purple if -1.5 <= z(x) <= 3.5}):
        upper, lower = interpolate(blue, x), interpolate(purple, x)
        for state, height in enumerate((upper-TOP, lower-upper, BOTTOM-lower)):
            yield 'posterior', state, z(x), height/(BOTTOM-TOP)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pdf', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    if hashlib.sha256(args.pdf.read_bytes()).hexdigest() != PDF_HASH:
        raise ValueError('Expected PMC11602728.1 PDF')
    with tempfile.TemporaryDirectory() as td:
        svg = Path(td)/'fig.svg'
        subprocess.run(['pdftocairo', '-svg', '-f', '20', '-l', '20', args.pdf, svg], check=True)
        rows = list(extract(svg))
    with args.output.open('w', encoding='utf-8', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(['quantity', 'state', 'z', 'paper'])
        writer.writerows(rows)


if __name__ == '__main__':
    main()
