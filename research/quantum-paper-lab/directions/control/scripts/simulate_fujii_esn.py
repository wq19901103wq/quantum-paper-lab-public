"""Paired ESNs for Fujii & Nakajima Fig. 14. One restartable job per size and draw."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy.linalg import eigvals

from fujii_reservoir_capacity import RCOND, SEED, SPLIT, targets

SIZES = (10, 20, 30, 50, 100, 200, 300, 500)
RADII = np.arange(1,41)/20
DRAWS = 100
DELAYS = {task:list(range(501)) for task in ('STM','PC')}
FIELDS = ('stm','pc','pc_without_zero','zero','stm_background','pc_background','rank')


def inputs(index):
    seed = np.random.SeedSequence([SEED,index]).spawn(2)[1]
    return np.random.default_rng(seed).integers(2,size=5000,dtype=np.int64)


def network(size, index):
    rng = np.random.default_rng([SEED,index,14,size])
    weights = rng.uniform(-1,1,(size,size))
    win = rng.uniform(-1,1,(size,1))
    return weights / np.max(np.abs(eigvals(weights))), win


def evolve(w, win, bits, radii=RADII, discard=1000):
    # Each column is a separate network. The only shared quantities are w and win.
    scale = np.tile(radii,2)
    state = np.zeros((len(w),len(scale)))
    states = np.empty((len(bits)-discard,*state.shape))
    drive = [win*np.repeat([-1.,0.],len(radii)), win]
    for i,bit in enumerate(bits):
        state = w @ state
        state *= scale
        state += drive[bit]
        np.tanh(state,out=state)
        if i>=discard:
            states[i-discard] = state
    return states


def scores(x, labels, split=SPLIT):
    # Same SVD cutoff as the QR simulations. Reuse the factorization for all 1,002 outputs.
    design = np.column_stack((np.ones(len(x)), x))
    u, s, vt = np.linalg.svd(design[:split],full_matrices=False)
    rank = np.count_nonzero(s>s[0]*RCOND)
    beta = vt[:rank].T @ ((u[:,:rank].T @ labels[:split])/s[:rank,None])
    pred = design[split:] @ beta
    pred -= pred.mean(axis=0)
    test = labels[split:]-labels[split:].mean(axis=0)
    denom = np.einsum('ij,ij->j',pred,pred)*np.einsum('ij,ij->j',test,test)
    score = np.divide(np.einsum('ij,ij->j',pred,test)**2,denom,
                      out=np.zeros_like(denom),where=denom>0)
    stm,pc = np.split(score,2)
    adjusted = pc-pc[-1]
    return ((stm-stm[-1]).sum(),adjusted.sum(),adjusted[1:].sum(),adjusted[0],
            stm[-1],pc[-1],rank)


def draw(job):
    out, n, i = job
    path = out/f'{n}-{i}.npy'
    if path.exists():
        result = np.load(path,allow_pickle=False)
        if result.shape != (2,40,len(FIELDS)) or not np.isfinite(result).all():
            raise ValueError(path)
        return
    bits = inputs(i)
    labels = targets(bits,DELAYS)
    states = evolve(*network(n,i),bits)
    result = np.array([scores(x,labels) for x in states.transpose(2,0,1)])
    if not np.isfinite(result).all():
        raise ArithmeticError((n,i))
    temp = path.with_suffix('.partial.npy')
    np.save(temp,result.reshape(2,40,-1),allow_pickle=False)
    temp.replace(path)


def simulate(out, workers):
    out.mkdir(parents=True, exist_ok=True)
    jobs = [(out,n,i) for i in range(DRAWS) for n in SIZES[::-1]]
    with ProcessPoolExecutor(workers) as pool:
        for k,_ in enumerate(pool.map(draw,jobs),1):
            if k%16==0:
                print(k,len(jobs),flush=True)
    values = np.stack([np.stack([np.load(out/f'{n}-{i}.npy',allow_pickle=False)
                                for i in range(DRAWS)]) for n in SIZES])
    np.savez_compressed(out/'trials.npz', capacities=values, fields=FIELDS, sizes=SIZES, radii=RADII)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--outdir',type=Path,required=True)
    parser.add_argument('--workers',type=int,default=6)
    args=parser.parse_args()
    simulate(args.outdir,args.workers)
