"""Bounded AlphaQubit architecture diagnostic on public Pauli+ records.

This is from-scratch training, not the paper's SI1000 pretraining followed by
Pauli+ finetuning. Use full scaling dimensions; select EMA by development BCE.
Test data are opened only after training and selection. Checkpoints include
optimizer, EMA, minibatch permutation and RNG state, allowing exact resumption.
"""
import argparse
from copy import deepcopy
from dataclasses import asdict
import hashlib
import json
import math
from pathlib import Path
import platform
import resource
import sys
import time

import numpy as np
import torch
from torch.nn import functional as F

from alphaqubit_data import load_inputs
from alphaqubit_model import AlphaQubit, ScalingConfig
from vendor.lion_pytorch import Lion


def save_json(path, value):
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(value, indent=2, allow_nan=False) + '\n')
    temporary.replace(path)


def save_checkpoint(path, value):
    temporary = path.with_suffix('.tmp')
    torch.save(value, temporary)
    temporary.replace(path)


def tensors(path):
    bulk, final, labels, mask, meta = load_inputs(path)
    return (torch.from_numpy(bulk), torch.from_numpy(final),
            torch.from_numpy(labels).float(), torch.from_numpy(mask)), meta


def training_loss(model, data, indices):
    bulk, final, labels, mask = data
    bulk, final, labels = bulk[indices], final[indices], labels[indices]
    state = model.initial_state(final)
    auxiliary = []
    for t, features in enumerate(bulk.unbind(1)):
        state = model.step(state, features)
        if t + 1 < bulk.shape[1]:
            # Public inputs are soft. Paper auxiliary targets are binary.
            # Exclude terminal readout: off-basis terminal targets do not exist.
            target = (bulk[:, t+1, :, 0] > .5).float()
            auxiliary.append(F.binary_cross_entropy_with_logits(
                model.next_stabilizer(state).squeeze(-1), target))
    main = F.binary_cross_entropy_with_logits(model.finish(state, final, mask), labels)
    aux = torch.stack(auxiliary).mean()
    return main + .01 * aux, main, aux


def error_metrics(errors, count, rounds):
    q = errors / count
    z2 = 1.959963984540054 ** 2
    center = (q + z2 / (2*count)) / (1 + z2/count)
    half = math.sqrt(z2*q*(1-q)/count + z2*z2/(4*count*count)) / (1+z2/count)
    def lepr(p):
        return (1 - (1-2*p)**(1/rounds)) / 2 if p <= .5 else None
    return {'errors': errors, 'shots': count, 'shot_error_rate': q,
            'shot_error_wilson95': [center-half, center+half],
            'logical_error_per_round': lepr(q),
            'lepr_wilson95_transformed': [lepr(center-half), lepr(center+half)]}


@torch.no_grad()
def evaluate(model, data, batch_size):
    model.eval()
    bulk, final, labels, mask = data
    outputs = []
    for start in range(0, len(bulk), batch_size):
        stop = start + batch_size
        outputs.append(model(bulk[start:stop], final[start:stop], mask))
    logits = torch.cat(outputs)
    errors = int(((logits[:, 0] > 0) != labels[:, 0].bool()).sum())
    result = error_metrics(errors, len(bulk), bulk.shape[1])
    result['bce_all_logical_lines'] = float(F.binary_cross_entropy_with_logits(logits, labels))
    result['positive_prediction_fraction'] = float((logits[:, 0] > 0).float().mean())
    return result, logits.numpy()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--train', type=Path, required=True)
    p.add_argument('--dev', type=Path, required=True)
    p.add_argument('--test', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--updates', type=int, default=1024)
    p.add_argument('--batch-size', type=int, default=8)
    p.add_argument('--lr', type=float, default=1e-4)
    p.add_argument('--seed', type=int, default=20261102)
    p.add_argument('--threads', type=int, default=1)
    p.add_argument('--resume', action='store_true')
    args = p.parse_args()
    if args.updates < 1 or args.batch_size < 1:
        p.error('Positive updates and batch size required.')
    torch.set_num_threads(args.threads)
    torch.manual_seed(args.seed)
    torch.use_deterministic_algorithms(True)
    train, meta = tensors(args.train)
    dev, dev_meta = tensors(args.dev)
    for key in ('distance', 'rounds', 'feature_order', 'coordinates_yx',
                'final_defined', 'logical_axis', 'logical_line_order'):
        if meta[key] != dev_meta[key]:
            raise ValueError(f'Train/development conventions differ: {key}')
    # Physical files must be distinct; downloaded manifests retain author split.
    if len({x.resolve() for x in (args.train, args.dev, args.test)}) != 3:
        raise ValueError('Train, development and test paths must be distinct.')
    cfg = ScalingConfig(input_features=4)
    model = AlphaQubit(meta['distance'], meta['coordinates_yx'], meta['logical_axis'], cfg)
    ema = deepcopy(model).eval().requires_grad_(False)
    decay, no_decay = [], []
    for name, param in model.named_parameters():
        (no_decay if name.endswith('bias') else decay).append(param)
    optimizer = Lion([{'params': decay, 'weight_decay': 1e-7},
                      {'params': no_decay, 'weight_decay': 0}],
                     lr=args.lr, betas=(.9, .95))
    config = {k: str(v.resolve()) if isinstance(v, Path) else v
              for k, v in vars(args).items() if k != 'resume'}
    start_step, best_bce, best_step, prior_seconds = 0, math.inf, 0, 0.
    order, cursor = None, len(train[0])
    checkpoint_path = args.output / 'checkpoint.pt'
    if args.resume:
        ckpt = torch.load(checkpoint_path, map_location='cpu', weights_only=False)
        if ckpt['config'] != config:
            raise ValueError('Resume configuration differs from checkpoint.')
        model.load_state_dict(ckpt['model'])
        ema.load_state_dict(ckpt['ema'])
        optimizer.load_state_dict(ckpt['optimizer'])
        torch.set_rng_state(ckpt['rng'])
        start_step, best_bce, best_step = ckpt['step'], ckpt['best_bce'], ckpt['best_step']
        order, cursor, prior_seconds = ckpt['order'], ckpt['cursor'], ckpt['elapsed_seconds']
        if (args.output / 'metrics.json').exists():
            raise FileExistsError('Completed result retained; do not rerun the test.')
    else:
        args.output.mkdir(parents=True, exist_ok=False)
    started = time.perf_counter()
    run = {'status': 'running', 'paper_reproduced': False,
           'command': [sys.executable, *sys.argv],
           'scope': 'From-scratch full-size architecture diagnostic; not paper pretraining/finetuning.',
           'config': config, 'architecture': asdict(cfg),
           'parameters': sum(p.numel() for p in model.parameters()),
           'torch': torch.__version__, 'python': sys.version, 'platform': platform.platform(),
           'train': meta, 'development': dev_meta,
           'sources': ['https://www.nature.com/articles/s41586-024-08148-8',
                       'https://storage.googleapis.com/gdm-qec/README'],
           'selection': 'Lowest development BCE across all d logical labels, EMA update rate .01; test uses original label 0.',
           'auxiliary': 'Binary threshold .5 of next bulk stabilizer measurement; final termination excluded; weight .01.',
           'differences': ['No SI1000 pretraining or author weights.',
              'Small fixed shard prefixes, not randomized paper subsets; one seed.',
              'Local batch, LR, warmup100, zero-relative decay and EMA .01.',
              'Unspecified architecture details documented in ALPHAQUBIT_COMPARISON.md.',
              'No matched MWPM-Corr or analog baseline available. Zero predictor is diagnostic only.'],
           'input_sha256': {k: hashlib.sha256(path.read_bytes()).hexdigest()
                            for k, path in [('train', args.train), ('development', args.dev)]}}
    save_json(args.output / 'run.json', run)
    def checkpoint(step):
        save_checkpoint(checkpoint_path, {'config': config, 'step': step,
            'model': model.state_dict(), 'ema': ema.state_dict(),
            'optimizer': optimizer.state_dict(), 'rng': torch.get_rng_state(),
            'order': order, 'cursor': cursor, 'best_bce': best_bce, 'best_step': best_step,
            'elapsed_seconds': prior_seconds + time.perf_counter()-started})
    with (args.output / 'progress.jsonl').open('a') as log:
        def emit(record):
            record['elapsed_seconds'] = prior_seconds + time.perf_counter()-started
            line = json.dumps(record, allow_nan=False)
            print(line, flush=True)
            log.write(line + '\n')
            log.flush()
        if not args.resume:
            initial, _ = evaluate(ema, dev, args.batch_size)
            best_bce = initial['bce_all_logical_lines']
            save_checkpoint(args.output / 'selected.pt', ema.state_dict())
            emit({'step': 0, 'development': initial})
            checkpoint(0)
        for step in range(start_step + 1, args.updates + 1):
            if cursor >= len(train[0]):
                order, cursor = torch.randperm(len(train[0])), 0
            indices = order[cursor:cursor+args.batch_size]
            cursor += len(indices)
            warmup = min(1., step/100)
            progress = max(0., (step-100)/max(1, args.updates-100))
            lr = args.lr * warmup * (.1 + .9 * (1+math.cos(math.pi*progress))/2)
            for group in optimizer.param_groups:
                group['lr'] = lr
            model.train()
            optimizer.zero_grad(set_to_none=True)
            loss, main_loss, aux_loss = training_loss(model, train, indices)
            loss.backward()
            grad_norm = math.sqrt(sum(float(p.grad.square().sum()) for p in model.parameters()
                                      if p.grad is not None))
            if not math.isfinite(float(loss)) or not math.isfinite(grad_norm):
                raise FloatingPointError(f'Non-finite training at step {step}')
            optimizer.step()
            with torch.no_grad():
                for target, source in zip(ema.parameters(), model.parameters()):
                    target.lerp_(source, .01)
            if step % 32 == 0 or step == args.updates:
                emit({'step': step, 'main_bce': float(main_loss), 'next_stabilizer_bce': float(aux_loss),
                      'gradient_norm': grad_norm, 'lr': lr})
            if step % 256 == 0 or step == args.updates:
                scores, _ = evaluate(ema, dev, args.batch_size)
                if scores['bce_all_logical_lines'] < best_bce:
                    best_bce, best_step = scores['bce_all_logical_lines'], step
                    save_checkpoint(args.output / 'selected.pt', ema.state_dict())
                emit({'step': step, 'development': scores, 'selected_step': best_step})
            if step % 64 == 0 or step == args.updates:
                checkpoint(step)
    # Selection is complete. No test metric participates in tuning or stopping.
    ema.load_state_dict(torch.load(args.output / 'selected.pt', map_location='cpu', weights_only=True))
    test, test_meta = tensors(args.test)
    for key in ('distance', 'rounds', 'feature_order', 'coordinates_yx', 'final_defined',
                'logical_axis', 'logical_line_order'):
        if test_meta[key] != meta[key]:
            raise ValueError(f'Test conventions differ: {key}')
    test_result, logits = evaluate(ema, test, args.batch_size)
    zero = error_metrics(int(test[2][:, 0].sum()), len(test[0]), meta['rounds'])
    metrics = {'paper_reproduced': False, 'selected_step': best_step,
        'selected_development_bce': best_bce, 'test': test_result,
        'local_zero_predictor': zero, 'test_metadata': test_meta,
        'test_sha256': hashlib.sha256(args.test.read_bytes()).hexdigest(),
        'seconds': prior_seconds + time.perf_counter()-started,
        'max_rss_bytes': resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * (1 if sys.platform == 'darwin' else 1024)}
    np.savez_compressed(args.output / 'test-predictions.npz', logits=logits, labels=test[2].numpy())
    save_json(args.output / 'metrics.json', metrics)
    run.update(status='passed', completed_updates=args.updates, selected_step=best_step,
               seconds=metrics['seconds'])
    save_json(args.output / 'run.json', run)
    print(json.dumps(metrics, allow_nan=False), flush=True)


if __name__ == '__main__':
    main()
