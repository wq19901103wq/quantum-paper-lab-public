"""FAST Fig. 3 conditional Hungarian baseline, no GNN or optical transport."""
import argparse
import csv
import ctypes
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import math
import os
import platform
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np

SOURCE = Path(__file__).with_name('fast_hungarian.cpp')
TARGETS, SIDE, SEED = 101, 127, 20261215


def build(folder):
    path = Path(folder)/'assign.so'
    flags = []
    if sys.platform == 'darwin':
        sdk = subprocess.check_output(['xcrun','--show-sdk-path'],text=True).strip()
        flags = ['-arch', platform.machine(), '-isystem', sdk+'/usr/include/c++/v1']
    subprocess.run([os.environ.get('CXX','c++'), *flags, '-O3','-std=c++17','-fPIC',
                    '-shared', str(SOURCE), '-o', str(path)],check=True)
    solve = ctypes.CDLL(str(path)).assign_grid
    def array(dtype):
        return np.ctypeslib.ndpointer(dtype=dtype, ndim=1, flags='C_CONTIGUOUS')
    solve.argtypes = [ctypes.c_int]*3 + [array(np.uint8)] + [array(np.int32)]*3
    solve.restype = ctypes.c_int
    return solve


def grid(side, pitch):
    return (np.indices((side, side)).reshape(2, -1).T-side//2)*pitch


def assignment(solve, n, sites, radius=200):
    m = len(sites)
    if (sites.shape != (m,m) or n%2 != 1 or m%2 != 1 or not 1 <= n <= 101
            or not 1 <= m <= 127 or np.count_nonzero(sites)<n*n or not 1 <= radius <= 12800):
        raise ValueError('Need odd square grids with enough occupied sites and a valid radius')
    mask = np.ascontiguousarray(sites != 0, dtype=np.uint8).ravel()
    cols, u, v = [np.empty(k,dtype=np.int32) for k in (n*n,n*n,m*m)]
    while True:
        rc = solve(n,m,radius,mask,cols,u,v)
        if not rc:
            break
        if rc not in (1,2) or radius>=12800:
            raise ArithmeticError(f'Assignment could not be certified ({rc})')
        radius = min(radius*2,12800)
    if not (np.all((cols>=0)&(cols<m*m)) and mask[cols].all() and len(np.unique(cols))==n*n):
        raise ArithmeticError('Not an injection into occupied sites')
    cost = np.square(grid(n,63)-grid(m,50)[cols]).sum(axis=1)
    if (v.max()>0 or u.max()>radius**2 or cost.sum()!=u.sum()+v.sum()
            or not np.array_equal(cost, u+v[cols])):
        raise ArithmeticError('Dual certificate failed')
    return cols, cost, radius, u, v


def run(solve, i, p=.8):
    mask = np.random.default_rng([SEED,i]).random((SIDE,SIDE)) < p
    cols, cost, radius, u, v = assignment(solve, TARGETS, mask)
    lengths = np.sqrt(cost)/50
    return dict(index=i, occupied=int(mask.sum()), mean=float(lengths.mean()),
                maximum=float(lengths.max()), radius=radius/50, primal=int(cost.sum()),
                dual=int(u.sum()+v.sum()), max_row_dual=int(u.max()),
                columns_sha256=hashlib.sha256(cols.astype('<i4').tobytes()).hexdigest())


def summarize(rows):
    metrics = {}
    for key, paper, caption in [('mean',.5112,.5112), ('maximum',1.8242,1.82)]:
        a = np.array([r[key] for r in rows])
        mean, sd = float(a.mean()), float(a.std(ddof=1))
        metrics[key] = dict(legend=paper, caption=caption, simulated=mean,
            delta=mean-paper, caption_delta=mean-caption, sd=sd, se=sd/math.sqrt(len(rows)),
            half_last_digit_pass=abs(mean-paper)<=.00005, minimum=float(a.min()), maximum=float(a.max()))
    return metrics


def evaluate(out, workers):
    rates = (.8,.75,.7)
    with tempfile.TemporaryDirectory() as folder:
        solve = build(folder)
        with ThreadPoolExecutor(workers) as pool:
            samples = {p:list(pool.map(lambda i:run(solve,i,p), range(1024))) for p in rates}
    rows = samples[.8]
    metrics = dict(paper='arXiv:2604.08669v1 Fig. 3', paper_reproduced=False,
                   model='conditional squared-distance assignment', initial_side=SIDE,
                   target_side=TARGETS, loading=.8, pitch=1.26, instances=len(rows),
                   max_radius=max(r['radius'] for group in samples.values() for r in group),
                   seed=SEED, stats=summarize(rows),
                   sensitivity={str(p):summarize(samples[p]) for p in rates[1:]})
    out.parent.mkdir(parents=True,exist_ok=True)
    with out.with_name('comparison.csv').open('w',newline='') as stream:
        writer = csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    with out.with_name('sensitivity.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream,fieldnames=['loading',*rows[0]],lineterminator='\n')
        writer.writeheader()
        for p in rates[1:]:
            writer.writerows(dict(loading=p, **row) for row in samples[p])
    out.write_text(json.dumps(metrics, indent=2, allow_nan=False)+'\n')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path, required=True)
    parser.add_argument('--workers',type=int,default=5)
    args=parser.parse_args()
    evaluate(args.output,args.workers)
