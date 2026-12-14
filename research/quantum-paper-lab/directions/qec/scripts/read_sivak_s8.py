"""Read S8a and S8b from the PNG in https://arxiv.org/src/2511.08493v4."""
import argparse
import csv
import hashlib
from pathlib import Path

import numpy as np
from PIL import Image

SHA = '10e7f9d811bd86ddd8ea474c7783ea70edaaf10dfcbc69a99b4de52b6f00327d'
COLORS = dict(fixed=(193,32,38), optimal=(222,161,94),
              stochastic=(241,109,145), mean=(106,77,149))


def trace(img, panel, name):
    # Pixel coordinates of ticks at epoch 0 and 1000, and at 1.5 and 1.9 million.
    x0 = 347.5 + 941*panel
    y0 = 400 if panel == 0 else 220  # omit legend
    left = int(np.ceil(x0))
    crop = img[y0:1070, left:left+726]
    match = np.all(crop == (*COLORS[name],255), axis=2)
    y = np.array([np.median(np.flatnonzero(col))+y0 if col.any() else np.nan
                  for col in match.T])
    x = (np.arange(len(y))+left-x0)*1000/726
    valid = np.isfinite(y)
    if valid.mean() < .8:
        raise ValueError(f'Insufficient coverage {panel} {name} {valid.mean()}')
    # Fill occlusions only along the same curve. Bin at epoch midpoints.
    events = 1.5 + (1044.5 - np.interp(np.arange(1000)+.5, x[valid], y[valid]))/1810
    bins = np.histogram(x[valid], bins=np.arange(0,1001,50))[0]
    return events.reshape(20,50).mean(1), bins


def entropy_trace(img, output, *, tail=False):
    # S8b. Skip the shared start of the three blue lines. Axis at x=3374.5..4100.5.
    x = np.arange(4028 if tail else 3393, 4101)
    epoch = (x-3374.5)*1000/726
    with output.open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(['er','start_epoch','end_exclusive','mean_entropy','columns'])
        for er,lo,hi in [(.1,220,380),(.01,380,600),(.001,600,1080)]:
            match = (img[lo:hi,x] == (13,130,168,255)).all(axis=2)
            ys = [lo + np.median(np.flatnonzero(col)) for col in match.T if col.any()]
            if len(ys) != len(x):
                raise ValueError('Incomplete S8b trace')
            for start in ([900] if tail else range(25,1000,25)):
                end = start + (100 if tail else 25)
                values = np.asarray(ys)[(epoch >= start) & (epoch < end)]
                w.writerow([er,start,end,round((553.5-values.mean())/(707/3),6),len(values)])


def extract(src, output):
    if hashlib.sha256(src.read_bytes()).hexdigest() != SHA:
        raise ValueError('Expected unmodified supp_figures/figS8.png from v4')
    img = np.asarray(Image.open(src))
    entropy_trace(img, output.with_name('s8b_entropy.csv'), tail=True)
    entropy_trace(img, output.with_name('s8b_trace.csv'))
    with output.open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(['er','policy','panel','start_epoch','end_exclusive','million','columns'])
        for i, er in enumerate([.1,.01,.001]):
            for name in COLORS:
                panel = 2 if name in ('fixed','optimal') else i
                events, bins = trace(img, panel, name)
                print(er, name, int(bins.sum()), min(bins), round(events.mean(),5))
                for j, n in enumerate(events):
                    w.writerow([er,name,panel+1,j*50,(j+1)*50,round(n,7),bins[j]])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    extract(args.source, args.output)
