"""Read only the cyan circles and magenta triangles in Zen et al. Fig. 21."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image

CALIBRATION = Path(__file__).resolve().parents[1] / "references/zen-fig21-steane.json"


def center(image, x, x0, acceptance, circle):
    """Match a marker on its visible area only. Pixel indices denote centers."""
    left = round(x) - 10
    roi = image[16:569, left : left + 21].astype(int)
    y, u = np.indices(roi.shape[:2])
    u, y = u + left, y + 16
    p = 10 ** (-3 + (u - x0) / 270.5)
    if acceptance:
        fit = 547.5 - 510 * np.exp(-(3.42 if circle else 8.22) * p)
    else:
        fit = 149.5 - 78.75 * (np.log10((3.97 if circle else 2.98) * p**2) + 1)
    color = (0, 191, 191) if circle else (191, 0, 191)
    ink = (np.abs(roi - color).max(axis=2) <= 24) & (np.abs(y - fit) > 3)
    blank = roi.min(axis=2) >= 249
    if ink.sum() < 12:
        return None, int(ink.sum())
    # A second same-color feature outside this strip is not a marker.
    mid = np.median(y[ink])
    window = np.abs(y - mid) <= 18
    dy = (
        y[window][None, :] - np.arange(round(mid) - 9, round(mid) + 9.25, 0.25)[:, None]
    )
    dx = np.abs(u[window] - x)
    if circle:
        shape = dx**2 + dy**2 <= 7.35**2
    else:
        shape = (dy >= -6.5) & (dy + 1.85 * dx <= 7.5)
    visible = np.sum(shape & ink[window], axis=1)
    merit = visible - np.sum(shape & blank[window], axis=1)
    best = np.flatnonzero(merit == merit.max())
    k = best[len(best) // 2]
    count = int(visible[k])
    return (round(mid) - 9 + k * 0.25 if count >= 12 else None), count


def read(paths):
    out = {}
    panels = json.loads(CALIBRATION.read_text())["panels"]
    for label, path in zip(("21a", "21b"), paths, strict=True):
        panel = panels[label]
        if hashlib.sha256(path.read_bytes()).hexdigest() != panel["image_sha256"]:
            raise ValueError(
                "Use pdfimages -png on the source figure, images 000 and 001"
            )
        x0 = panel["x_ticks_px_log10"][0][0]
        image = np.asarray(Image.open(path).convert("RGB"))
        out[label] = {}
        for layout in ("all", "grid"):
            pts = [
                center(
                    image,
                    x0 + 270.5 * i * 2.5 / 19,
                    x0,
                    label == "21a",
                    layout == "all",
                )
                for i in range(20)
            ]
            out[label][layout] = dict(y=[p[0] for p in pts], pixels=[p[1] for p in pts])
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("images", type=Path, nargs=2)
    print(json.dumps(read(parser.parse_args().images), indent=2))
