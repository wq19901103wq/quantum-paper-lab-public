"""Recover Fig. 6 means and upper half-bars in the v2 PDF (Poppler 26.06.0)."""
import argparse
import csv
import hashlib
from pathlib import Path
import re
import subprocess
import tempfile
import xml.etree.ElementTree as ET

DIGEST = '55965c4e2fcfaad29aa2183e31e0e9f0c975105be699d4c39b00c30ac9e40671'
NODES = (1, 2, 5, 10, 25, 50)
# Native coordinates before the panel transforms. PC zero is above the frame.
AXES = {
    'STM': ((23.10175, 39.149179, 60.401704, 76.497687, 97.750212, 113.797641),
            14.002206, (117.600748 - 14.002206) / 35),
    'PC': ((27.30073, 42.650026, 62.899475, 78.20035, 98.4498, 113.799095),
           14.252227, (117.601551 - 14.252227) / 4),
}
CLIPPED = {('PC', 2, 5), ('PC', 2, 10), ('PC', 2, 50), ('PC', 64, 1)}


def read(svg):
    rows = {}
    for path in ET.parse(svg).iter('{http://www.w3.org/2000/svg}path'):
        if path.get('stroke') in (None, 'rgb(0%, 0%, 0%)'):
            continue
        lines = [[tuple(map(float, pair)) for pair in re.findall(r'([\d.]+) ([\d.]+)', part)]
                 for part in path.get('d').split('M')[1:]]
        # Off-frame legend samples have y=114.1,107.1,...,72.1 for tau=1,...,64.
        exponent = round((114.1 - lines[0][0][1]) / 7)
        assert 0 <= exponent <= 6 and abs(lines[0][0][1] + 7 * exponent - 114.1) < .01
        task = 'PC' if '185.987267' in path.get('transform') else 'STM'
        ticks, origin, scale = AXES[task]
        means = []
        upper = {}
        for line in lines[3:]:
            if len(line) > 2:
                # Gnuplot sometimes draws a horizontal return to x_min after V=50.
                if line[-1][0] < line[-2][0]:
                    line = line[:-1]
                means.extend(line)
            elif line[0][0] == line[1][0]:
                upper[line[0][0]] = max(y for x, y in line)
        for v, x in zip(NODES, ticks):
            key = (task, 2 ** exponent, v)
            assert key not in rows
            if key in CLIPPED:
                assert x not in upper
                rows[key] = ('', '')
                continue
            # The stroke at tau=8 is horizontal over the V=10 tick.
            if key == ('PC', 8, 10):
                assert means[2][0] < x < means[3][0] and means[2][1] == means[3][1]
                y = means[2][1]
            else:
                y = dict(means)[x]
            assert upper[x] > y
            rows[key] = ((y-origin)/scale, (upper[x]-y)/scale)
    assert len(rows) == 84
    return rows


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pdf', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    if hashlib.sha256(args.pdf.read_bytes()).hexdigest() != DIGEST:
        raise ValueError('Expected arXiv 1602.08159v2')
    with tempfile.TemporaryDirectory() as tmp:
        file = Path(tmp) / 'fig6.svg'
        subprocess.run(['pdftocairo', '-svg', '-f', '9', '-l', '9', args.pdf, file], check=True)
        data = read(file)
    with args.output.open('w', newline='', encoding='utf-8') as dest:
        writer = csv.writer(dest, lineterminator='\n')
        writer.writerow(['task', 'tau', 'v', 'paper', 'paper_sd'])
        for key, values in sorted(data.items()):
            writer.writerow((*key, *values))
