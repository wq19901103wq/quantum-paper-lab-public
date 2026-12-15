"""Compare X-state markers on journal supplement p.4 to both archived X batches."""
import argparse
import csv
import hashlib
from pathlib import Path
import subprocess
import tempfile

from colmenarez_compare import COLORS, PANELS, axes, color, locate, numbers, paths
from colmenarez_plus import ROOT, keyof

SHA = "0889b370af12157e7325c7b0001c45f6aaecc1b218e53fa96b0faa2cb580c6a2"


def centers(svg):
    items = paths(svg)
    scales = axes(items, False)
    transforms = {tuple(numbers(i["transform"])) for i in items
                  if color(i.get("stroke", "")) == "b0b0b0"}
    (sx, b, c, sy, dx, dy), = transforms
    if b or c:
        raise ValueError("Unexpected grid transform")
    result = {}
    for item in items:
        d = COLORS.get(color(item.get("fill", "")))
        if not d:
            continue
        coords = numbers(item["d"])
        circle = " C " in item["d"]
        if circle:
            x, y = numbers(item["transform"])[-2:]
        elif len(coords) == 8:
            x, y = (max(coords[::2])+min(coords[::2]))/2, coords[1]
        else:
            raise ValueError("Unknown S4 marker")
        panel, j, yf = locate(scales, (x-dx)/sx)
        layout, method = PANELS[panel]
        key = (panel, layout, method if circle else "ME", d, j)
        if key in result:
            raise ValueError(key)
        result[key] = float(10 ** yf((y-dy)/sy))
    return result


def compare(values):
    with (ROOT/"results/colmenarez-basis-20261215/comparison.csv").open(newline="") as f:
        data = {keyof(r): r for r in csv.DictReader(f) if r["x_figure"]}
    if len(values) != 487 or {k[1:] for k in values} != data.keys() or len(data) != 362:
        raise ValueError("Missing X markers")
    rows = []
    for (panel, *key), journal in sorted(values.items()):
        row = data[tuple(key)]
        fig, rate, limit = (float(row[k]) for k in ("x_figure", "x_pL", "x_limit"))
        rows.append(dict(panel=panel, **dict(zip(("layout","scheme","d","index"), key)),
                         preprint=fig, journal=journal, relative_change=journal/fig-1,
                         x_combined=rate, x_delta=rate-journal, original_limit=limit,
                         outside=int(abs(rate-journal)>limit), previous=int(row["x_outside"])))
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if hashlib.sha256(args.pdf.read_bytes()).hexdigest() != SHA:
        parser.error("Expected original MOESM1 supplement")
    with tempfile.TemporaryDirectory() as tmp:
        svg = Path(tmp)/"s4.svg"
        subprocess.run(["pdftocairo", "-svg", "-f", "4", "-l", "4", args.pdf, svg], check=True)
        rows = compare(centers(svg))
    args.output.parent.mkdir(exist_ok=True, parents=True)
    with args.output.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
