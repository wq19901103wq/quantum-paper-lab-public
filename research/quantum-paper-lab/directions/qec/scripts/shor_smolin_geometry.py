"""Post-hoc coordinate sensitivity of Shor & Smolin Fig. 3. Keep the primary test fixed."""
import argparse
from collections import Counter
import csv
import math
from pathlib import Path

from shor_smolin_figure import ARCHIVE, compare, spline_check

# Next visible knot after B on each solid line, from the original EPS paths.
C = {1: (944, 1353), 3: (705, 1584), 5: (652, 1706), 7: (678, 1872)}


def ordinate(k, x):
    # dy_up is the signed offset in EPS units. Smaller ordinates mean larger yields.
    offset = compare(k, x, 601)[-2]
    return 601 - offset if offset is not None else math.inf


def vertical_gap(k, x, y, rounding=.5):
    left = ordinate(k, max(572, x-rounding))
    right = ordinate(k, min(2033, x+rounding))
    return max(0., y-left, right-y)


def intersects(k, x, y, w):
    """Does the curve enter radius 2 of the point's +/-w rounding box?"""
    lo, hi = max(572, x-2-w), min(2033, x+2+w)
    stack = [(lo, hi, ordinate(k, lo), ordinate(k, hi))]
    while stack:
        a, b, top, bottom = stack.pop()
        # Yield increases on this interval. Bound the entire subarc by its rectangle.
        dx = max(0., a-x-w, x-b-w)
        dy = max(0., y-top-w, bottom-y-w)
        if dx*dx + dy*dy > 4:
            continue
        m = (a+b)/2
        h = ordinate(k, m)
        if max(0., abs(m-x)-w)**2 + max(0., abs(h-y)-w)**2 <= 4:
            return True
        if m in (a, b):
            raise ArithmeticError("ambiguous boundary at machine precision")
        stack.extend([(a, m, top, h), (m, b, h, bottom)])
    return False


def diagnose(points):
    early = Counter((k, x, y) for k, x, y, *_ in spline_check(points))
    past_c = set()
    for k, x, y in points:
        if early[k, x, y]:
            early[k, x, y] -= 1
            continue
        section = 'dash' if k % 2 == 0 else ('after_C' if k in past_c else 'B_to_C')
        if C.get(k) == (x, y):
            past_c.add(k)
        delta, passed = compare(k, x, y)[-2:]
        if passed:
            continue
        gap = vertical_gap(k, x, y)
        yield dict(k=k, x=x, y=y, section=section, dy_up=delta, min_vertical_gap=gap,
                   rounding=gap <= .5, horizontal_and_width=gap <= 2,
                   rounding_and_width=gap <= 2.5, radial=intersects(k, x, y, 0.),
                   rounding_and_radial=intersects(k, x, y, .5))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    with ARCHIVE.open() as f:
        points = [(int(k), float(x), float(y)) for k, x, y in list(csv.reader(f))[1:]]
    rows = list(diagnose(points))
    args.output.parent.mkdir(exist_ok=True, parents=True)
    with args.output.open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    print(len(rows), 'primary misses outside the first solid segments')
    for key in list(rows[0])[-5:]:
        print(key, sum(row[key] for row in rows))


if __name__ == '__main__':
    main()
