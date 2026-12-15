"""Read both stroked and filled segments of g2_of_tau.eps, without running EPS."""
import csv
import hashlib
import re
import sys
from pathlib import Path

EPS_SHA = '87dbd5c4b920f17a168196a6b44b87df3d1558537bfc6b52659e567cf417eb74'
# v1 ticks (0, 1 us) and (0, 1.2), before and after the EPS scale and y flip.
X0, X1 = 5+.2*247.5, 5+.2*2047.5
Y0, Y1 = 269-.2*1136.5, 269-.2*139.5
SCALE = (Y1-Y0)/1.2
HALF = .5/SCALE


def read_eps(raw):
    if hashlib.sha256(raw).hexdigest() != EPS_SHA:
        raise ValueError('Expected g2_of_tau.eps from quant-ph/0507065v1')
    red = raw.decode('latin1').split('\n1 0 0 sc\nCM\n')[1].split('\n0 0 0 sc\n')[0]
    segments, points = [], []
    for line in red.splitlines():
        if re.fullmatch(r'[\d.]+ [\d.]+ [ml]', line):
            points.append(tuple(map(float, line.split()[:2])))
        elif line == 'f':
            # Filled hexagon is the convex hull of two axis-aligned 1 pt squares.
            assert len(points) == 6
            x, right = min(p[0] for p in points), max(p[0] for p in points)
            def middle(edge):
                ys = [y for a, y in points if a == edge]
                assert len(ys) == 2 and abs(abs(ys[0]-ys[1])-1) < .001
                return sum(ys)/2
            segments.append(((x+.5, middle(x)), (right-.5, middle(right))))
            points = []
        elif line == 'S':
            # Flat strokes have 0.5 pt of overlap on each end.
            (a, y), (b, yy) = points
            assert y == yy
            segments.append(((5+.2*a+.5, 269-.2*y), (5+.2*b-.5, 269-.2*y)))
            points = []
    assert len(segments) == 500 and not points
    for (_, p), (q, _) in zip(segments, segments[1:]):
        assert max(abs(a-b) for a,b in zip(p,q)) < .001, (p,q)
    nodes = [segments[0][0]] + [s[1] for s in segments]
    for i, (x, y) in enumerate(nodes):
        target = X0+(X1-X0)*i/500
        assert abs(x-target) <= .2001
        # At a fixed x slice the swept square also includes adjacent tilted lines.
        heights = []
        for (a,b),(c,d) in segments[max(0,i-2):i+2]:
            lo, hi = max(target-.5,a), min(target+.5,c)
            if lo <= hi:
                heights.extend(b+(d-b)*(u-a)/(c-a) for u in (lo,hi))
        yield (2*i, x, y, (y-Y0)/SCALE, (min(heights)-Y0-.5)/SCALE,
               (max(heights)-Y0+.5)/SCALE)


if __name__ == '__main__':
    rows = list(read_eps(Path(sys.argv[1]).read_bytes()))
    with Path(sys.argv[2]).open('w', newline='', encoding='utf8') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(('ns','x_pt','y_pt','g2','ink_low','ink_high'))
        writer.writerows(rows)
