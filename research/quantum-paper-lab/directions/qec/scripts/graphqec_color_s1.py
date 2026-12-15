"""Recover the dark blue distance-three markers from page 32 (pdftocairo SVG)."""
import argparse
import csv
import math
import re
import xml.etree.ElementTree as ET
from pathlib import Path


def extract(svg):
    grid_x, grid_y, marks = set(), set(), {"GraphQEC": [], "ConcatMatching": []}
    for path in ET.parse(svg).findall(".//{*}path"):
        stroke = path.get("stroke", "")
        if not stroke.startswith(("rgb(3.137207%, 18.", "rgb(69.018555%")):
            continue
        a, _, _, d, tx, ty = map(float, path.get("transform")[7:-1].split(","))
        data = path.get("d")
        xy = list(map(float, re.findall(r"[-+0-9.e]+", data)))
        if stroke.startswith("rgb(69."):
            x0, y0, x1, y1 = xy
            if x0 == x1 and min(ty+d*y0, ty+d*y1) > 320:
                grid_x.add(tx+a*x0)
            if y0 == y1 and ty+d*y0 > 320:
                grid_y.add(ty+d*y0)
        elif ty > 330 and tx > 100 and data.count("M") == 2:
            key = "ConcatMatching" if "Z" in data else "GraphQEC"
            marks[key].append((tx, ty))
    # Two lower panels. Vertical minor grids 2..8 times 10^-3, horizontal decades.
    xs, ys = sorted(grid_x), sorted(grid_y)
    if len(xs) != 14 or len(ys) != 6:
        raise ValueError((xs, ys))
    yscale = (ys[-1] - ys[0])/5
    for key, offset in (("ConcatMatching", 0), ("GraphQEC", 7)):
        xscale = (xs[offset+6]-xs[offset])/math.log10(4)
        if len(marks[key]) != 14:
            raise ValueError((key, len(marks[key])))
        for x, y in sorted(marks[key]):
            yield [key, .002*10**((x-xs[offset])/xscale),
                   10**(-1-(y-ys[0])/yscale), xscale, yscale]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("svg", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    with args.output.open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["method", "p", "per_round", "x_pt_per_decade", "y_pt_per_decade"])
        writer.writerows(extract(args.svg))
