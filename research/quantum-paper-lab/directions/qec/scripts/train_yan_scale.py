"""Yan Fig. 3a, d=3 and d=5. Matched full batches at both MLP training sizes."""
import argparse
import copy
from dataclasses import asdict
import fcntl
import hashlib
import importlib.metadata
import json
import math
from pathlib import Path
import sys
import time

import numpy as np
import pymatching
import torch

import run_author_neural as runner
import train_yan_large as large


def batches(pair, size, device, shuffle=False):
    # Index both tensors with one permutation. Keep the incomplete last batch.
    x, y = pair
    order = torch.randperm(len(x)) if shuffle else torch.arange(len(x))
    for indices in order.split(size):
        yield x[indices].to(device), y[indices].to(device)


def train(q, cfg, sets, baseline, seed, device, job):
    from qec_decoder.train import CosineWarmupSchedule

    torch.manual_seed(seed)
    model = q.MLPDecoder(sets['train'][0].shape[1], ratio=cfg.ratio).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=cfg.lr, weight_decay=cfg.weight_decay)
    updates = math.ceil(cfg.train_size / (cfg.batch_size * cfg.accumulation_steps))
    schedule = CosineWarmupSchedule(cfg.lr, cfg.scheduler.warmup_epochs,
                                    cfg.scheduler.decay_end_epoch, cfg.scheduler.min_lr, updates)
    checkpoint = job / 'checkpoint.pt'
    step, best, history = (large.restore(checkpoint, model, optimizer, device)
                           if checkpoint.exists() else (0, None, []))

    def evaluate(name):
        return runner.predict(model, batches(sets[name], cfg.batch_size, device))

    while len(history) < cfg.max_epochs:
        if len(history) >= cfg.epochs and history[-1]['patience'] >= cfg.patience:
            break
        start = time.monotonic()
        # The original trainer divides the odd final batch by two as well.
        loader = list(batches(sets['train'], cfg.batch_size, device, shuffle=True))
        loss, step = runner.train_epoch(model, loader, optimizer, schedule, step,
                                        accumulation=cfg.accumulation_steps)
        pred, val_loss = evaluate('selection')
        errors = int(np.count_nonzero(pred != sets['selection'][1].numpy()))
        epoch = len(history) + 1
        if step != epoch * updates or not math.isfinite(loss + val_loss):
            raise ValueError('bad update count or nonfinite loss')
        if best is None or (best['errors'] - errors) / len(pred) >= cfg.min_delta:
            best = dict(errors=errors, epoch=epoch, weights=copy.deepcopy(model.state_dict()))
        row = dict(shots=cfg.train_size, seed=seed, epoch=epoch, step=step, loss=loss,
                   selection_loss=val_loss, errors=errors, best_epoch=best['epoch'],
                   patience=epoch-best['epoch'], lr=optimizer.param_groups[0]['lr'],
                   seconds=time.monotonic()-start)
        history.append(row)
        large.save_state(checkpoint, model, optimizer, step, best, history, device)
        runner.save_json(job/'history.json', history)
        print(json.dumps(row), flush=True)
    model.load_state_dict(best['weights'])
    results = {}
    for name in ('selection', 'final'):
        pred, _ = evaluate(name)
        labels = sets[name][1].numpy().astype(np.uint8)
        results[name] = runner.comparison(pred, baseline[name], labels)
        np.savez_compressed(job/(name+'.npz'), neural=pred, mwpm=baseline[name], Y=labels)
    if results['selection']['errors'] != best['errors']:
        raise ValueError('selected model did not replay')
    runner.save_json(job/'metrics.json', dict(seed=seed, epochs=len(history),
                                              best_epoch=best['epoch'], sets=results))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--device', choices=['cpu', 'mps'], default='mps')
    parser.add_argument('--distance', type=int, choices=[3, 5], default=3)
    args = parser.parse_args()
    d = args.distance
    args.output.mkdir(parents=True, exist_ok=True)
    lock = (args.output/'.lock').open('a')
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    source = args.source.resolve()
    reference = json.loads((Path(__file__).resolve().parents[1] /
                            'results/yan-large-d3-100k-20261217/signature.json').read_text())
    files = {p.name: large.sha(p) for p in (source/'qec_decoder').glob('*.py')}
    if files != {k: v for k, v in reference['files'].items() if k not in
                 ('train_yan_large.py', 'run_author_neural.py')}:
        raise ValueError('expected unmodified author code at '+large.REV)
    for module in (__file__, large.__file__, runner.__file__):
        files[Path(module).name] = large.sha(Path(module))
    torch.set_num_threads(2)
    sys.path.insert(0, str(source))
    import qec_decoder as q
    circuit = q.make_surface_code_circuit(d, d, .005)
    expected = reference['data']
    if d == 5:
        from yan_mlp_d5 import DATA
        expected = DATA
    model = q.MLPDecoder(circuit.num_detectors, ratio=1.)
    if circuit.num_detectors != d*(d*d-1) or q.count_parameters(model) != {3:12648449, 5:12746753}[d]:
        raise ValueError('expected Table 4 Large')
    matcher = pymatching.Matching.from_detector_error_model(circuit.detector_error_model(decompose_errors=True))
    for size in (500000, 100000):
        out = args.output / str(size)
        out.mkdir(exist_ok=True)
        cfg = q.make_benchmark_config('mlp', d=d, r=d, ratio=1., train_size=size, num_workers=0)
        sets, baseline, data = {}, {}, {}
        for i, name in enumerate(('train', 'selection', 'final')):
            seed = 20261102 + i
            x, y = circuit.compile_detector_sampler(seed=seed).sample(
                50000 if i else size, separate_observables=True)
            sets[name] = torch.tensor(x, dtype=torch.float32), torch.tensor(y, dtype=torch.float32)
            data[name] = dict(seed=seed, shots=len(x),
                              xy_sha256=hashlib.sha256(x.tobytes()+y.tobytes()).hexdigest())
            if i:
                baseline[name] = matcher.decode_batch(x)
                data[name]['mwpm_errors'] = int(np.count_nonzero(baseline[name] != y))
            if (i or size == 100000) and data[name] != expected[name]:
                raise ValueError('samples differ from the reference at this distance')
        signature = dict(source=large.REV, train=asdict(cfg), architecture=model.get_arch_info(),
                         parameters=q.count_parameters(model), seeds=list(large.SEEDS), device=args.device,
                         versions={p: importlib.metadata.version(p) for p in reference['versions']},
                         data=data, files=files)
        path = out/'signature.json'
        if path.exists():
            if json.loads(path.read_text()) != signature:
                raise ValueError('data, code or configuration changed')
        elif list(out.glob('mlp-seed*')):
            raise ValueError('missing signature')
        else:
            runner.save_json(path, signature)
        print(size, data, flush=True)
        for seed in large.SEEDS:
            job = out/f'mlp-seed{seed}'
            job.mkdir(exist_ok=True)
            if not (job/'metrics.json').exists():
                train(q, cfg, sets, baseline, seed, args.device, job)


if __name__ == '__main__':
    main()
