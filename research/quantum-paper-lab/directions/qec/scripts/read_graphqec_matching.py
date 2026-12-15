"""Read the d=5 through d=11 closed markers on the lower left of S1 (Poppler 26.06)."""

import argparse
import csv
import math
from pathlib import Path
import re
import xml.etree.ElementTree as ET


def extract(svg):
    colors = {
        "rgb(3.137207%, 26.942444%, 54.017639%)": 5,
        "rgb(31.68335%, 57.658386%, 77.577209%)": 9,
        "rgb(62.321472%, 79.107666%, 87.927246%)": 11,
        "rgb(8.13446%, 38.162231%, 66.174316%)": 7,
    }
    marks = {d: [] for d in (5, 7, 9, 11)}
    gx, gy = set(), set()
    for path in ET.parse(svg).findall(".//{*}path"):
        stroke = path.get("stroke", "")
        if stroke not in colors and not stroke.startswith("rgb(69.018555%"):
            continue
        a, _, _, b, tx, ty = map(float, path.get("transform")[7:-1].split(","))
        data = path.get("d")
        if stroke in colors:
            if ty > 330 and 100 < tx < 330 and data.count("M") == 2 and "Z" in data:
                marks[colors[stroke]].append((tx, ty))
        else:
            x, y, u, v = map(float, re.findall(r"[-+0-9.e]+", data))
            if x == u and min(ty + b * y, ty + b * v) > 320 and tx + a * x < 330:
                gx.add(tx + a * x)
            if y == v and ty + b * y > 320:
                gy.add(ty + b * y)
    if len(gx) != 7 or len(gy) != 6 or any(len(v) != 14 for v in marks.values()):
        raise ValueError((gx, gy, {k: len(v) for k, v in marks.items()}))
    sx = (max(gx) - min(gx)) / math.log10(4)
    sy = (max(gy) - min(gy)) / 5
    for d, points in marks.items():
        for x, y in sorted(points):
            yield (
                d,
                0.002 * 10 ** ((x - min(gx)) / sx),
                10 ** (-1 - (y - min(gy)) / sy),
                sx,
                sy,
            )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("svg", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    values = list(extract(args.svg))
    with args.output.open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["distance", "p", "per_round", "x_pt_per_decade", "y_pt_per_decade"])
        w.writerows(values)
