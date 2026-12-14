"""Digitize mean curves, not individual trials, from arXiv:1602.08159v2, p. 15.

Use pdftocairo -svg -f 15 -l 15 paper.pdf page.svg. Coordinates below are
in the EPS plot's local space, before the common y-flipping PDF transform.
"""
import argparse
import csv
import re
from pathlib import Path
from xml.etree import ElementTree


def points(data):
    return [(float(x), float(y)) for x, y in
            re.findall(r"[ML]\s+([\d.]+)\s+([\d.]+)", data)]


def curve(vertices):
    # The EPS writer coalesces collinear segments on the integer delay grid.
    out = []
    for x, y in vertices:
        delay = 100 * (x - 42.302134) / (282.349264 - 42.302134)
        d = round(delay)
        value = (y - 25.185911) / (145.203520 - 25.185911)
        if (abs(delay - d) > .015 or not (0 <= value <= 1.00001)
                or (not out and d != 0) or (out and d < len(out))):
            raise ValueError("unexpected panel (a) grid")
        if out:
            start, previous = len(out) - 1, out[-1]
            out.extend(previous + (value - previous) * (i - start) / (d - start)
                       for i in range(start + 1, d))
        out.append(value)
    if len(out) != 101:
        raise ValueError("incomplete panel (a)")
    return out


def extract(svg):
    paths = list(ElementTree.parse(svg).iter("{http://www.w3.org/2000/svg}path"))
    # Fig. 11a legend: red, green, blue, magenta. Ignore the thin overlays.
    colors = {(1, 0, 0): 1, (0, 1, 0): 2, (0, 0, 1): 5, (1, 0, 1): 10}
    means, totals = {}, []
    for path in paths:
        width = float(path.get("stroke-width", "0"))
        data = path.get("d", "")
        if width == 1.573 and data.count("L") > 20:
            color = tuple(int(float(c) > 50) for c in re.findall(r"([\d.]+)%", path.get("stroke")))
            v = colors[color]
            if v in means or data.count("M") != 1:
                raise ValueError("ambiguous mean curve")
            means[v] = curve(points(data))
        elif width == .279 and data.count("M") == 13:
            # Panel b packs twelve error-bar strokes and the mean in a single path.
            for x, y in points("M" + data.rsplit("M", 1)[1]):
                v = (x - 339.439816) * 11 / (459.326402 - 339.439816)
                if abs(v - round(v)) > .003:
                    raise ValueError("unexpected panel (b) grid")
                totals.append((round(v), 60 * (y - 25.078709) / (144.913680 - 25.078709)))
    if sorted(means) != [1, 2, 5, 10] or [v for v, _ in totals] != sorted(means):
        raise ValueError("missing Fig. 11 paths, check PDF and Poppler version")
    for v, capacity in totals:
        for delay, value in enumerate(means[v]):
            yield v, delay, value
        yield v, "total", capacity


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("svg", type=Path)
    parser.add_argument("csv", type=Path)
    args = parser.parse_args()
    rows = list(extract(args.svg))
    with args.csv.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["V", "delay", "paper"])
        writer.writerows(rows)
