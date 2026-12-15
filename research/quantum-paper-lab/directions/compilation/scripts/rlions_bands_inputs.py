"""Extract plotted confidence envelopes from arXiv:2605.22463v1 with Poppler 26.06.0."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import xml.etree.ElementTree as ET

def extract(svg, page):
    colors, a, b = {
        10: ({17: 'x', 100: 'heuristic'}, .7, 1.),
        11: ({12: 'x', 100: 'q', 17: 'q3'}, 4., 10.),
        12: ({12: 'x', 100: 'linear'}, 3., 10.),
    }[page]
    ticks, curves = [], {}
    for el in ET.parse(svg).iter():
        d = el.get('d','').split('Z')[0].split()
        if el.get('stroke','').startswith('rgb(69.') and len(d)==6 and d[2]==d[5]:
            ticks.append(float(d[2]))
        if el.get('fill-opacity') == '0.2':
            kind = colors[int(float(el.get('fill').split('%')[0][4:]))]
            curves[kind] = list(zip(map(float, d[1::3]), map(float, d[2::3])))
    if set(colors.values()) != curves.keys() or len(ticks) != (8 if page==12 else 4):
        raise ValueError('Unexpected axes or color')
    result = {}
    for k, points in curves.items():
        x0, x1 = min(points)[0], max(points)[0]
        rows = [[] for _ in range(12)]
        for x, y in points:
            i = (x-x0)*11/(x1-x0)
            if abs(i-round(i)) > .001:
                raise ValueError('Unexpected x coordinate')
            rows[round(i)].append(round(a+(y-min(ticks))*(b-a)/(max(ticks)-min(ticks)), 8))
        for i, row in enumerate(rows):
            row.sort()
            if len(row)==1 and (page,k,i)==(12,'x',9):
                row.insert(0,None)
            if len(row)!=2:
                raise ValueError((k,i,row))
        result[k] = rows
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('pdf', type=Path)
    args=p.parse_args()
    if hashlib.sha256(args.pdf.read_bytes()).hexdigest() != 'fd6d8aa0a0396743b2abfd062d4c4fb64eb58d55e905eab03a95742afda00201':
        raise ValueError('Expected v1 PDF')
    data = {}
    with tempfile.TemporaryDirectory() as td:
        svg=Path(td)/'fig.svg'
        for page in (10,11,12):
            subprocess.run(['pdftocairo','-f',str(page),'-l',str(page),'-svg',args.pdf,svg],check=True)
            data[str(page-6)] = extract(svg, page)
    print(json.dumps(data, separators=(',',':')))

if __name__ == '__main__':
    main()
