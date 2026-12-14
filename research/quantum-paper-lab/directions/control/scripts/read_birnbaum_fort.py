"""Extract the dashed zz curves from Supplement Fig. 2, keeping the seam."""
import argparse
import csv
import hashlib
from pathlib import Path
import re
import subprocess
import tempfile
import xml.etree.ElementTree as ET

from read_birnbaum_figures import AXES, SHA256


def read(svg):
    x0, dx, yg, dg, yt, dt = AXES[3]
    groups = {'log_g': [], 'T': []}
    for path in ET.parse(svg).iter('{http://www.w3.org/2000/svg}path'):
        if path.get('stroke') != 'rgb(0%, 0%, 0%)' or path.get('stroke-width') != '4.17899':
            continue
        points = re.findall(r'[LM] ([\d.]+) ([\d.]+)', path.get('d', ''))
        if len(points) <= 9:
            continue
        for sx, sy in points:
            x, y = (float(sx)-x0)/dx, float(sy)
            if y > 3001:
                groups['log_g'].append((x, (y-yg)/dg))
            else:
                groups['T'].append((x, (y-yt)/dt))
    for name, (count, distinct) in {'log_g': (121, 120), 'T': (166, 166)}.items():
        line = groups[name]
        if len(line) != count or len(set(line)) != distinct or line != sorted(line):
            raise ValueError('Unexpected path layout in Fig. 2')
    return groups


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pdf', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    if hashlib.sha256(args.pdf.read_bytes()).hexdigest() != SHA256:
        raise ValueError('Expected nature03804-s1.pdf')
    with tempfile.TemporaryDirectory() as tmp:
        file = Path(tmp) / 'fig2.svg'
        subprocess.run(['pdftocairo', '-svg', '-f', '3', '-l', '3', args.pdf, file], check=True)
        data = read(file)
    with args.output.open('w', newline='', encoding='utf-8') as dest:
        writer = csv.writer(dest, lineterminator='\n')
        writer.writerow(['task', 'x', 'paper'])
        for task, points in data.items():
            writer.writerows((task, x, y) for x, y in points)
