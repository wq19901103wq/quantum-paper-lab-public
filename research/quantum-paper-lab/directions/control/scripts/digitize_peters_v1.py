"""Read the curves and the log-density panels directly from Peters v1, pp. 5-6."""
import argparse
import hashlib
from pathlib import Path
import re
import subprocess
import tempfile
from xml.etree import ElementTree

import numpy as np
from PIL import Image

from sample_peters_v1 import GRID, MODELS

PAPER = "ee1705e9cf88b36bdbb062cd2b19dad87ef11cef74883ac02b509b6b8af8daf5"
# Tick coordinates in the two original vector figures (before the page transform).
AXES = [
    (70.720, 237.655, -100, 100, 609.784, 813.587, 0, 1),
    (400.977, 510.527, -50, 50, 609.784, 793.566, 0, 1200),
    (662.889, 829.824, -100, 100, 609.784, 796.881, 0, 500),
    (64.359, 239.639, 0, 80, 326.851, 529.316, 0, 1),
    (397.229, 535.610, 20, 80, 326.851, 510.043, 0, 1000),
    (656.528, 831.808, 0, 80, 326.851, 531.622, 0, 500),
    (658.803, 832.965, -.4, .4, 55.530, 241.273, -400, 400),
]
IDEAL = [(101.790, 395.260, -100, 100, 42.693, 292.774, 0, 1),
         (514.452, 822.602, 0, 80, 42.693, 292.774, 0, 1)]
COLORS = ("rgb(0%, 44.", "rgb(83.5", "rgb(0%, 61.")


def numbers(s):
    return np.array([float(f) for f in re.findall(r"-?[0-9.]+", s)])


def coordinates(points, axis):
    x, y = points.T
    a, b, u, v, c, d, w, z = axis
    return (x-a)*(v-u)/(b-a)+u, (y-c)*(z-w)/(d-c)+w


def paths(pdf, dest, page):
    svg = dest/f"{page}.svg"
    subprocess.run(["pdftocairo", "-svg", "-f", str(page), "-l", str(page), pdf, svg], check=True)
    return ElementTree.parse(svg).findall(".//{*}path")


def curves(pdf, dest):
    # Each filled polygon starts at the noisy left endpoint, follows the
    # ideal line, then traces the noisy line in reverse order.
    a = paths(pdf, dest, 5)
    blue = [p for p in a if p.get("stroke", "").startswith(COLORS[0]) and len(p.get("d")) > 400]
    fill = [p for p in a if p.get("fill", "").startswith("rgb(90.19") and len(p.get("d")) > 900]
    fig3 = []
    for j, axis in enumerate(IDEAL):
        xx, yy = coordinates(numbers(blue[j].get("d")).reshape(-1, 2), axis)
        n = len(xx)
        mat = numbers(blue[j].get("transform"))
        points = numbers(fill[j].get("d")).reshape(-1, 2)
        px, py = coordinates((points-mat[4:])/mat[[0, 3]], axis)
        np.testing.assert_allclose(px[1:n+1], xx, atol=.01)
        np.testing.assert_allclose(py[1:n+1], yy, atol=.00005)
        np.testing.assert_allclose(px[n+1:2*n+1][::-1], xx, atol=.01)
        fig3.extend(zip(xx, yy, py[n+1:2*n+1][::-1]))
    np.testing.assert_allclose(np.array(fig3)[:, 0], [x for _, x in GRID], atol=.01)
    sweeps = np.full((len(GRID), 3, 3), np.nan)
    force = {}
    scales = []
    lines = [p for p in paths(pdf, dest, 6) if p.get("stroke", "").startswith(COLORS)
             and len(p.get("d")) > 220]
    if len(lines) != 20:
        raise ValueError("unexpected number of line series")
    for i, p in enumerate(lines):
        panel = i//3
        m = next(k for k, c in enumerate(COLORS) if p.get("stroke").startswith(c))
        x, y = coordinates(numbers(p.get("d")).reshape(-1, 2), AXES[panel])
        if panel == 6:
            force[MODELS[m]] = np.stack([x, y], axis=1)
        else:
            axis = "detuning" if panel < 3 else "photon_number"
            np.testing.assert_allclose(x, np.rint(x), atol=.01)
            for a, b in zip(x, y):
                sweeps[GRID.index((axis, round(a))), m, panel%3] = b
            scales.append(abs(numbers(p.get("transform"))[3]))
    return dict(fig3=np.array(fig3)[:, 1:], fig4=sweeps, scale4=np.mean(scales),
                scale3=abs(mat[3]), **force)


def histogram(dest, offset):
    def read(i):
        with Image.open(dest/f"img-{i+offset:03}.png") as im:
            return np.asarray(im.convert("RGB"), dtype=float)
    def centers(a):
        y, x = (np.floor((np.arange(50)+.5)*s/50).astype(int) for s in a.shape[:2])
        return a[y[:, None], x][::-1].transpose(1, 0, 2)
    rgb, mask = centers(read(0)), centers(read(1))[:, :, 0] > 0
    bar = read(2)[::-1, 0]
    palette = bar[np.r_[True, (np.diff(bar, axis=0) != 0).any(axis=1)]]
    if len(palette) != 256:
        raise ValueError("unexpected PDF color scale")
    distances = np.linalg.norm(rgb[mask, None]-palette, axis=2)
    # A decade spans 47.6672 vector units. The colorbar is 84.9% of 208.96 units.
    log_max = 2*(148.406-59.710759)/((202.712402-59.710759)/3)
    counts = np.zeros((50, 50))
    counts[mask] = 10**(log_max*(distances.argmin(axis=1)+.5)/256)
    return counts


def digitize(pdf, output):
    if hashlib.sha256(pdf.read_bytes()).hexdigest() != PAPER:
        raise ValueError("requires arXiv v1")
    with tempfile.TemporaryDirectory() as tmp:
        dest = Path(tmp)
        data = curves(pdf, dest)
        subprocess.run(["pdfimages", "-f", "6", "-l", "6", "-png", pdf, dest/"img"], check=True)
        bounds = [((np.array([57.785386, 234.010269])-145.370349)*.4/(192.685912-98.054787)),
                  ((np.array([353.865863, 530.098618])-441.513808)*.5/(495.119742-387.907874))]
        np.savez_compressed(output, hist=np.stack([histogram(dest, i) for i in (0, 3)]),
                            bounds=bounds, **data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    digitize(args.pdf, args.output)
