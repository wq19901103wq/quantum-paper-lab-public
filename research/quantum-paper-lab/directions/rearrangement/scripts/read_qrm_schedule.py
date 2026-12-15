"""Cross-check 320 disk centres from the Fig. 4 crop documented in the report."""
from pathlib import Path
import sys
from qrm_schedule import RAW, INITIAL

ORIGINS = {'Split': ((382,523),(74,224)), 'Flip': ((757,902),(74,227)),
           'Move1': ((1149,1294),(73,226)), 'Move2': ((1517,1664),(73,226))}


def read(crop):
    head, shape, scale, pixels = crop.read_bytes().split(b'\n', 3)
    if (head, shape, scale, len(pixels)) != (b'P5', b'1785 338', b'255', 1785*338):
        raise ValueError('Expected pdftoppm PGM crop')
    means = []

    def disk(x,y):
        u,v = round(x),round(y)
        m = sum(pixels[(v+i)*1785+u+j] for i in (-1,0,1) for j in (-1,0,1))/9
        if 64 < m < 192:
            raise ValueError(('ambiguous disk',u,v,m))
        means.append(m)
        return '1' if m<128 else '0'

    def panel(x,y,n=4,dx=22.1,dy=22.1):
        return '/'.join(''.join(disk(x+dx*j,y+dy*i) for j in range(n)) for i in range(n))

    panels = {'Initial':panel(81,95,8,18.8,19.8)}
    for key,(xs,ys) in ORIGINS.items():
        panels[key] = ' '.join(panel(x,y) for y in ys for x in xs)
    if panels != {'Initial':INITIAL, **RAW}:
        raise ValueError(panels)
    return {k:v.count('1') for k,v in panels.items()},len(means)


if __name__=='__main__':
    print(read(Path(sys.argv[1])))
