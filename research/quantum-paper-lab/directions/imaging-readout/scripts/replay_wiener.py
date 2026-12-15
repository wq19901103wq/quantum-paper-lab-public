"""Paired comparison across the six fixed Wiener balances in Table I."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import json
import math
from pathlib import Path

import numpy as np
from author_detection import positions
from detection_replay import stats, BASE, HERE, EXPOSURES_MS, write

BALANCES = (3, 5, 10, 15, 35, 60)


def one(args):
    from skimage.restoration import wiener
    cache, ms = args
    with np.load(BASE/'detection-threshold-20261215/frames.npz') as data:
        psf = data['psf81']
    ys, xs = (a.astype(int) for a in positions())
    y = np.empty((120,1600),bool)
    scores = np.empty((6,120,1600))
    for fi in range(120):
        with np.load(cache/f'{ms}-{fi}.npz') as frame:
            image = frame['image']
            y[fi] = frame['labels']
            for i,balance in enumerate(BALANCES):
                scores[i,fi] = wiener(image, psf, balance=balance, clip=False)[ys,xs]
            np.testing.assert_allclose(scores[[0,4],fi], frame['scores'][[2,3]], atol=1e-9,rtol=0)
    result = []
    for b,s in zip(BALANCES,scores,strict=True):
        record = dict(ms=ms,balance=b,**stats(s,y))
        threshold = record['empirical']['threshold']
        wrong = (s[20:]>threshold) != y[20:]
        record['frame_errors'] = wrong.sum(axis=1).tolist()
        result.append(record)
    return result


def paired(rows):
    errors = {(r['balance'],r['ms']):np.asarray(r['frame_errors']) for r in rows}
    delta, var = 0, 0.
    for ms in EXPOSURES_MS:
        diff = errors[15,ms] - errors[10,ms]
        if diff.shape != (100,):
            raise ValueError('expected paired counts for 100 test images')
        delta += int(diff.sum())
        var += len(diff)*diff.var(ddof=1)
    se = math.sqrt(var)
    return dict(errors_15_minus_10=delta,conditional_se=se,
                descriptive_normal_interval=[delta-1.96*se,delta+1.96*se])


def compare(rows):
    pairs = {(r['balance'],r['ms']) for r in rows}
    if len(rows)!=72 or pairs!={(b,ms) for b in BALANCES for ms in EXPOSURES_MS}:
        raise ValueError('expected all six settings and twelve exposures')
    result = {}
    for rule in ('empirical','gaussian'):
        errors = []
        for b in BALANCES:
            group = [r for r in rows if r['balance']==b]
            empty = sum(r['empty_sites'] for r in group)
            occupied = sum(r['occupied_sites'] for r in group)
            fp = sum(r[rule]['fp'] for r in group)
            fn = sum(r[rule]['fn'] for r in group)
            errors.append(dict(balance=b,fp=fp,fn=fn,empty=empty,occupied=occupied,
                               errors=fp+fn,rate=(fp+fn)/(empty+occupied),
                               balanced=(fp/empty+fn/occupied)/2))
        result[rule] = dict(values=errors)
        for key in ('errors','balanced'):
            minimum = min(r[key] for r in errors)
            result[rule][key+'_minimizers'] = [r['balance'] for r in errors if r[key]==minimum]
    result['paired_empirical'] = paired(rows)
    return result


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--cache',type=Path)
    p.add_argument('--workers',type=int,default=1)
    p.add_argument('--output',type=Path,required=True)
    args = p.parse_args()
    args.output.parent.mkdir(exist_ok=True,parents=True)
    if args.cache:
        with ProcessPoolExecutor(args.workers) as pool:
            rows = [r for group in pool.map(one,[(args.cache,ms) for ms in EXPOSURES_MS])
                    for r in group]
        write(args.output.with_name('balance_scores.json'),rows)
    else:
        rows = json.loads((HERE/'balance_scores.json').read_text())
    write(args.output,compare(rows))
