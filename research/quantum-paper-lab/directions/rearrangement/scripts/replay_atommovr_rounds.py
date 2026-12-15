"""Trace failed NaiveParHung inputs through the original 30 rounds and 30 more."""
import argparse
import csv
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

import numpy as np
from atommovr.algorithms.source import naive_parallel_Hung as impl
from run_atommovr_fig5c import make_benchmark, random_streams

RESULTS = Path(__file__).resolve().parents[1]/'results'
SOURCE = RESULTS/'atommovr-fig5c-20261210'
ENDPOINTS = RESULTS/'atommovr-pairs-20261215/endpoints.csv'
FINGERPRINT = '15f984b5c2aa17ad015e1c6da479b39a9f8ea57384429e5feb4652d6ddd7b6df'


def batch(job):
    point, start = job
    n = (point+1)**2*4
    with ENDPOINTS.open() as f:
        failed = {int(r['shot']):(int(r['vacant']),int(r['wrong_species']))
                  for r in csv.DictReader(f) if int(r['n_targets']) == n}
    pool = np.load(SOURCE/'initial-pool.npy',allow_pickle=False)
    result = []
    with random_streams(20261107,point,start//25):
        bench = make_benchmark(25,[point])
        a = bench.tweezer_array
        a.params = bench.phys_params_list[0]
        a.shape = [20,20]
        a.target = bench.target_configs[0,0]
        a.error_model = bench.error_models_list[0]
        target = np.asarray(a.target,dtype=int)
        sites = target.sum(axis=2)==1
        paths = impl.generate_path_naive_par
        transform = impl.transform_paths_into_moves_naive_par

        def observe_paths(array,pairs):
            ls = paths(array,pairs)
            stats.append((len(pairs),sum(bool(path) for path in ls)))
            return ls

        def observe_moves(*args):
            arr,moves = transform(*args)
            mat = arr.matrix
            occupied = mat.sum(axis=2)
            if (occupied > 1).any():
                raise ValueError('double occupancy')
            empty = int(np.count_nonzero(sites & (occupied==0)))
            wrong = int(np.count_nonzero(sites & (occupied==1) & ((mat*target).sum(axis=2)==0)))
            key = np.packbits(mat.astype(np.uint8)).tobytes()
            index = seen.setdefault(key,len(seen))
            trace.append((index,empty,wrong,*stats[-1],len(moves)))
            return arr,moves

        with patch.object(impl,'generate_path_naive_par',observe_paths), \
             patch.object(impl,'transform_paths_into_moves_naive_par',observe_moves):
            for j in range(start,start+25):
                if sum(failed[j]) == 0:
                    continue
                a.matrix = pool[j].copy()
                seen = {np.packbits(a.matrix.astype(np.uint8)).tobytes():0}
                stats,trace = [],[]
                impl.naive_par_Hung(a,round_lim=60)
                if len(trace)!=60 or trace[29][1:3]!=failed[j]:
                    raise ValueError((n,j,len(trace),failed[j],trace[29]))
                result.append([n,j,*(' '.join(map(str,seq)) for seq in zip(*trace))])
    return result


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--workers',type=int,default=4)
    args = p.parse_args()
    if sha256(Path(impl.__file__).read_bytes()).hexdigest()!=FINGERPRINT:
        raise ValueError('unexpected version of upstream planner')
    jobs = [(i,j) for i in range(6) for j in range(0,1000,25)]
    with ProcessPoolExecutor(args.workers) as pool, args.output.open('w',newline='') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow(('n','shot','states','empty','wrong','pairs','paths','moves'))
        for group in pool.map(batch,jobs):
            w.writerows(group)
            f.flush()
