"""Read symbols and bars from the Colmenarez logical-plus figure, via pdftocairo."""

import argparse
from collections import defaultdict
import csv
import hashlib
from pathlib import Path
import subprocess
import tempfile

from colmenarez_compare import COLORS, PANELS, axes, color, locate, numbers, paths

PDF_SHA256 = "898c3e0d054c8bf6caf81670c6112bd625c1dc72851bfd18ba79a57e91523f26"


def pair(markers, bars):
    """Match symbols and symmetric bars in probability, not log, coordinates."""
    if markers.keys() != bars.keys():
        raise ValueError("Unmatched coordinates")
    refs = {}
    for k, values in markers.items():
        panel, d, index = k
        for (q, method), (low, high) in zip(
            sorted(values), sorted(bars[k], key=sum), strict=True
        ):
            if not (
                0 < low <= q <= high < 1 and abs((low + high) / 2 - q) <= 0.0003 * q
            ):
                raise ValueError(f"Unmatched interval {k}")
            key = PANELS[panel][0], method, d, index
            row = (float(q), float((high - low) / 2))
            if key in refs and (method != "ME" or row != refs[key]):
                raise ValueError(f"Inconsistent duplicate {key}")
            refs[key] = row
    return refs


def extract(svg):
    items = paths(svg)
    scales = axes(items, False)
    markers, bars = defaultdict(list), defaultdict(list)
    transforms = set()
    for i in items:
        d = COLORS.get(color(i.get("stroke", "")))
        if not d or i.get("stroke-width") != "1" or i.get("fill") != "none":
            continue
        xy = numbers(i["d"])
        if len(xy) == 4 and xy[0] == xy[2]:
            panel, j, yf = locate(scales, xy[0])
            bars[panel, d, j].append((10 ** yf(xy[1]), 10 ** yf(xy[3])))
            transforms.add(tuple(numbers(i["transform"])))
    ((sx, b, c, sy, dx, dy),) = transforms
    if b or c:
        raise ValueError("Unexpected coordinate transform")
    # One nearly collinear vertex in b is absent from the polyline. All
    # circular and triangular symbols survive, including at that coordinate.
    for i in items:
        d = COLORS.get(color(i.get("fill", "")))
        if not d:
            continue
        xy = numbers(i["d"])
        circle = " C " in i["d"]
        if circle:
            x, y = numbers(i["transform"])[-2:]
        elif len(xy) == 8:
            x, y = (max(xy[::2]) + min(xy[::2])) / 2, xy[1]
        else:
            raise ValueError("Unknown symbol")
        panel, j, yf = locate(scales, (x - dx) / sx)
        method = PANELS[panel][1] if circle else "ME"
        markers[panel, d, j].append((10 ** yf((y - dy) / sy), method))
    refs = pair(markers, bars)
    if sum(map(len, markers.values())) != 487 or len(refs) != 362:
        raise ValueError("Incomplete reference")
    return refs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if hashlib.sha256(args.pdf.read_bytes()).hexdigest() != PDF_SHA256:
        parser.error("Expected fig5-plus-new.pdf from arXiv:2601.05113")
    with tempfile.TemporaryDirectory() as tmp:
        svg = Path(tmp) / "figure.svg"
        subprocess.run(["pdftocairo", "-svg", args.pdf, svg], check=True)
        refs = extract(svg)
    args.output.parent.mkdir(exist_ok=True, parents=True)
    with args.output.open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["layout", "scheme", "d", "index", "figure", "half_bar"])
        for k in sorted(refs):
            w.writerow([*k, *refs[k]])


if __name__ == "__main__":
    main()
