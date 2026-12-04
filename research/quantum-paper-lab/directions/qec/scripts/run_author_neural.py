"""Run the authors' neural-decoder models with resumable CPU training.

Source: GrahamYan/QEC-neural-decoder-benchmark, commit recorded in run.json.
The epoch loop follows qec_decoder.train, including its incomplete-accumulation
and GNN update conventions. MLP-only microbatches preserve the batch objective;
dropout draws need not match an unsplit execution. Other models are never split.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import math
import random
import resource
import subprocess
import sys
import time
from dataclasses import asdict
from pathlib import Path

import numpy as np
import pymatching
import torch
from torch import nn
from torch.utils.data import DataLoader

from decoder_metrics import wilson


def save_json(path, value):
    temp = path.with_suffix(path.suffix + '.tmp')
    temp.write_text(json.dumps(value, indent=2, ensure_ascii=False) + '\n')
    temp.replace(path)


def save_checkpoint(path, value):
    temp = path.with_suffix('.tmp')
    torch.save(value, temp)
    temp.replace(path)


def make_model(q, name, circuit, dem, d, r, ratio):
    return {
        'mlp': lambda: q.MLPDecoder(circuit.num_detectors, ratio=ratio),
        'cnn': lambda: q.CNN3DDecoder(1, d, r, circuit, ratio=ratio),
        'tcn': lambda: q.TCNDecoder(1, d, r, circuit, ratio=ratio),
        'transformer': lambda: q.TransformerDecoder(1, d, r, circuit, ratio=ratio),
        'gnn': lambda: q.GNNDecoder(dem, ratio=ratio, num_iterations=d),
    }[name]()


def train_epoch(model, loader, optimizer, schedule, optimizer_step,
                accumulation=2, microbatch=0, logical_matrix=None):
    from qec_decoder.train import _soft_xor_prob
    if microbatch and (logical_matrix is not None or any(
            isinstance(m, nn.modules.batchnorm._BatchNorm) for m in model.modules())):
        raise ValueError('Microbatch splitting is only supported for the MLP.')
    model.train()
    optimizer.zero_grad()
    total_loss = 0.0
    for batch_idx, (x, y) in enumerate(loader):
        if y.ndim == 1:
            y = y[:, None]
        if logical_matrix is not None:
            # Author GNN trainer does not implement accumulation_steps.
            optimizer.zero_grad()
            logits, syndrome = model(x, compute_syn_loss=True)
            loss = nn.functional.binary_cross_entropy(
                _soft_xor_prob(logits.sigmoid(), logical_matrix), y) + .5 * syndrome.mean()
            loss.backward()
            total_loss += loss.item()
        else:
            size = microbatch or len(x)
            for start in range(0, len(x), size):
                logits = model(x[start:start + size])
                piece_y = y[start:start + size]
                loss = nn.functional.binary_cross_entropy_with_logits(logits, piece_y)
                weight = len(piece_y) / len(x)
                (loss * weight / accumulation).backward()
                total_loss += loss.item() * weight
        if (logical_matrix is not None or (batch_idx + 1) % accumulation == 0
                or batch_idx + 1 == len(loader)):
            nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            lr = schedule.get_lr(optimizer_step)
            for group in optimizer.param_groups:
                group['lr'] = lr
            optimizer.step()
            optimizer.zero_grad()
            optimizer_step += 1
    return total_loss / len(loader), optimizer_step


@torch.no_grad()
def predict(model, loader, logical_matrix=None):
    model.eval()
    predictions, loss_sum, count = [], 0.0, 0
    for x, y in loader:
        if logical_matrix is None:
            logits = model(x)
            loss_sum += nn.functional.binary_cross_entropy_with_logits(
                logits, y, reduction='sum').item()
            pred = logits > 0
        else:
            logits, _ = model(x, compute_syn_loss=False)
            pred = ((logits > 0).float() @ logical_matrix) % 2
        predictions.append(pred.cpu().numpy().astype(np.uint8))
        count += len(y)
    return np.concatenate(predictions), loss_sum / count if logical_matrix is None else None


def comparison(pred, baseline, labels):
    bad = np.any(pred != labels, axis=1)
    base_bad = np.any(baseline != labels, axis=1)
    return {'shots': len(labels), 'errors': int(bad.sum()), 'ler': float(bad.mean()),
            'wilson95': wilson(int(bad.sum()), len(labels)),
            'mwpm_errors': int(base_bad.sum()), 'mwpm_ler': float(base_bad.mean()),
            'mwpm_wilson95': wilson(int(base_bad.sum()), len(labels)),
            'paired_neural_only_wrong': int(np.sum(bad & ~base_bad)),
            'paired_mwpm_only_wrong': int(np.sum(~bad & base_bad)),
            'paired_both_wrong': int(np.sum(bad & base_bad))}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--source', type=Path, required=True)
    ap.add_argument('--output', type=Path, required=True)
    ap.add_argument('--models', nargs='+', choices=['mlp', 'cnn', 'tcn', 'transformer', 'gnn'], default=['mlp'])
    ap.add_argument('--seeds', nargs='+', type=int, default=[17, 29, 43])
    ap.add_argument('--distance', type=int, default=3)
    ap.add_argument('--ratio', type=float, default=.5)
    ap.add_argument('--train-shots', type=int, default=100_000)
    ap.add_argument('--test-shots', type=int, default=50_000)
    ap.add_argument('--data-seed', type=int, default=20261102)
    ap.add_argument('--batch-size', type=int, default=16384)
    ap.add_argument('--microbatch', type=int, default=512)
    ap.add_argument('--eval-batch', type=int, default=1024)
    ap.add_argument('--epochs', type=int, default=100)
    ap.add_argument('--max-epochs', type=int, default=150)
    ap.add_argument('--threads', type=int, default=1)
    ap.add_argument('--stop-after-epochs', type=int, default=0, help='Save unfinished checkpoint after this many new epochs.')
    ap.add_argument('--resume', action='store_true')
    args = ap.parse_args()
    if args.microbatch < 0 or args.stop_after_epochs < 0:
        ap.error('microbatch and stop-after-epochs must be nonnegative')
    if args.microbatch and args.models != ['mlp']:
        ap.error('--microbatch is supported only with --models mlp')
    if min(args.train_shots, args.test_shots, args.batch_size, args.eval_batch, args.epochs, args.threads) <= 0:
        ap.error('sizes and epochs must be positive')
    if args.distance < 3 or args.distance % 2 == 0 or args.ratio <= 0:
        ap.error('distance must be odd and >= 3; ratio must be positive')
    if args.max_epochs < args.epochs:
        ap.error('max-epochs must be >= epochs')
    torch.set_num_threads(args.threads)
    torch.set_num_interop_threads(1)
    sys.path.insert(0, str(args.source.resolve()))
    import qec_decoder as q
    from qec_decoder.train import CosineWarmupSchedule
    source_commit = subprocess.check_output(['git', '-C', str(args.source), 'rev-parse', 'HEAD'], text=True).strip()
    source_hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                     for p in sorted((args.source / 'qec_decoder').glob('*.py'))}
    signature = {k: str(v) if isinstance(v, Path) else v for k, v in vars(args).items()
                 if k not in ('resume', 'stop_after_epochs', 'output')}
    signature['source_commit'] = source_commit
    signature['source_hashes'] = source_hashes
    signature['runner_sha256'] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    out = args.output
    if out.exists() and not args.resume:
        ap.error('output exists; use --resume to preserve its data/checkpoints')
    out.mkdir(parents=True, exist_ok=True)
    run_path = out / 'run.json'
    if run_path.exists():
        run = json.loads(run_path.read_text())
        if run['signature'] != signature:
            ap.error('resume configuration or source changed')
        if run['status'] == 'passed':
            print('Already completed; no work repeated.')
            return
    else:
        run = {'status': 'running', 'paper_reproduced': False,
               'command': sys.argv, 'signature': signature,
               'scope': 'Author source models; d3 small 100k is one original grid point. Full paper is not reproduced.',
               'selection': 'Author best selection-set accuracy; additional independent final test.',
               'execution_changes': ['CPU, workers=0, explicit Stim seeds and saved raw shots',
                                     'Epoch checkpoints and independent final test',
                                     'MLP microbatch objective accumulation; dropout RNG sequence differs' if args.microbatch else 'No training microbatch split'],
               'versions': {k: importlib.metadata.version(k) for k in ('torch','numpy','scipy','stim','pymatching','brevitas')}}
        save_json(run_path, run)
    circuit = q.make_surface_code_circuit(args.distance, args.distance, .005)
    dem = circuit.detector_error_model(decompose_errors=True)
    (out / 'circuit.stim').write_text(str(circuit))
    (out / 'model.dem').write_text(str(dem))
    sets, baselines = {}, {}
    matcher = pymatching.Matching.from_detector_error_model(dem)
    for i, split in enumerate(('train', 'selection', 'final')):
        data_path = out / f'{split}.npz'
        if not data_path.exists():
            shots = args.train_shots if split == 'train' else args.test_shots
            x, y = circuit.compile_detector_sampler(seed=args.data_seed + i).sample(shots, separate_observables=True)
            np.savez_compressed(data_path, X=x.astype(np.uint8), Y=y.astype(np.uint8))
        sets[split] = q.QECDataset(str(data_path))
        if split != 'train':
            baselines[split] = matcher.decode_batch(sets[split].inputs)
    save_json(out / 'data.json', {split: {'shots': len(ds), 'seed': args.data_seed + i,
                'sha256': hashlib.sha256((out / f'{split}.npz').read_bytes()).hexdigest(),
                'logical_flip_count': int(ds.targets.sum()), 'mean_detector_density': float(ds.inputs.mean())}
                for i, (split, ds) in enumerate(sets.items())})
    records_path = out / 'records.json'
    records = json.loads(records_path.read_text()) if records_path.exists() else []
    for name in args.models:
        for seed in args.seeds:
            if any(r['model'] == name and r['seed'] == seed for r in records):
                continue
            tick = time.perf_counter()
            job = out / f'{name}-seed{seed}'
            job.mkdir(exist_ok=True)
            torch.manual_seed(seed)
            np.random.seed(seed)
            random.seed(seed)
            model = make_model(q, name, circuit, dem, args.distance, args.distance, args.ratio)
            config = q.make_benchmark_config(name, d=args.distance, r=args.distance, ratio=args.ratio,
                      train_size=args.train_shots, batch_size=args.batch_size, num_workers=0,
                      epochs=args.epochs, max_epochs=args.max_epochs)
            save_json(job / 'config.json', {'train': asdict(config), 'architecture': model.get_arch_info(),
                                           'parameters': q.count_parameters(model)})
            logical = None
            if name == 'gnn':
                h, l, _ = q.dem_to_check_matrix(dem)
                logical = torch.from_numpy(l.toarray().T).float()
                save_json(job / 'graph.json', {'H_shape': h.shape, 'L_shape': l.shape,
                                             'max_H': int(h.max()), 'max_L': int(l.max()),
                                             'note': 'Author matrix unchanged, including repeated logical targets.'})
            loaders = {split: DataLoader(ds, batch_size=args.batch_size if split == 'train' else args.eval_batch,
                             shuffle=split == 'train', num_workers=0, drop_last=False)
                       for split, ds in sets.items()}
            optimizer = torch.optim.AdamW(model.parameters(), lr=config.lr, weight_decay=config.weight_decay)
            steps_per_epoch = len(loaders['train']) if logical is not None else math.ceil(len(loaders['train']) / config.accumulation_steps)
            schedule = CosineWarmupSchedule(config.lr, config.scheduler.warmup_epochs,
                       config.scheduler.decay_end_epoch, config.scheduler.min_lr, steps_per_epoch)
            start, step, best_acc, best_epoch, patience, previous_seconds = 0, 0, -1.0, 0, 0, 0.0
            history = []
            checkpoint = job / 'checkpoint.pt'
            if checkpoint.exists():
                state = torch.load(checkpoint, map_location='cpu', weights_only=False)
                model.load_state_dict(state['model'])
                optimizer.load_state_dict(state['optimizer'])
                torch.set_rng_state(state['rng'])
                start, step, best_acc, best_epoch, patience, previous_seconds, history = (
                    state[k] for k in ('epoch','step','best_acc','best_epoch','patience','seconds','history'))
            epoch = start
            while epoch < config.max_epochs and not (epoch >= config.epochs and patience >= config.patience):
                t0 = time.perf_counter()
                loss, step = train_epoch(model, loaders['train'], optimizer, schedule, step,
                              config.accumulation_steps, args.microbatch, logical)
                pred, val_loss = predict(model, loaders['selection'], logical)
                acc = float(np.mean(np.all(pred == sets['selection'].targets, axis=1)))
                epoch += 1
                if acc >= best_acc + config.min_delta:
                    best_acc, best_epoch, patience = acc, epoch, 0
                    save_checkpoint(job / 'best.pt', model.state_dict())
                else:
                    patience += 1
                row = {'model': name, 'seed': seed, 'epoch': epoch, 'train_loss': loss,
                       'selection_loss': val_loss, 'selection_ler': 1 - acc,
                       'best_epoch': best_epoch, 'patience': patience,
                       'lr': optimizer.param_groups[0]['lr'], 'seconds': time.perf_counter() - t0}
                history.append(row)
                print(json.dumps(row), flush=True)
                save_checkpoint(checkpoint, {'model': model.state_dict(), 'optimizer': optimizer.state_dict(),
                    'rng': torch.get_rng_state(), 'epoch': epoch, 'step': step, 'best_acc': best_acc,
                    'best_epoch': best_epoch, 'patience': patience, 'history': history,
                    'seconds': previous_seconds + time.perf_counter() - tick})
                save_json(job / 'history.json', history)
                if args.stop_after_epochs and epoch - start >= args.stop_after_epochs:
                    print('Saved unfinished checkpoint; no final-test result published.', flush=True)
                    return
            model.load_state_dict(torch.load(job / 'best.pt', map_location='cpu', weights_only=True))
            record = {'model': name, 'seed': seed, 'epochs': epoch, 'best_epoch': best_epoch,
                      'parameters': q.count_parameters(model), 'sets': {}}
            for split in ('selection', 'final'):
                pred, _ = predict(model, loaders[split], logical)
                record['sets'][split] = comparison(pred, baselines[split], sets[split].targets)
                np.savez_compressed(job / f'{split}-predictions.npz', neural=pred,
                                    mwpm=baselines[split], Y=sets[split].targets)
            record['seconds'] = previous_seconds + time.perf_counter() - tick
            record['process_peak_rss_bytes'] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * (1 if sys.platform == 'darwin' else 1024)
            save_json(job / 'metrics.json', record)
            records.append(record)
            save_json(records_path, records)
    save_json(out / 'metrics.json', {'paper_reproduced': False, 'primary_metric': 'per-shot LER',
              'records': records, 'selection_caveat': 'selection data choose epoch; final is independent of this choice.'})
    run['status'] = 'passed'
    run['exit_code'] = 0
    save_json(run_path, run)


if __name__ == '__main__':
    main()
