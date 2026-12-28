"""Chongder 2607.05814v2. Use the upstream Trainer from commit 0adace6 on PYTHONPATH."""
import argparse
import hashlib
import json
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pymatching
import stim
import torch

DISTANCES = (3, 5, 7, 9, 11)
# p in units of 1e-4. Separate IDs keep the calibration/test streams independent.
NOISE = (1, 2, 5, 10, 20, 50)
SEEDS = range(42, 47)
N = 50_000


def jobs():
    for mode in ('paper', 'repo'):
        for seed in SEEDS:
            yield mode, 7, 10, seed
        for d in DISTANCES:
            for p in (NOISE if mode == 'paper' else [10]):
                if (d, p) != (7, 10):
                    yield mode, d, p, 42


def key(mode, d, p, seed):
    return f'{mode}-d{d}-p{p}-s{seed}'


def circuit(mode, d, p):
    return stim.Circuit.generated('surface_code:rotated_memory_x', distance=d, rounds=d,
                                  after_clifford_depolarization=p/10000,
                                  before_measure_flip_probability=p/10000 if mode == 'paper' else 0)


def sample(c, n, seed):
    x, y = c.compile_detector_sampler(seed=seed).sample(n, separate_observables=True)
    return x, y[:, 0]


def stream(d, p, seed, stage):
    return ((seed * 20 + d) * 100 + p) * 100 + stage


def digest(*arrays):
    h = hashlib.sha256()
    for a in arrays:
        h.update(a.tobytes())
    return h.hexdigest()


def match(c, x, split=False):
    graph = pymatching.Matching.from_detector_error_model(
        c.detector_error_model(decompose_errors=split))
    return graph.decode_batch(x)[:, 0]


def fit(work, job):
    # Trainer uses the authors' split, batch order, scheduler, early stopping and checkpoint.
    from training.trainer import Trainer
    torch.set_num_threads(1)
    mode, d, p, seed = job
    folder = work/key(*job)
    folder.mkdir(exist_ok=True, parents=True)
    record = folder/'fit.json'
    if record.exists() and (folder/'best_model.pt').exists():
        return
    c = circuit(mode, d, p)
    data_seed = stream(d, p, seed, 0)
    x, y = sample(c, N, data_seed)
    target = y if mode == 'paper' else match(c, x)
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        data = Path(tmp)/'input.npz'
        np.savez(data, syndromes=x, labels=target[:, None], metadata='{}')
        torch.manual_seed(seed)
        t = Trainer(data, batch_size=256, epochs=30, checkpoint_directory=folder,
                    history_file=folder/'history.csv')
        t.train()
    best = torch.load(folder/'best_model.pt', map_location='cpu', weights_only=True)
    info = dict(mode=mode, distance=d, p=p/10000, seed=seed, stim_seed=data_seed,
                input_sha256=digest(x, y, target), mismatches=int((target != y).sum()),
                train_positives=int(target[t.train_loader.dataset.indices].sum()),
                val_positives=int(target[t.validation_loader.dataset.indices].sum()),
                split_sha256=digest(np.array(t.train_loader.dataset.indices, dtype='<i8')),
                best_epoch=best['epoch']+1, val_loss=best['loss'],
                history=t.history.records,
                weights_sha256=digest(*(v.numpy() for v in best['model_state_dict'].values())))
    assert best['epoch'] == np.argmin([r['validation_loss'] for r in info['history']])
    record.write_text(json.dumps(info))
    print('FIT', key(*job), len(info['history']), best['epoch']+1, flush=True)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--work', type=Path, required=True)
    ap.add_argument('--workers', type=int, default=4)
    ap.add_argument('--first', action='store_true')
    args = ap.parse_args()
    if args.first:
        fit(args.work, next(jobs()))
    else:
        with ProcessPoolExecutor(args.workers) as pool:
            list(pool.map(fit, [args.work]*len(list(jobs())), jobs()))
