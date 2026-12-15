"""Read Li et al. Optics Express 33 p.50040, Fig.5 paths (pdftocairo 26.06.0)."""
import argparse
import csv
from collections import defaultdict
import math
from pathlib import Path
import re
from xml.etree import ElementTree

# Coordinates in PDF points read from the long ticks on page 7.
AXES = {'a': (155.619104, 280.743419, 604.415343, 472.793548, 60),
        'b': (349.107952, 474.231485, 604.415343, 450.845659, 600)}
COLORS = {'rgb(100%, 0%, 0%)': 'paper-square', 'rgb(0%, 0%, 0%)': 'paper-rect'}


def read(svg):
    marks = {}
    bars = defaultdict(list)
    for path in ElementTree.parse(svg).iter():
        if not path.tag.endswith('}path'):
            continue
        fill = path.get('fill')
        if fill in COLORS:
            vals = [float(v) for v in re.findall(r'-?[0-9.]+',path.get('d'))]
            xs, ys = vals[::2], vals[1::2]
            x, y = (min(xs)+max(xs))/2, (min(ys)+max(ys))/2
            width, height = max(xs)-min(xs), max(ys)-min(ys)
            data = COLORS[fill]
            # The first black bar on the left is two filled rectangles.
            if data == 'paper-rect' and abs(x-168.13)<.05 and 1.16<width<1.20 and 4<height<4.4:
                bars['a',data,10].append(min(ys) if y<576 else max(ys))
                continue
            if not (3.5 < width < 4.1 and 3.5 < height < 4.1):
                continue
            if len(vals) != (26 if data=='paper-square' else 10):
                continue
            if x<160 or y>600 or (x>300 and x<361):
                continue  # origin symbols and right-hand legend
            marker = True
        elif path.get('stroke-width') == '14.571':
            data = COLORS[path.get('stroke')]
            _, _, _, _, x, y = map(float,path.get('transform')[7:-1].split(','))
            marker = False
        else:
            continue
        panel = 'a' if x<300 else 'b'
        left,right,base,top,maximum = AXES[panel]
        n = (x-left)*1000/(right-left)
        size = round(math.sqrt(n))
        if abs(size*size-n)>1:
            raise ValueError((panel,data,x,y,n))
        key = (panel,data,size)
        if marker:
            if key in marks:
                raise ValueError('duplicate marker')
            marks[key] = x,y,n
        else:
            bars[key].append(y)
    if len(marks)!=40 or marks.keys()!=bars.keys():
        raise ValueError((len(marks),marks.keys()^bars.keys()))
    for (panel,data,size),(x,y,n) in sorted(marks.items()):
        _,_,base,top,maximum = AXES[panel]
        factor = maximum/(base-top)
        lo,hi = sorted(bars[panel,data,size])
        offset = y-(hi+lo)/2
        if abs(offset)>.1:
            raise ValueError(('bar midpoint',panel,data,size,y,lo,hi))
        yield dict(panel=panel,dataset=data,L=size,N_read=n,x_pt=x,y_pt=y,bar_top=lo,
                   bar_bottom=hi,midpoint_delta_pt=offset,paper=(base-y)*factor,
                   paper_sd=(hi-lo)*factor/2,read_margin=.1*factor)


if __name__=='__main__':
    p = argparse.ArgumentParser()
    p.add_argument('svg', type=Path)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    rows = list(read(args.svg))
    with args.output.open('w', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
