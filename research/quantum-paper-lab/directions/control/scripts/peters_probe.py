"""Localize the Fig. 4c discrepancy without changing the weights, noise or seeds."""
import argparse
from itertools import product
from pathlib import Path
import sys

import numpy as np
import torch
from torch.nn.functional import linear

from peters_update import save_csv


def implementation(mode, layer):
    w, b = layer.weight.detach(), layer.bias.detach()
    if mode == 'torch':
        return layer.forward
    if mode == 'tile':
        parts = list(zip(w.split(16), b.split(16)))
        return lambda x: torch.cat([linear(x, u, v) for u, v in parts], 1)
    if mode == 'mv':
        return lambda x: (w.mv(x[0])+b)[None, :]
    if mode == 'np':
        return lambda x: torch.from_numpy(w.numpy() @ x[0].numpy()+b.numpy())[None, :]
    if mode == 'batch':
        return lambda x: linear(x.expand(16, -1).contiguous(), w, b)[:1]
    if mode == 'wide':
        return lambda x: linear(x, w.t().contiguous().t(), b)
    if mode == 'sum':
        return lambda x: (torch.sum(w*x, 1)+b)[None, :]
    if mode == 'einsum':
        return lambda x: torch.from_numpy(np.einsum('ij,j->i', w.numpy(), x[0].numpy())+b.numpy())[None, :]
    if mode == 'db':
        return lambda x: linear(x.double(), w.double(), b.double()).float()
    if mode == 'dot':
        return lambda x: torch.stack([torch.dot(u, x[0]) for u in w])[None, :]+b
    raise ValueError(mode)


def alternatives(layer):
    # Deduplicate only on these probes, not a claim of algebraic equality in float32.
    inputs = torch.randn(12, layer.weight.shape[1])
    unique = {}
    for mode in ('torch','tile','mv','np','batch','wide','sum','einsum','db','dot'):
        fn = implementation(mode, layer)
        key = torch.cat([fn(x[None, :]) for x in inputs]).numpy().tobytes()
        unique.setdefault(key, (mode, fn))
    return list(unique.values())


@torch.no_grad()
def probe(src, dest):
    sys.path.insert(0, str(src.resolve()))
    from scripts.evaluate_friction import run_episode
    from src.evaluation.fig4 import FrozenActor, DATA
    from src.evaluation.benchmark_controllers import BenchmarkEnv
    torch.set_num_threads(1)
    name = 'mlp_large_11_nominal'
    model = FrozenActor(name)
    prefix = name+'_T500/'
    with np.load(DATA/'friction_crossings.npz') as archive:
        ref = np.column_stack([archive[prefix+k] for k in ('velocity','force')])
        ref = ref[archive[prefix+'episode'] < 10]
    layers = model.model[::2]
    torch.manual_seed(42)
    variants = [alternatives(layer) for layer in layers]
    rows = []
    env = BenchmarkEnv(temperature_input=500*1e-6)
    try:
        for triplet in product(*variants):
            names, functions = zip(*triplet)
            if sum(m != 'torch' for m in names)>1 and len(set(names))>1:
                continue
            for layer, fn in zip(layers, functions):
                layer.forward = fn
            pairs = np.concatenate([run_episode(env, model, 7000000+i, 45) for i in range(10)]).astype('f')
            hits = (pairs == ref).sum(axis=0) if pairs.shape == ref.shape else ('','')
            rows.append([*names, len(ref), len(pairs), *hits, np.array_equal(pairs, ref)])
    finally:
        env.close()
    dest.parent.mkdir(parents=True, exist_ok=True)
    save_csv(dest, ('input','middle','output','reference_pairs','pairs','same_velocity','same_force','exact'), rows)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    probe(args.source, args.output)
