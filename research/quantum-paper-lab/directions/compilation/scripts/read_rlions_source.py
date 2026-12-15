"""Read the three Matplotlib confidence polygons before conversion to SVG."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import tarfile
import zlib

# (PDF suffix, low/high labelled horizontal grid lines, number, path order)
FIGURES = {
    "4": ("main", .7, 1., 4, ("x", "heuristic")),
    "5": ("architectures", 4., 10., 4, ("x", "q", "q3")),
    "6": ("ablation_x", 3., 10., 8, ("x", "linear")),
}
ARCHIVE = "7c5ceb6de8e0c46eb9cd07000f9e25f50af278de844c9d405964de8e006c9379"


def extract(pdf, fig):
    _, low, high, count, methods = FIGURES[fig]
    streams = []
    for marker in re.finditer(rb"\nstream\r?\n", pdf):
        try:
            data = zlib.decompress(pdf[marker.end():])
        except zlib.error:
            continue
        if b"/A2 gs" in data:
            streams.append(data.decode("latin1"))
    content, = streams
    lines = re.findall(r"0\.6901960784 G /DeviceRGB cs\s+([\d.]+) ([\d.]+) m\s+([\d.]+) ([\d.]+) l", content)
    ticks = sorted(float(y) for x, y, u, v in lines if y == v and x != u)
    if len(ticks) != count:
        raise ValueError("grid changed")
    step = (ticks[-1] - ticks[0]) / (count - 1)
    if any(abs(t - ticks[0] - i * step) > .000002 for i, t in enumerate(ticks)):
        raise ValueError("irregular grid")
    bands = {}
    for method, part in zip(methods, content.split("/A2 gs")[1:], strict=True):
        vertices = re.findall(r"^([\d.]+) ([\d.]+) [ml]$", part.split("\nh\n")[0], re.M)
        if len(vertices) != 26 or vertices[0] != vertices[-1] or vertices[13] != vertices[14]:
            raise ValueError("polygon changed")
        pairs = list(zip(vertices[1:13], reversed(vertices[14:]), strict=True))
        x0, x1 = float(pairs[0][0][0]), float(pairs[-1][0][0])
        rows = []
        for i, ((x, y), (u, v)) in enumerate(pairs):
            if x != u or abs(float(x) - x0 - i * (x1-x0)/11) > .000002 or float(y) > float(v):
                raise ValueError("misaligned polygon")
            rows.append([round(low+(float(t)-ticks[0])*(high-low)/(ticks[-1]-ticks[0]), 9)
                         for t in (y, v)])
        bands[method] = rows
    return bands


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    if hashlib.sha256(args.source.read_bytes()).hexdigest() != ARCHIVE:
        raise ValueError("expected arXiv:2605.22463v1 source")
    with tarfile.open(args.source) as source:
        ref = {fig: extract(source.extractfile(
            f"figures/qv-full-comparison-{name}-rel-line.pdf").read(), fig)
               for fig, (name, *_) in FIGURES.items()}
    args.output.write_text(json.dumps(ref, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
