"""Read the solid red yz curves from the 2005 Nature supplement with Poppler."""
import hashlib
from pathlib import Path
import re
import subprocess
import tempfile
import xml.etree.ElementTree as ET

PDF = (Path(__file__).resolve().parents[3] /
       "references/kimble/fulltext/ev7p1-k4c06/nature03804-s1.pdf")
SHA256 = "10c3d35eee45fb9ef037112da97ae66b5eb50cda0b9eb6a358a1c3dda1410d55"
# Tick origins and units in the paths' local coordinates, before SVG transforms:
# detuning 0, 1; log10(g²) 0, 1; transmission 0, 1.
AXES = {2: (668.631562, 262.2256, 3131.626909, 35.001, 2630.932551, 5302.13),
        3: (602.029641, 270.33236, 3137.637709, 58.8975, 2630.925125, 1279.9)}


def curves(pdf, page):
    import numpy as np
    if hashlib.sha256(pdf.read_bytes()).hexdigest() != SHA256:
        raise ValueError("Expected nature03804-s1.pdf from Caltech ev7p1-k4c06")
    x0, dx, yg, dg, yt, dt = AXES[page]
    log_g, transmission = [], []
    with tempfile.TemporaryDirectory() as folder:
        svg = Path(folder) / "figure.svg"
        subprocess.run(["pdftocairo", "-svg", "-f", str(page), "-l", str(page),
                        pdf, svg], check=True)
        for path in ET.parse(svg).iter("{http://www.w3.org/2000/svg}path"):
            if path.get("stroke") != "rgb(100%, 0%, 0%)":
                continue
            points = re.findall(r"[LM] ([\d.]+) ([\d.]+)", path.get("d", ""))
            if len(points) <= 2:  # legend
                continue
            for sx, sy in points:
                x, y = (float(sx)-x0)/dx, float(sy)
                if y > 3001:
                    log_g.append((x, (y-yg)/dg))
                else:
                    transmission.append((x, (y-yt)/dt))
    if (len(log_g), len(transmission)) != {2: (504, 291), 3: (101, 88)}[page]:
        raise ValueError("Unexpected path layout. Check the PDF and pdftocairo version.")
    for series in (log_g, transmission):
        xs, _ = np.transpose(series)
        if np.any(np.diff(xs) < 0) or not (-1.51 < xs[0] < -1.47 and 1.47 < xs[-1] < 1.51):
            raise ValueError("Check axis calibration")
    return log_g, transmission


def interpolate(series, x):
    import numpy as np
    log_g, transmission = series
    return dict(figure_g2=float(10**np.interp(x, *np.transpose(log_g))),
                figure_T=float(np.interp(x, *np.transpose(transmission))))
