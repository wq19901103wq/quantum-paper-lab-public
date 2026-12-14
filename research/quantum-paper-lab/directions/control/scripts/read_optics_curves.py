"""Recover plotted vertices from the two arXiv v2 PDFs with pdftocairo 26.06.

Path numbers include definitions. Tick anchors are in page points after the
SVG affine transform. Fail closed on a changed PDF or incompatible SVG.
"""
import csv
import hashlib
from pathlib import Path
import re
import subprocess
import tempfile
import xml.etree.ElementTree as ET

import numpy as np

SHA256 = {
    "qnd": "7a3625cd45980e1f0f2029f4566976287e2af66224555333e01370ed7f8a9791",
    "boozer": "606eff2af703b48f3bee8d4f081348556a9a6d54d6ea701c2f677ae7a6563f8b",
}

# page, x and y tick pairs (position A/B, label A/B), inclusive path ranges.
QND = {
    "4": (9, (367.629, 540.648, .1, 10), (146.234, 56.414, .1, 10),
          dict(SQL=(432, 432), conv=(433, 434), si=(435, 436), vo=(437, 437),
               sv=(438, 438), fixed=(445, 447))),
    "10": (17, (340.9453125, 539.5703125, .3, 30), (185.488, 56.594, -1, 2.5),
           {k: (i, i) for i, k in enumerate(("xi1", "xi2", "d1", "d2"), 352)}),
    "12": (24, (110.887, 274.984, .1, 10), (159.312, 58.422, 1, 7),
           {"universal": (345, 346)}),
    "13": (24, (97.234, 274.359, .1, 10), (341.742, 230.707, 1, 20),
           {"1": (449, 488), "3.2": (489, 549), "0.32": (550, 572)}),
    "14": (25, (99.387, 277.238, .1, 10), (158.309, 56.289, .1, 10),
           {"1": (409, 469), "3.2": (470, 530), "0.56": (531, 591),
            "0.32": (592, 652), "SQL": (656, 715)}),
}

# x ticks 0 and 50, y tick pair, frame height, first path. Every other
# path is a plotting stroke. Fig. 8d has an intermediate tick at 100.
LASER = {
    "7a": (128.055, 297.129, (164.406, 57.414, 0, 7.5), 108.566, 311),
    "7b": (358.555, 528.930, (163.211, 57.250, 0, 1), 110.848, 367),
    "7c": (123.820, 301.363, (273.844, 181.840, -.1, .2), 110.742, 235),
    "7d": (358.555, 528.766, (277.051, 165.766, 0, 40), 111.285, 277),
    "8a": (129.105, 296.730, (163.504, 73.305, 0, 7.5), 109.218, 349),
    "8b": (357.883, 529.062, (162.102, 56.227, 0, 1), 110.996, 405),
    "8c": (125.117, 300.879, (270.727, 170.129, -.001, .001), 110.562, 274),
    "8d": (358.047, 528.957, (275.035, 220.188, 90, 100), 110.403, 315),
}
PANELS = {"a": ["normalized", "semiclassical"], "b": ["e4", "e3", "g4", "g3"],
          "c": ["Q", "g2", "n"], "d": ["R"]}


DETUNING_TICKS = (181.246, 75.539, 0, .08)


def full_scale(panel):
    if panel == "10":
        a, b, lo, hi = DETUNING_TICKS
        return (184.152 - 64.129) * (hi-lo) / (a-b)
    _, _, (a, b, lo, hi), height, _ = LASER[panel]
    return height * abs((hi - lo) / (b - a))


def calibrate(v, ticks, log=False):
    a, b, lo, hi = ticks
    t = (v - a) / (b - a)
    return lo * (hi / lo)**t if log else lo + (hi - lo) * t


def numbers(s):
    return [float(n) for n in re.findall(r"-?[0-9.]+(?:e[+-]?\d+)?", s)]


def join(paths, indices):
    chunks = []
    for i in indices:
        p = paths[i]
        if "stroke-width" not in p.attrib or set(re.findall("[a-zA-Z]", p.get("d"))) != {"M", "L"}:
            raise ValueError(f"Unexpected SVG path {i}")
        xy = np.array(numbers(p.get("d"))).reshape(-1, 2)
        a, b, c, d, e, f = numbers(p.get("transform", "1 0 0 1 0 0"))
        v = xy @ [[a, b], [c, d]] + [e, f]
        if chunks and np.linalg.norm(chunks[-1][-1] - v[0]) > .01:
            raise ValueError(f"Disconnected path {i}")
        chunks.append(v)
    points = np.concatenate(chunks)
    return points[np.r_[True, np.any(np.abs(np.diff(points, axis=0)) > 1e-7, axis=1)]]


def panels(paper):
    if paper == "qnd":
        for fig, (page, xs, ys, spans) in QND.items():
            for name, (start, stop) in spans.items():
                yield fig, page, xs, ys, name, range(start, stop + 1)
    else:
        for fig, (a, b, ys, _, start) in LASER.items():
            for j, name in enumerate(PANELS[fig[1]]):
                i = start + 4 * j
                ids = range(i, i + 4, 2)
                if name == "semiclassical":
                    ids = range(start + 12, start + 24, 2)
                yield fig, int(fig[0]) + 2, (a, b, 0, 50), ys, name, ids

        for j, intensity in enumerate(("0.1", "1", "10")):
            start = 410 + 6*j
            yield "10", 12, (221.098, 415.348, -40, 40), DETUNING_TICKS, intensity, range(start, start+6, 2)


def extract(paper, pdf):
    if hashlib.sha256(Path(pdf).read_bytes()).hexdigest() != SHA256[paper]:
        raise ValueError("Expected the specified arXiv v2 PDF")
    pages = {}
    with tempfile.TemporaryDirectory() as tmp:
        for fig, page, xs, ys, name, ids in panels(paper):
            if page not in pages:
                svg = Path(tmp) / f"page{page}.svg"
                subprocess.run(["pdftocairo", "-svg", "-f", str(page), "-l", str(page),
                                str(pdf), str(svg)], check=True)
                pages[page] = list(ET.parse(svg).iter("{http://www.w3.org/2000/svg}path"))
            xy = join(pages[page], ids)
            if paper == "qnd" and len(xy) > 101:
                xy = xy[np.linspace(0, len(xy)-1, 101).round().astype(int)]
            x = calibrate(xy[:, 0], xs, paper == "qnd")
            y = calibrate(xy[:, 1], ys, paper == "qnd" and fig != "10")
            if paper == "qnd" and fig == "10":
                if x.min() < .3-1e-7 or x.max() > 30+1e-7:
                    raise ValueError("Unexpected filter parameter range")
                x = np.clip(x, .3, 30.)
            if paper == "boozer" and np.any(np.diff(x) < 0):
                raise ValueError(f"Nonmonotone x {fig} {name}")
            yield from ((fig, name, a, b) for a, b in zip(x, y))


def write_csv(path, columns, rows):
    with path.open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(columns.split())
        w.writerows(rows)
