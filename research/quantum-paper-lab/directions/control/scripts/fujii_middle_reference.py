"""Recover Fig. 5 middle heatmap knots from vector colours, independently check contours."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import xml.etree.ElementTree as ET

import numpy as np
from scipy.interpolate import RegularGridInterpolator
from scipy.spatial import cKDTree

from fujii_capacity_sweep import TAUS, reference
from fujii_fig5_compare import coords
from fujii_reservoir_capacity import VIRTUAL_NODES

PANELS = {
    "STM": ("matrix(0.876501, 0, 0, -0.875976, 224.325125, 185.591082)", 22, [20, 15, 10, 5, 5]),
    "PC": ("matrix(0.869563, 0, 0, -0.868314, 224.325125, 299.235522)", 7, [6, 5, 4, 3, 2, 1]),
}


def palette(t):
    """Smooth colourbar model in 8-bit RGB (before quantisation)."""
    return 255 * np.stack([np.minimum(abs(2*t-.5), 1), np.sin(np.pi*t), np.cos(np.pi*t/2)], axis=-1)


def rgb(s):
    return np.rint(np.fromstring(s[4:-1].replace("%", ""), sep=",") * 2.55)


def basis(n):
    """Interpolate n+1 knots onto 10 subcell centres per interval."""
    x = (np.arange(n*10) + .5) / 10
    return np.maximum(1 - np.abs(x[:, None] - np.arange(n+1)), 0)


def recover(cells):
    by, bx = basis(5), basis(10)
    knots = np.linalg.pinv(by) @ cells @ np.linalg.pinv(bx).T
    return knots, float(np.max(np.abs(by @ knots @ bx.T - cells)))


def read_panel(page, task):
    transform, span, levels = PANELS[task]
    paths = [p for p in page.iter() if p.get("transform") == transform]
    gradients = [g for g in page.iter() if g.get("gradientTransform") == transform]
    if len(paths) < 5003 or len(gradients) != 11:
        raise ValueError("Expected arXiv v2 Fig. 5 vectors from pdftocairo")
    # Each of 10 x 5 blocks has 10 x 10 subcells. Confirm both knot axes using
    # the labelled decades and the linearly spaced vertical V ticks.
    xy = np.array([coords(p.get("d")) for p in paths[:5000]]).reshape(10, 5, 10, 10, 4, 2)
    x = np.r_[xy[:, 0, 0, 0, 0, 0], xy[-1, 0, 0, -1, 2, 0]]
    y = np.r_[xy[0, :, 0, 0, 0, 1], xy[0, -1, -1, 0, 2, 1]]
    decades = [coords(p.get("d"))[-1, 0] for p in paths[5000:5003]]
    np.testing.assert_allclose(np.polyval(np.polyfit(decades, [0, 1, 2], 1), x),
                               np.log10(TAUS), atol=.003)
    np.testing.assert_allclose(1 + 49*(y-y[0])/(y[-1]-y[0]), VIRTUAL_NODES, atol=.03)

    # The PDF approximates the colourbar with gradients. Check its stops, then
    # invert the smooth palette on the actual coloured cells.
    y0, y1 = float(gradients[0].get("y1")), float(gradients[-1].get("y2"))
    stops = []
    for g in gradients:
        a, b = float(g.get("y1")), float(g.get("y2"))
        for s in g:
            t = (a + (b-a)*float(s.get("offset")) - y0)/(y1-y0)
            stops.append(np.linalg.norm(palette(t) - rgb(s.get("stop-color"))))
    q = np.linspace(0, 1, 10001)
    dist, idx = cKDTree(palette(q)).query([rgb(p.get("stroke")) for p in paths[:5000]])
    if max(stops) > 12 or dist.max() > 1.1:
        raise ValueError("Unrecognised colourbar or heatmap")
    cells = (q[idx] * span).reshape(10, 5, 10, 10).transpose(1, 2, 0, 3).reshape(50, 100)
    knots, residual = recover(cells)

    # Black contours are separate vector objects, never used to fit the knots.
    fit = RegularGridInterpolator((x, y), knots.T)
    segments = paths[5000].get("d").split(" M ")
    errors = np.concatenate([fit(coords(s))-level for level, s in zip(levels, segments)])
    if max(residual, abs(errors).max()) > (.10 if task == "STM" else .04):
        raise ValueError(f"{task} reading exceeds allowance")
    return {"paper": knots.tolist(), "max_colourbar_rgb_distance": float(max(stops)),
            "max_cell_rgb_distance": float(dist.max()), "cell_max_abs_residual": residual,
            "contour_vertices": len(errors), "contour_max_abs_residual": float(abs(errors).max())}


def extract(pdf):
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "p8.svg"
        subprocess.run(["pdftocairo", "-f", "8", "-l", "8", "-svg", str(pdf), str(path)], check=True)
        page = ET.parse(path)
    right = reference(pdf, 1.)
    result = {"source": "arXiv:1602.08159v2 p.8, Fig. 5 middle, estimated from vector colours",
              "pdf_sha256": hashlib.sha256(pdf.read_bytes()).hexdigest(),
              "V": list(VIRTUAL_NODES), "tau": TAUS}
    for task in PANELS:
        panel = read_panel(page, task)
        panel["right_V10_J1"] = right[task][0].tolist()
        panel["middle_minus_right_V10_J1"] = (panel["paper"][3] - right[task][0]).tolist()
        result[task] = panel
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.write_text(json.dumps(extract(args.pdf), allow_nan=False, indent=2) + "\n")
