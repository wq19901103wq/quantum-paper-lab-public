"""Read the seven paths in Shor & Smolin Fig. 3 and compare the per-pair yield."""
import argparse
import csv
import hashlib
import itertools
import math
import re
from pathlib import Path

from cat_capacity import single_rate

EPS = "81ac05098245a339bef2178e09d9db6e49dad4f1f071c6a8300af762a9c75e0f"
ARCHIVE = Path(__file__).resolve().parents[1] / "results/shor-smolin-20261217/figure-points.csv"


def points(path):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != EPS:
        raise ValueError("expected sschart.eps from quant-ph/9604006v2")
    # The source draws k in order, alternating solid strokes and filled dashes.
    paths = re.findall(r"(\d+ \d+ M\n(?:\d+ \d+ L\n)+)(CM|cp)", raw.decode("latin1"))
    for k, (op, group) in enumerate(itertools.groupby(paths, lambda p: p[1]), 1):
        if op != ("CM" if k % 2 else "cp") or k > 7:
            raise ValueError("unexpected path order")
        previous = None
        for data, _ in group:
            xy = [tuple(map(int, line.split()[:2])) for line in data.splitlines()]
            if op == "CM":
                # Adjacent paths share the last point. Intermediate vertices
                # include the smoothed segments at the bottom of the log axis.
                samples = xy
            else:
                if len(xy) != 4:
                    raise ValueError("malformed dash")
                samples = [tuple(sum(axis)/4 for axis in zip(*xy))]
            for x, y in samples:
                if (x, y) != previous and 572 <= x <= 2033 and 601 <= y <= 2345:
                    yield k, x, y
                previous = x, y


def compare(k, x, y):
    f = 0.8095 + (x-572)*0.0055/1461
    paper = 10**(-1 - (y-601)*5/1744)
    value = single_rate(k, f)
    dy = math.log10(value/paper)*1744/5 if value > 0 else None
    return k, x, y, f, paper, value, value-paper, dy, dy is not None and abs(dy) <= 2


def spline_check(rows):
    """Post-hoc geometry diagnostic. A,B,C are knots read from the EPS, not yields."""
    knots = {1: ((891, 19087), (917, 1466), (944, 1353)),
             3: ((652, 19087), (678, 1806), (705, 1584)),
             5: ((599, 19087), (625, 1861), (652, 1706)),
             7: ((625, 19087), (652, 2085), (678, 1872))}
    for k, (a, b, c) in knots.items():
        # Uniform Catmull-Rom from B back to A with a repeated start knot.
        def point(t):
            return tuple(v + (u-w)*t/2 + (3*u-5*v+2*w)*t*t/2 + (-2*u+3*v-w)*t**3/2
                         for u, v, w in zip(a, b, c))
        candidates = [point(j/256) for j in range(257)]
        for label, x, y in rows:
            if label != k:
                continue
            j = min(range(257), key=lambda i: math.dist((x, y), candidates[i]))
            u, v = candidates[j]
            yield k, x, y, j, u, v, round(u) == x and round(v) == y
            if (x, y) == b:
                break


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--eps", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    args.output.mkdir(exist_ok=True, parents=True)
    if args.eps:
        rows = list(points(args.eps))
    else:
        with ARCHIVE.open() as f:
            rows = [(int(k), float(x), float(y)) for k, x, y in list(csv.reader(f))[1:]]
    if set(k for k, _, _ in rows) != set(range(1, 8)):
        raise ValueError("incomplete series")
    with (args.output / "figure-points.csv").open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["k", "x", "y"])
        writer.writerows((k, float(x), float(y)) for k, x, y in rows)
    with (args.output / "spline.csv").open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["k", "x", "y", "j", "spline_x", "spline_y", "rounds_to_vertex"])
        writer.writerows(spline_check([(k, float(x), float(y)) for k, x, y in rows]))
    with (args.output / "figure.csv").open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["k", "x", "y", "f", "paper", "local", "delta", "dy_up", "within"])
        writer.writerows(compare(k, float(x), float(y)) for k, x, y in rows)


if __name__ == "__main__":
    main()
