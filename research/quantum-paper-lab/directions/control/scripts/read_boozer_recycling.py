"""Read only the two solid lines on page 15 of quant-ph/0309133v2.

Convert the page with pdftocairo -svg -f 15 -l 15 paper.pdf page.svg.
All tick marks and paths use the same local, upward-pointing y axis.
"""
import argparse
import csv
import re
from xml.etree import ElementTree


def extract(svg):
    curves = {}
    for e in ElementTree.parse(svg).iter("{http://www.w3.org/2000/svg}path"):
        if e.get("stroke") != "rgb(25%, 74.609375%, 99.609375%)":
            continue
        path = e.get("d", "")
        points = [(float(x), float(y)) for x, y in
                  re.findall(r"[ML]\s+([\d.]+)\s+([\d.]+)", path)]
        if len(points) < 40 or path.count("M") != 1:
            continue
        points.reverse()
        if points[0][0] == 1168.515625:
            panel, right, value, expected = "12a", 2787.5, .4, 46
        elif points[0][0] == 3257.5:
            panel, right, value, expected = "12b", 4980.507812, 2., 44
        else:
            continue
        if (panel in curves or len(points) != expected or points[0][1] != 6009.492188
                or any(a[0] >= b[0] for a, b in zip(points, points[1:]))):
            raise ValueError("unexpected path in " + panel)
        curves[panel] = [(panel, (x - points[0][0]) * value / (right - points[0][0]),
                          (y - 6009.492188) * .005 / (7152.5 - 6009.492188))
                         for x, y in points]
    if len(curves) != 2:
        raise ValueError("check source PDF and Poppler version")
    return curves["12a"] + curves["12b"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("svg")
    parser.add_argument("csv")
    args = parser.parse_args()
    rows = extract(args.svg)
    with open(args.csv, "w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(("panel", "x", "paper"))
        writer.writerows(rows)
