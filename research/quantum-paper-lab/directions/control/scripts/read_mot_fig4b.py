"""Read Fig. 4b (simulation) from the published PDF, page 6. Requires pdftocairo."""
import argparse
import csv
import hashlib
from pathlib import Path
import subprocess
import tempfile
import xml.etree.ElementTree as ET

import numpy as np

PDF_SHA256 = "ebd760d0b4bf8925109bc99e8d1af2665675748414ab2d7924de05c9b2df6e03"
# Tick centres in the page-6 SVG, x ticks 1 and 25, y ticks 0 and 8.
X = np.linspace(330.712763, 419.417876, 25)
Y_ZERO, Y_EIGHT = 121.622011, 66.868604


def contour(path):
    """Expand the colored stroke outlines (absolute moveto, lineto, cubic)."""
    tokens = iter(path.split())
    xy = lambda: np.array([float(next(tokens)), float(next(tokens))])
    points = []
    for cmd in tokens:
        if cmd in ("M", "L"):
            points.append(xy())
        elif cmd == "C":
            a, b, c, d = points[-1], xy(), xy(), xy()
            t = np.linspace(0, 1, 33)[1:, None]
            points.extend((1-t)**3*a + 3*(1-t)**2*t*b + 3*(1-t)*t**2*c + t**3*d)
        else:
            raise ValueError(f"Unexpected SVG command {cmd}")
    return np.array(points)


def midpoint(points, x):
    a, b = points[:-1], points[1:]
    cross = (a[:, 0] > x) != (b[:, 0] > x)
    a, b = a[cross], b[cross]
    if len(a) != 2:
        raise ValueError(f"Expected two stroke edges at x={x}")
    y = a[:, 1] + (x-a[:, 0]) * (b[:, 1]-a[:, 1]) / (b[:, 0]-a[:, 0])
    return y.mean()


def read_curve(points):
    # Interpolate each straight span away from its rounded joins, then average
    # adjacent endpoint estimates. This also works at the steep terminal ramp.
    left = X[:-1] + .35*np.diff(X)
    right = X[:-1] + .65*np.diff(X)
    yl = np.array([midpoint(points, x) for x in left])
    yr = np.array([midpoint(points, x) for x in right])
    slope = (yr-yl)/(right-left)
    starts = yl + slope*(X[:-1]-left)
    ends = yr + slope*(X[1:]-right)
    return np.r_[starts[0], (starts[1:]+ends[:-1])/2, ends[-1]]


def units(y):
    return (Y_ZERO-y)*8/(Y_ZERO-Y_EIGHT)


def extract(pdf, output):
    if hashlib.sha256(pdf.read_bytes()).hexdigest() != PDF_SHA256:
        raise ValueError("The tick calibration is for the journal PDF (page 6)")
    with tempfile.TemporaryDirectory() as temp:
        svg = Path(temp) / "figure.svg"
        subprocess.run(["pdftocairo", "-svg", "-f", "6", "-l", "6", pdf, svg], check=True)
        paths = ET.parse(svg).findall(".//{*}path")
    # The PDF contains outlined strokes; ignore the separately drawn uncertainty bands.
    blue, red, black = (paths[i] for i in (376, 389, 390))
    for p, color in zip((blue, red, black), ("0%, 0%, 100%", "100%, 0%, 0%", "0%, 0%, 0%")):
        if p.get("fill") != f"rgb({color})" or not p.get("d").startswith("M 33"):
            raise ValueError("Unexpected page layout or pdftocairo output")
    blue_vals, red_vals = [units(read_curve(contour(p.get("d")))) for p in (blue, red)]
    opt = contour(black.get("d"))
    before, after = units(np.array([midpoint(opt, X[8]), midpoint(opt, X[18])]))
    with output.open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["step", "no_shift", "with_shift", "initial_optimum", "shifted_optimum"])
        for j in range(25):
            writer.writerow([j+1, *[f"{v:.3f}" for v in (blue_vals[j], red_vals[j], before, after)]])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    extract(args.pdf, args.output)
