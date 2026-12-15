"""Read ED8a markers and vertical intervals from the publisher PDF (page 28)."""
import argparse
import csv
from pathlib import Path
from xml.etree import ElementTree


def paths(source):
    for node in ElementTree.parse(source).iter():
        transform = node.get("transform", "")
        if not transform.startswith("matrix(") or "stroke" not in node.attrib:
            continue
        sx, a, b, sy, x, y = map(float, transform[7:-1].split(","))
        if a or b or not (67 < x < 165 and 59 < y < 132):
            continue
        words = node.get("d", "").split()
        nums = [float(s) for s in words if s not in ("M", "C", "L", "Z")]
        pts = [(x+sx*i, y+sy*j) for i, j in zip(nums[::2], nums[1::2])]
        yield node.get("stroke"), node.get("stroke-width"), words, pts


def calibrate(ticks, first, last):
    ticks = sorted(ticks)
    if len(ticks) != 6:
        raise ValueError("expected six major ticks")
    def read(t):
        return first+(last-first)*(t-ticks[0])/(ticks[-1]-ticks[0])
    if any(abs(read(t)-first-i*(last-first)/5) > .002 for i, t in enumerate(ticks)):
        raise ValueError("nonlinear tick scale")
    return read


def extract(source):
    xs, ys = [], []
    markers, bars = [], []
    for color, width, ops, pts in paths(source):
        x, y = pts[0]
        if color == "rgb(0%, 0%, 0%)" and len(pts) == 2:
            dx, dy = pts[1][0]-x, pts[1][1]-y
            if 2.67 < dy < 2.71 and abs(y-131.13) < .01:
                xs.append(x)
            if -2.71 < dx < -2.67 and abs(x-68.35) < .01:
                ys.append(y)
        elif width == "0.577" and ops.count("C") == 8:
            markers.append((color, x, (min(p[1] for p in pts)+max(p[1] for p in pts))/2))
        elif width == "0.77" and len(pts) == 2 and abs(x-pts[1][0]) < .001:
            bars.append((color, x, (y+pts[1][1])/2, abs(y-pts[1][1])/2))
    n_of = calibrate(xs, 0, 20)
    r_of = calibrate(ys, 4, 1.5)
    if len(markers) != 60 or len(bars) != 60:
        raise ValueError("expected three 20-point series")
    # Legend: light to dark. Marker outlines differ in colour from the bars.
    def key(row):
        return -float(row[0].split("(")[1].split("%")[0]), row[1]
    rows = []
    for i, (m, b) in enumerate(zip(sorted(markers, key=key), sorted(bars, key=key))):
        d, n = 3+2*(i//20), 1+i%20
        delta = r_of(m[2])-r_of(b[2])
        if max(abs(n_of(p[1])-n) for p in (m, b)) > .002 or abs(delta) >= .001:
            raise ValueError((m, b, n, delta))
        rows.append(dict(distance=d, rounds=n, ratio=round(r_of(m[2]), 6),
                         bar_half=round(abs(r_of(b[3])-r_of(0)), 6),
                         center_minus_bar=round(delta, 7)))
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("svg", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    rows = extract(args.svg)
    with args.output.open("w", newline="") as stream:
        w = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
