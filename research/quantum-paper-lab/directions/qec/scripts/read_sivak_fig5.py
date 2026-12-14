"""Extract the vector markers, not simplified polyline paths, in arXiv:2511.08493v4."""
import argparse
import csv
from hashlib import sha256
from math import dist, exp, log
from pathlib import Path

FIGURE = '7fd707bbf9d7b76682ebf92591a6adc370d82d7706e735dc6b3c357f4fbcbb0b'
B = [842, 894, 945, 997, 1049, 1101, 1153, 1205]
C = {1: list(range(12, 160, 21)), 10: [160, 211, 262, 313, 344, 376, 407, 458],
     30: [459, 509, 558, 606, 653, 700, 746, 794]}


def center(obj):
    r = obj['rect']
    return (r.x0 + r.x1)/2, (r.y0 + r.y1)/2


def ler(y):
    # 10^-2 and 10^-7 ticks
    return 10**(-2 + 5*(175.7916-y)/(259.8899-175.7916))


def panel_b(objects):
    # The d=15 path retains all nodes in epoch order. Map their colours onto
    # the shuffled markers at every distance. Other paths can skip nodes.
    line = objects[837]['items']
    palette = {}
    last = objects[B[-2]:B[-1]-1]
    for i, node in enumerate([line[0][1]] + [s[-1] for s in line]):
        nearest = min(last, key=lambda o: dist(center(o), node))
        if dist(center(nearest), node) > .002:
            raise ValueError('Path and markers disagree')
        palette[nearest['fill']] = i * 10
    if len(palette) != 51:
        raise ValueError('Ambiguous time scale')
    for d, start, stop in zip(range(3, 16, 2), B, B[1:]):
        floor = ler(objects[stop-1]['rect'].y0)
        for k in sorted(range(start, stop-1), key=lambda k: palette[objects[k]['fill']]):
            x, y = center(objects[k])
            physical = .001 * exp((x-74.2192)*log(3)/(118.9466-74.2192))
            yield d, palette[objects[k]['fill']], physical, ler(y), floor, k


def panel_c(objects):
    # Each beam ends with a straight red segment. Colours label distance.
    sx, sy = 29.4792, 20.5065
    for p, bounds in C.items():
        r = objects[bounds[-1]]['rect']
        slope = (r.height/sy)/(r.width/sx)
        for d, start, stop in zip(range(3, 16, 2), bounds, bounds[1:]):
            for k in range(start, stop):
                if objects[k]['fill'] != objects[12+(d-3)//2*21]['fill']:
                    raise ValueError(f'Unexpected colour at object {k}')
                x, y = center(objects[k])
                visible = 161.7919 <= x <= 239.9119 and 163.7033 <= y <= 263.4953
                yield p, d, k-start, (x-166.2138)/sx, (255.2533-y)/sy, int(visible), slope, k


def extract(pdf, out):
    import pymupdf
    if sha256(pdf.read_bytes()).hexdigest() != FIGURE:
        raise ValueError('Expected figures/fig5.pdf in the arXiv v4 source')
    with pymupdf.open(pdf) as doc:
        objects = doc[0].get_drawings()
    if len(objects) != 1412:
        raise ValueError('Unexpected PDF object order. Use PyMuPDF 1.28.2')
    out.mkdir(parents=True, exist_ok=True)
    for name, fields, rows in [
        ('fig5b', 'd,epoch,physical,ler,floor,object', panel_b(objects)),
        ('fig5c', 'P,d,index,x,y,visible,red_slope,object', panel_c(objects)),
    ]:
        with (out/(name+'.csv')).open('w', newline='') as stream:
            writer = csv.writer(stream, lineterminator='\n')
            writer.writerow(fields.split(','))
            writer.writerows(rows)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pdf', type=Path)
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    extract(args.pdf, args.out)
