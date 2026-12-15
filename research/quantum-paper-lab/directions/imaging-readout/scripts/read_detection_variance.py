"""Read the matching curves in Figs. 6–10 of arXiv:2409.16856v1, pages 6–7."""
import argparse
import csv
import hashlib
from pathlib import Path
import re
import subprocess
import tempfile
from xml.etree import ElementTree

PDF_SHA = '39abc67000f6d112c5fb316d865dbe782f2e89efc5de73102e20d7e23f3fbac9'
EXPOSURES = (5, 10, 15, 20, 25, 30, 35, 40, 50, 60, 70, 80)
BLUE, RED = 'rgb(0%, 0%, 100%)', 'rgb(100%, 0%, 0%)'
GREEN, BROWN = 'rgb(0%, 100%, 0%)', 'rgb(75%, 50%, 25%)'
# Figure, highest labelled ordinate and series identified by legend colour.
PANELS = {
    '175.554': (6, 1000, {BLUE: 'roi'}),
    '515.739': (7, 1000, {BROWN: 'wiener10'}),
    '232.11': (8, 800, {BLUE: 'rl2', RED: 'rl3', GREEN: 'rl4'}),
    '189.413': (9, 800, {BLUE: 'sr_phase', RED: 'sr_npr'}),
    '149.85': (10, 600, {RED: 'gn', GREEN: 'gn'}),
}


def curves(svg):
    axes = {}
    paths = list(ElementTree.parse(svg).iter('{http://www.w3.org/2000/svg}path'))
    for path in paths:
        key = path.get('transform', '').split(', ')[-1].rstrip(')')
        if key not in PANELS or path.get('fill') != 'none':
            continue
        fig, top, colors = PANELS[key]
        color = path.get('stroke')
        pairs = [(float(x), float(y)) for x, y in re.findall(
            r'[ML] ([-.0-9]+) ([-.0-9]+)', path.get('d'))]
        if color == 'rgb(50%, 50%, 50%)':
            # Ticks on both sides. Use the first side to set the origin and scale.
            ticks = pairs[:len(pairs)//2:2]
            if ticks[1][0] == ticks[0][0]:
                axes[key, 'y'] = ticks[0][1], (ticks[-1][1]-ticks[0][1])/top
            else:
                axes[key, 'x'] = ticks[0][0], (ticks[-1][0]-ticks[0][0])/250
            continue
        if color not in colors or len(pairs) != len(EXPOSURES):
            continue
        x0, dx = axes[key, 'x']
        y0, dy = axes[key, 'y']
        width = float(path.get('stroke-width'))
        if width != .3985 or dy <= 0:
            raise ValueError("unexpected axes or line width")
        kind = 'occupied' if path.get('stroke-dasharray') else 'empty'
        # Match the polyline to its independent circular/square point symbols.
        markers = [other for other in paths if other.get('stroke') == color
                   and other.get('transform') == path.get('transform')
                   and 'Z' in other.get('d') and ('C' in other.get('d')) == (kind == 'empty')]
        for ms, (x, y), marker in zip(EXPOSURES, pairs, markers, strict=True):
            coords = [float(t) for t in re.findall(r'[-.0-9]+', marker.get('d'))]
            for values, centre in ((coords[::2], x), (coords[1::2], y)):
                if abs((max(values)+min(values))/2-centre) > .005:
                    raise ValueError("polyline and marker disagree")
            if abs((x-x0)/dx - ms*2.881) > .08:
                raise ValueError((fig, ms, (x-x0)/dx))
            yield fig, colors[color], kind, ms, (y-y0)/dy, width/(2*dy)


def read(pdf, output):
    if hashlib.sha256(pdf.read_bytes()).hexdigest() != PDF_SHA:
        raise ValueError("expected arXiv:2409.16856v1")
    rows = []
    with tempfile.TemporaryDirectory() as folder:
        for page in ('6', '7'):
            svg = Path(folder)/f'page{page}.svg'
            subprocess.run(['pdftocairo', '-svg', '-f', page, '-l', page, pdf, svg], check=True)
            rows.extend(curves(svg))
    expected = {(fig, method, kind, ms) for fig, _, colors in PANELS.values()
                for method in colors.values() for kind in ('empty', 'occupied') for ms in EXPOSURES}
    if {r[:4] for r in rows} != expected or len(rows) != len(expected):
        raise ValueError("missing or duplicate variance points")
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open('w', newline='') as stream:
        w = csv.writer(stream, lineterminator='\n')
        w.writerow(('figure', 'method', 'kind', 'exposure_ms', 'paper', 'tolerance'))
        w.writerows(sorted(rows))


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('pdf', type=Path)
    ap.add_argument('output', type=Path)
    args = ap.parse_args()
    read(args.pdf, args.output)
