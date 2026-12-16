"""Yan et al. Fig. 3a, d=3, Large CNN. Retain one atomic epoch checkpoint per seed."""
import argparse
import copy
from dataclasses import asdict
import fcntl
import hashlib
import importlib.metadata
import json
import math
from pathlib import Path
import subprocess
import sys
import time

import numpy as np
import pymatching
import torch
from torch.utils.data import DataLoader, TensorDataset, default_collate

import run_author_neural as runner

REV = 'aeca633b4c30022193dfe1b18a41e860d3496b87'
SEEDS = (17, 29, 43)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def large(q, circuit):
    net = q.CNN3DDecoder(1, 3, 3, circuit, ratio=1.)
    if (net.channels != {'c1': 32, 'c2': 64, 'bottle': 8, 'fc': 128}
            or net.fc1.in_features != 512 or net.fc1_dropout.p != .5
            or q.count_parameters(net) != 513553):
        raise ValueError('not the Table 5 Large network')
    for i, block in enumerate((net.res_block1, net.res_block2, net.res_block3), 1):
        if block.dropout.p != .1 or block.conv1.dilation != (i,)*3 or block.conv2.dilation != (i,)*3:
            raise ValueError('unexpected residual block')
    return net


def save_state(path, model, opt, step, best, history, device):
    runner.save_checkpoint(path, dict(
        model=model.state_dict(), optimizer=opt.state_dict(), step=step, best=best, history=history,
        cpu_rng=torch.get_rng_state(), mps_rng=torch.mps.get_rng_state() if device == 'mps' else None))


def restore(path, model, opt, device):
    state = torch.load(path, map_location='cpu', weights_only=True)
    model.load_state_dict(state['model'])
    opt.load_state_dict(state['optimizer'])
    torch.set_rng_state(state['cpu_rng'])
    if device == 'mps':
        torch.mps.set_rng_state(state['mps_rng'])
    return state['step'], state['best'], state['history']


def train(q, circuit, config, sets, mwpm, seed, device, job):
    from qec_decoder.train import CosineWarmupSchedule

    torch.manual_seed(seed)
    model = large(q, circuit).to(device)
    opt = torch.optim.AdamW(model.parameters(), lr=config.lr, weight_decay=config.weight_decay)

    def to_device(batch):
        return tuple(t.to(device) for t in default_collate(batch))

    loaders = {k: DataLoader(TensorDataset(*(torch.tensor(a, dtype=torch.float32)
                                            for a in data)), batch_size=config.batch_size,
                             shuffle=k == 'train', collate_fn=to_device) for k, data in sets.items()}
    schedule = CosineWarmupSchedule(config.lr, config.scheduler.warmup_epochs,
                                    config.scheduler.decay_end_epoch, config.scheduler.min_lr, 4)
    checkpoint = job/'checkpoint.pt'
    step, best, history = restore(checkpoint, model, opt, device) if checkpoint.exists() else (0, None, [])
    if step != len(history)*4:
        raise ValueError('wrong update count')
    while len(history) < config.max_epochs:
        if len(history) >= config.epochs and history[-1]['patience'] >= config.patience:
            break
        started = time.monotonic()
        loss, step = runner.train_epoch(model, loaders['train'], opt, schedule, step,
                                        accumulation=config.accumulation_steps)
        pred, val_loss = runner.predict(model, loaders['selection'])
        errors = int(np.count_nonzero(pred != sets['selection'][1]))
        if not math.isfinite(loss + val_loss):
            raise ValueError('nonfinite loss')
        epoch = len(history) + 1
        if best is None or (best['errors'] - errors)/50000 >= config.min_delta:
            best = dict(errors=errors, epoch=epoch, weights=copy.deepcopy(model.state_dict()))
        row = dict(seed=seed, epoch=epoch, step=step, loss=loss, selection_loss=val_loss,
                   errors=errors, best_epoch=best['epoch'], patience=epoch-best['epoch'],
                   lr=opt.param_groups[0]['lr'], seconds=time.monotonic()-started)
        history.append(row)
        save_state(checkpoint, model, opt, step, best, history, device)
        runner.save_json(job/'history.json', history)
        print(json.dumps(row), flush=True)
    model.load_state_dict(best['weights'])
    results = {}
    for name in ('selection', 'final'):
        pred, _ = runner.predict(model, loaders[name])
        labels = sets[name][1]
        results[name] = runner.comparison(pred, mwpm[name], labels)
        np.savez_compressed(job/(name+'.npz'), neural=pred, mwpm=mwpm[name], Y=labels)
    if results['selection']['errors'] != best['errors']:
        raise ValueError('restored model differs from selected model')
    runner.save_json(job/'metrics.json', dict(seed=seed, epochs=len(history), best_epoch=best['epoch'],
                                              sets=results))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--device', choices=['cpu', 'mps'], default='mps')
    args = parser.parse_args()
    out = args.output
    out.mkdir(parents=True, exist_ok=True)
    lock = (out/'.lock').open('a')
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    if (out/'run.json').exists():
        raise ValueError('use a dedicated training folder')
    source = args.source.resolve()
    if (subprocess.check_output(['git', '-C', source, 'rev-parse', 'HEAD'], text=True).strip() != REV
            or subprocess.call(['git', '-C', source, 'diff', '--quiet', 'HEAD', '--', 'qec_decoder'])):
        raise ValueError('use the unmodified author checkout at '+REV)
    torch.set_num_threads(2)
    sys.path.insert(0, str(source))
    import qec_decoder as q
    circuit = q.make_surface_code_circuit(3, 3, .005)
    dem = circuit.detector_error_model(decompose_errors=True)
    matcher = pymatching.Matching.from_detector_error_model(dem)
    cfg = q.make_benchmark_config('cnn', d=3, r=3, ratio=1., train_size=100000, num_workers=0)
    model = large(q, circuit)
    sets, mwpm, data = {}, {}, {}
    for i, name in enumerate(('train', 'selection', 'final')):
        seed = 20261102 + i
        x, y = circuit.compile_detector_sampler(seed=seed).sample(
            50000 if i else 100000, separate_observables=True)
        sets[name] = (x, y)
        data[name] = dict(seed=seed, shots=len(x), xy_sha256=hashlib.sha256(x.tobytes()+y.tobytes()).hexdigest())
        if i:
            mwpm[name] = matcher.decode_batch(x)
            data[name]['mwpm_errors'] = int(np.count_nonzero(mwpm[name] != y))
    signature = dict(source=REV, train=asdict(cfg), architecture=model.get_arch_info(), fc_dropout=.5,
                     parameters=q.count_parameters(model), seeds=list(SEEDS), device=args.device, data=data,
                     versions={p: importlib.metadata.version(p) for p in ('numpy','torch','stim','pymatching','brevitas')},
                     files={p.name: sha(p) for p in [Path(__file__), Path(runner.__file__),
                            *(source/'qec_decoder').glob('*.py')]})
    path = out/'signature.json'
    if path.exists():
        if json.loads(path.read_text()) != signature:
            raise ValueError('data, code, or settings changed since checkpoint')
    elif list(out.glob('cnn-seed*')):
        raise ValueError('missing signature')
    else:
        runner.save_json(path, signature)
    print('Large CNN', signature['parameters'], data, flush=True)
    records = []
    for seed in SEEDS:
        job = out/f'cnn-seed{seed}'
        job.mkdir(exist_ok=True)
        if not (job/'metrics.json').exists():
            train(q, circuit, cfg, sets, mwpm, seed, args.device, job)
        records.append(json.loads((job/'metrics.json').read_text()))
        runner.save_json(out/'records.json', records)


if __name__ == '__main__':
    main()
