"""Read the filled solid 3/4/5 pulse contours on p.14, Fig. 16 (bottom)."""
import argparse
import csv
import hashlib
from pathlib import Path
import subprocess
import tempfile
from xml.etree import ElementTree

from robust_response_reference import PDF_SHA256, TRACES, ordinate

# Lower-panel ticks in PDF points. Y increases downwards in the SVG.
X0, TEN_MHZ = 151.552, 26.5325
ONE, P95 = 144.859, 201.692
TOP, BOTTOM = 142.586, 203.966


def outline(d):
    """Split a closed contour at path vertices and orient each piece left to right."""
    words = iter(d.split())
    if next(words) != "M":
        raise ValueError("expected a move")
    start = prev = float(next(words)), float(next(words))
    for op in words:
        if op not in ("C", "L"):
            raise ValueError(f"unexpected path command {op}")
        pts = [prev] + [(float(next(words)), float(next(words)))
                        for _ in range(3 if op == "C" else 1)]
        prev = pts[-1]
        if pts[0][0] > pts[-1][0]:
            pts.reverse()
        yield pts
    if start != prev:
        raise ValueError("open contour")


def split(pts):
    """Subdivide cubic segments whose x control polygon changes direction."""
    if all(p[0] <= q[0] for p, q in zip(pts, pts[1:])):
        yield pts
        return
    rows = [pts]
    while len(rows[-1]) > 1:
        row = rows[-1]
        rows.append([((p[0]+q[0])/2, (p[1]+q[1])/2) for p, q in zip(row, row[1:])])
    for part in ([r[0] for r in rows], [r[-1] for r in reversed(rows)]):
        if part[0][0] > part[-1][0]:
            part.reverse()
        if max(x for x, _ in part) - min(x for x, _ in part) > 1e-10:
            yield from split(part)


def interval(parts, mhz):
    x = X0 + TEN_MHZ * mhz / 10
    cuts = set()  # The PDF sometimes retraces exactly the same horizontal boundary.
    for p in parts:
        # Half-open to count shared vertices once, excluding tangencies.
        if p[0][0] <= x < p[-1][0]:
            cuts.add(ordinate(p, x))
    if len(cuts) != 2 or min(cuts) <= TOP or max(cuts) >= BOTTOM:
        return "", ""
    return tuple(1 - .05 * (y - ONE) / (P95 - ONE) for y in sorted(cuts, reverse=True))


def extract(svg):
    paths = {"3": [], "4": [], "5": []}
    for node in ElementTree.parse(svg).iter("{http://www.w3.org/2000/svg}path"):
        a = node.attrib
        color = a.get("fill")
        if color not in TRACES or "transform" in a or a["d"].count("M") != 1:
            continue  # The dashed DRAG trace is a compound path.
        scheme = TRACES[color][0]
        if scheme not in paths:
            continue
        words = a["d"].split()
        if not (90 < float(words[1]) < 285 and abs(float(words[2]) - BOTTOM) < .1):
            continue
        paths[scheme].append(a["d"])
    if [len(v) for v in paths.values()] != [1, 3, 2]:
        raise ValueError("unexpected lower-panel contours, check Poppler and PDF")
    for scheme, traces in paths.items():
        parts = [s for trace in traces for p in outline(trace) for s in split(p)]
        for mhz in range(-22, 50):
            yield (scheme, mhz, *interval(parts, mhz))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if hashlib.sha256(args.pdf.read_bytes()).hexdigest() != PDF_SHA256:
        raise ValueError("expected the published PDF")
    with tempfile.TemporaryDirectory() as tmp:
        svg = Path(tmp) / "page.svg"
        subprocess.run(["pdftocairo", "-f", "14", "-l", "14", "-svg", args.pdf, svg], check=True)
        rows = list(extract(svg))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["scheme", "MHz", "low", "high"])
        w.writerows(rows)


if __name__ == "__main__":
    main()
