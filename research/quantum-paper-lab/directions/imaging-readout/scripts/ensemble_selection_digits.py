"""Measure Anteneh v4 Figs. 3a, 6–7, 9–10 directly in original raster coordinates."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import matplotlib
import numpy as np
from PIL import Image
from scipy.signal import fftconvolve
from scipy.spatial import ConvexHull


def figure(pdf, page, size):
    with TemporaryDirectory() as directory:
        subprocess.run(["pdfimages", "-f", str(page), "-l", str(page), "-png", str(pdf),
                        directory+"/panel"], check=True)
        images = [im for p in Path(directory).glob("*.png")
                  if (im := Image.open(p)).mode == "RGB" and im.size == size]
        im, = images
        return np.asarray(im)


def rings(im):
    # Match annuli. A line through a circle shouldn't move the center.
    mask = np.ptp(im, axis=2) > 40
    r = np.hypot(*np.mgrid[-15:16, -15:16])
    template = (r >= 10.5) & (r <= 14.5)
    score = fftconvolve(mask.astype(float), template.astype(float), mode="same")
    # Only the first five ticks are printed.
    xscale = np.polyfit(np.arange(5)*.5, [421,745,1068,1392,1715], 1)
    points = []
    for x in np.polyval(xscale, np.linspace(0, 2.1, 40)).round().astype(int):
        region = score[60:1160, x-2:x+3]
        y, j = np.unravel_index(region.argmax(), region.shape)
        points.append([int(x-2+j), int(y+60), int(round(region.max()))])
    return dict(tick_y=[109,260,412,563,714,865,1017], rings=points, template=int(template.sum()))


def dots(im, panel):
    left = 315+2109*panel
    crop = im[60:1198, left:left+1719]
    # Exact RGB can include accidental matches in blended edges. The hull preserves the
    # maximum distance to any proposed center, even on partially hidden disks.
    y, x = np.where(np.ptp(crop, axis=2) > 0)
    rgb = crop[y, x]
    colors = matplotlib.colormaps['BuPu_r'](np.linspace(0, 1, 39))[:, :3]
    def boundary(coords):
        if len(coords) > 2 and np.linalg.matrix_rank(coords-coords[0]) == 2:
            coords = coords[ConvexHull(coords).vertices]
        return coords.tolist()

    result = []
    for c in np.rint(colors*255).astype(int):
        hit = np.all(rgb == c, axis=1)
        coords = np.column_stack([x[hit]+left, y[hit]+60])
        # Secondary diagnostic only. Isolated pixels can occur on blended edges.
        locations = set(map(tuple, coords))
        neighbors = [(i,j) for i,j in locations if any((i+a,j+b) in locations
                     for a in (-1,0,1) for b in (-1,0,1) if a or b)]
        result.append(dict(rgb=c.tolist(), pixels=len(coords), hull=boundary(coords),
                           adjacent=boundary(np.array(sorted(neighbors)))))
    if panel:
        return dict(tick_x=[2478,2713,2949,3184,3420,3655,3890,4126],
                    tick_y=[126,261,395,530,665,800,934,1069,1204], dots=result)
    return dict(tick_x=[369,604,840,1075,1310,1546,1781,2017],
                tick_y=[91,266,440,615,790,964,1139], dots=result)


def additional(pdf, old):
    from ensemble_rabi_compare import read_markers, COLORS

    def rasters(path):
        with TemporaryDirectory() as directory:
            subprocess.run(["pdfimages", "-png", str(path), directory+"/image"], check=True)
            result = {}
            for f in sorted(Path(directory).glob("image*.png")):
                with Image.open(f) as img:
                    if img.mode == "RGB":
                        result[int(f.stem.split("-")[1])] = sha256(img.tobytes()).hexdigest()
            return result

    if sha256(old.read_bytes()).hexdigest() != "e035b51416c972de1639f9415d278d26049ff8e142992592e2bce79377881fca":
        raise ValueError("expected arXiv:2509.10756v3 PDF")
    hashes = dict(v3=rasters(old), v4=rasters(pdf))
    panels = [
        (4, 371, [195,686,1178], [.3,.2,.1]),
        (14, 347, [149,421,694,967], [.10,.08,.06,.04]),
        (16, 389, [126,267,407,548,688,829,969,1110], np.arange(7,-1,-1)*.005),
        (18, 347, [190,455,720,985], [.10,.08,.06,.04]),
        (20, 380, [200,435,670,906], [.05,.045,.04,.035]),
        (22, 389, [86,322,558,795,1031], [.005,.004,.003,.002,.001]),
        (24, 380, [182,381,579,777,976], [.055,.05,.045,.04,.035])]
    ticks = {371:[371,706,1041,1376,1711], 347:[347,669,992,1314,1636],
             389:[389,711,1034,1356,1678], 380:[380,702,1024,1346,1668]}
    results = {}
    with TemporaryDirectory() as directory:
        subprocess.run(["pdfimages", "-png", str(pdf), directory+"/image"], check=True)
        for n, x0, tick_y, values in panels:
            rgb = np.array(Image.open(Path(directory)/f"image-{n:03}.png"))
            assert sha256(rgb.tobytes()).hexdigest() == hashes["v4"][n]
            colors = list(COLORS.values())
            if n == 4:
                colors = colors[:3]
                rgb[75:590, 740:] = 255  # legend, outside the curves at these x values
            scale = float(abs(np.polyfit(tick_y, values, 1)[0]))
            curves = []
            for color in colors:
                data, score = read_markers(rgb, color, np.linspace(0, 2.1, 40), ticks[x0],
                                           tick_y, values, np.arange(76,1174) if n == 4 else
                                           np.arange(45,1125), square=n == 4)
                curves.append(dict(data=[v if np.isfinite(v) else None for v in data],
                                   coverage=score))
            results[n] = dict(per_pixel=scale, curves=curves)
    return dict(rgb_sha256=hashes, panels=results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("old", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    digest = sha256(args.pdf.read_bytes()).hexdigest()
    if digest != "86c1d279539438b4e695adc8121451f7303422c749801bc47d0e60b0a670cc97":
        raise ValueError("expected arXiv:2509.10756v4 PDF")
    fig9 = rings(figure(args.pdf, 8, (1920, 1440)))
    fig10 = figure(args.pdf, 9, (4654, 1426))
    readings = dict(pdf_sha256=digest, fig9=fig9, fidelity=dots(fig10, 0), calibration=dots(fig10, 1))
    readings.update(additional(args.pdf, args.old))
    args.output.write_text(json.dumps(readings)+"\n")
    print(fig9)
    for panel in ("fidelity", "calibration"):
        print(panel, [p["pixels"] for p in readings[panel]["dots"]])
