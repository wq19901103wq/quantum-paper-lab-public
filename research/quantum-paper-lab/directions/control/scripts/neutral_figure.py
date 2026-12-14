"""Read only the plotting coordinates in d77p3n.eps, never execute PostScript."""
import csv
import hashlib
from pathlib import Path
import re
import tarfile

EPS_SHA = "a29cdf05618fb91b410a2730920111f5fcb8c92293fdfbff6343119c2379b32a"
REFERENCE = Path(__file__).resolve().parents[1] / "results/neutral-gates-20261214/reference.csv"
# y increases downwards. Each tuple is (left, right, bottom, top, xmin, xmax, ymin, ymax).
AXES = {"A": (355, 1341, 1323, 152, 0, 250, 0, .08),
        "B": (1647, 2637, 1323, 153, 2, 5, .99, 1),
        "C": (328, 1341, 2943, 1775, 2, 5, 0, .2),
        "D": (1645, 2637, 2961, 1789, 2, 5, .04, .08)}


def decode(values):
    """MATLAB MP takes its start point and subsequent increments off a stack."""
    *xy, count = map(int, values.split())
    if len(xy) != 2 * count:
        raise ValueError("invalid MP length")
    x, y = xy[-2:]
    yield x, y
    for i in range(len(xy)-4, -1, -2):
        x += xy[i]
        y += xy[i+1]
        yield x, y


def extract(archive):
    with tarfile.open(archive, "r:*") as source:
        raw = source.extractfile("d77p3n.eps").read()
    if hashlib.sha256(raw).hexdigest() != EPS_SHA:
        raise ValueError("unexpected Fig. 3 EPS")
    page = raw.split(b"%%Page: 1 1")[1].decode("latin1")
    groups = []
    for values in re.findall(r"^((?:-?\d+\s+)+)MP stroke", page, re.M):
        points = list(decode(values))
        if len(points) == 5:  # stop before legend boxes
            if len(groups) == 4:
                break
            groups.append([])
        else:
            groups[-1].append(points)
    if list(map(len, groups)) != [20, 2, 4, 2]:
        raise ValueError("unexpected plotting paths")
    waves, fidelity, loss, motion = groups
    curves = {}
    for j in range(5):
        points = []
        for chunk in reversed(waves[4*j:4*j+4]):
            if points and points[-1] != chunk[0]:
                raise ValueError("disconnected A curve")
            points.extend(chunk[1:] if points else chunk)
        curves["A", f"c{8+j}"] = points
    for panel, keys, paths in (("B", ("100", "210"), fidelity),
                               ("C", ("2", "3", "4", "empirical"), loss),
                               ("D", ("static", "moving"), motion)):
        curves.update({(panel, key): path for key, path in zip(keys, paths)})
    return curves


def save_csv(path, rows):
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def reference(archive=None):
    if archive:
        return extract(archive)
    curves = {}
    with REFERENCE.open() as stream:
        for row in csv.DictReader(stream):
            curves.setdefault((row["panel"], row["curve"]), []).append((int(row["u"]), int(row["v"])))
    return curves


def calibrate(panel, points):
    left, right, bottom, top, xmin, xmax, ymin, ymax = AXES[panel]
    dy = (ymax-ymin)/(bottom-top)
    for i, (u, v) in enumerate(points):
        frac = (u-left)/(right-left) if panel == "A" else i/(len(points)-1)
        if abs(u - left - frac*(right-left)) > 1:
            raise ValueError("unexpected abscissa")
        yield xmin+frac*(xmax-xmin), ymin+(bottom-v)*dy, 6.5*dy
