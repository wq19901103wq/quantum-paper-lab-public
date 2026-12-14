"""Extract plot coordinates from the pinned v1 PDFs, using Poppler 26.06.0."""
import csv
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET

import numpy as np
from PIL import Image


def paths(pdf, page, dest, raw=False):
    subprocess.run(['pdftocairo', '-svg', '-f', str(page), '-l', str(page), pdf, dest], check=True)
    points = {}
    for i, p in enumerate(ET.parse(dest).getroot().iter('{http://www.w3.org/2000/svg}path')):
        if 'stroke-width' not in p.attrib:
            continue
        numbers = lambda name: [float(t) for t in re.findall('-?[0-9.]+', p.get(name))]
        v = np.array(numbers('d')).reshape((-1, 2))
        if not raw:
            a, _, _, b, c, e = numbers('transform')
            v = v * [a, b] + [c, e]
        points[i] = v
    return points


def gate(g, save):
    for start, label in [(401, 'input'), (398, 'empty')]:
        v = np.vstack([g[j] for j in range(start, start+3)])
        x, y = v[v[:, 1].argmin()]
        save('2a', label, 'peak_time', (x-354.84)/.69)
        save('2a', label, 'amplitude', (314.16-y)/577.7)
    for t, (_, y) in zip([240, 180, 150, 120, 100], g[336]):
        save('2b', 'F', t, 1-(y-353.60)*.012/(418.23-353.60))
    for i in range(261, 266):
        y = g[i][:, 1]
        save('2c', 'Ps', i-259, (434.76-(y.max()+y.min())/2)*.14/(434.76-354.29))


# Axis origin and units measured from the tick centres. Fixed ROIs exclude
# captions, labels, tick marks and the opposite edge of the scatter.
def bitmap(pdf, folder, save):
    subprocess.run(['pdfimages', '-f', '3', '-l', '7', '-j', pdf, folder/'fig'], check=True)
    for k, (x0, sx, y0, sy) in enumerate([
        (163,181000,714,864.3), (163,286400,705,1269), (167,374000,708.5,1539),
        (147,14630,723,1521), (139.5,2383,812.5,940.5), (139.5,8340,1294.7,1646)
    ], 3):
        p = np.array(Image.open(folder/f'fig-{k-2:03d}.jpg').convert('RGB'))
        xs = [254,344,434,525,616,706,796] if k == 3 else list(range(213, 965, 99))
        if k in [6, 7]:
            xs.pop()
        for x in xs:
            a = p[:, x-7:x+8]
            dark = a.max(-1) < 120
            red = (a[:,:,0] > 175) & (a[:,:,1:].max(-1) < 90)
            for label, mask in [('pure',dark), ('hull',red)] if k == 3 else [('pure',dark)]:
                ys = np.where(mask.sum(axis=1) >= 6)[0]
                lo, hi = 72, 717
                if k == 3:
                    lo = 104 if x < 300 else 145
                    if x < 450:
                        hi = 400
                if k == 4 and 300 <= x <= 520 or k == 5 and x < 420:
                    hi = 550
                ys = ys[(ys >= lo) & (ys < hi)]
                bands = np.split(ys, np.where(np.diff(ys) > 3)[0]+1)
                s = max(bands, key=len)
                assert len(s) >= 3, (k,x,label)
                y = (s[0]+s[-1])/2
                save(k, label, (x-x0)/sx, (y0-y)/sy)


def vector(w, w9, w10, save):
    def sample(curve, label, figure, grid):
        v = curve[curve[:, 0].argsort()]
        for x in grid:
            if v[0,0] <= x <= v[-1,0]:
                j = np.searchsorted(v[:,0], x)
                if j and v[j,0]-v[j-1,0] < .05:
                    save(figure, label, x, np.interp(x, *v.T))

    cuts = ['separable', '1+3', '2+2']
    for n in range(10):
        for ci, cut in enumerate(cuts):
            start = 252+12*n+4*ci
            v = np.vstack([w[j] for j in range(start, start+4)])
            sample((v-[69.92,44.67])/[379.08,438.8], f'{(n+1)/50:.2f}/{cut}', 9, [.1,.2,.3,.4,.45])

    for k, src, base, spans in [
        (10,w9,192,[(217,241),(264,290),(241,264)]),
        (11,w9,322,[(347,377),(399,429),(377,399)]),
        (12,w10,201,[(226,255),(280,305),(255,280)])
    ]:
        x0,x1 = src[base][:,0]
        y0,y1 = src[base][0,1],src[base+13][0,1]
        for ci, (cut, (first,end)) in enumerate(zip(cuts,spans)):
            for kind, v in [('ideal',src[base+22+ci]),
                            ('device',np.vstack([src[j] for j in range(first,end)]))]:
                sample((v-[x0,y0])/[x1-x0,(y1-y0)/.75], kind+'/'+cut, k, np.arange(1,10)/10)


def main(gate_pdf, w_pdf):
    with TemporaryDirectory() as tmp, open('original.csv','w',newline='') as f:
        folder = Path(tmp)
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(['figure','series','x','paper'])
        def save(fig, label, x, y):
            writer.writerow([fig, label, x, round(y, 8)])
        gate(paths(gate_pdf, 3, folder/'gate.svg'), save)
        bitmap(w_pdf, folder, save)
        vector(*(paths(w_pdf, page, folder/f'w{page}.svg', page==7) for page in [7,9,10]), save)


if __name__ == '__main__':
    main(*sys.argv[1:])
