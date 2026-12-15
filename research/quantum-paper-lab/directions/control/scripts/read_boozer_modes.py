"""Extract both green model lines in Fig. 12 from page 15 exported by pdftocairo."""

import csv
from pathlib import Path
import re
import sys
from xml.etree import ElementTree


def extract(svg):
    panels = {}
    for elem in ElementTree.parse(svg).iter("{http://www.w3.org/2000/svg}path"):
        path = elem.get("d", "")
        if (
            elem.get("stroke") != "rgb(0%, 79.6875%, 40.234375%)"
            or path.count("M") != 1
        ):
            continue
        pts = [
            (float(x), float(y))
            for x, y in re.findall(r"[ML]\s+([\d.]+)\s+([\d.]+)", path)
        ][::-1]
        if len(pts) < 40:
            continue
        x0, y0 = pts[0]
        panel, right, scale, n = {
            1168.515625: ("12c", 2787.5, 0.4, 51),
            3257.5: ("12d", 4980.507812, 2.0, 48),
        }[x0]
        if (
            panel in panels
            or y0 != 4659.492188
            or len(pts) != n
            or not all(a[0] < b[0] for a, b in zip(pts, pts[1:]))
        ):
            raise ValueError("Unexpected path for " + panel)
        panels[panel] = [
            (
                panel,
                (x - x0) * scale / (right - x0),
                (y - y0) * 0.005 / (5803.515625 - y0),
            )
            for x, y in pts
        ]
    return panels["12c"] + panels["12d"]


if __name__ == "__main__":
    with Path(sys.argv[2]).open("w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["panel", "x", "paper"])
        writer.writerows(extract(sys.argv[1]))
