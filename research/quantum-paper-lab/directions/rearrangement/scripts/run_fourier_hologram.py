"""Train AAAI Fourier U-Net/standard U-Net and compare shared targets with WGS.

Paper budgets are defaults; image size and architecture are local choices.
Checkpoint selection is the final epoch, never the test set. --resume restores
optimizer, epoch and permutation RNG; existing final results are never replaced.
"""
import argparse
import hashlib
import json
import platform
import resource
import statistics
import sys
import time
from pathlib import Path

import numpy as np
import torch

from fourier_hologram import (PhaseUNet, farfield_intensity, npcc_loss,
                             optical_metrics, static_targets)


def dump(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n')


def fit(name, model, train, args, config):
    path = args.output / f'{name}.pt'
    optimizer = torch.optim.Adam(model.parameters(), lr=1e-4, betas=(.9, .999))
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(
        optimizer, T_max=args.epochs, eta_min=1e-7)
    generator = torch.Generator().manual_seed(args.seed + 1)
    history, first, accumulated = [], 0, 0.
    if path.exists():
        if not args.resume:
            raise FileExistsError(path)
        checkpoint = torch.load(path, weights_only=False, map_location='cpu')
        if checkpoint['config'] != config:
            raise ValueError('Resume configuration differs from checkpoint')
        model.load_state_dict(checkpoint['model'])
        optimizer.load_state_dict(checkpoint['optimizer'])
        scheduler.load_state_dict(checkpoint['scheduler'])
        generator.set_state(checkpoint['permutation_rng'])
        torch.set_rng_state(checkpoint['torch_rng'])
        first, history, accumulated = (checkpoint['epoch'], checkpoint['history'],
                                        checkpoint['training_seconds'])
    started = time.perf_counter()
    for epoch in range(first, args.epochs):
        order = torch.randperm(len(train), generator=generator)
        total = 0.
        model.train()
        for start in range(0, len(train), args.batch):
            x = train[order[start:start + args.batch]]
            optimizer.zero_grad(set_to_none=True)
            loss = npcc_loss(farfield_intensity(model(x)), x)
            if not torch.isfinite(loss):
                raise FloatingPointError(f'Nonfinite loss: {name}, epoch {epoch + 1}')
            loss.backward()
            optimizer.step()
            total += float(loss.detach()) * len(x)
        history.append(dict(epoch=epoch + 1, mean_minibatch_loss=total / len(train),
                            learning_rate=optimizer.param_groups[0]['lr']))
        scheduler.step()
        if epoch == 0 or (epoch + 1) % 5 == 0 or epoch + 1 == args.epochs:
            seconds = accumulated + time.perf_counter() - started
            print(json.dumps(dict(method=name, training_seconds=seconds, **history[-1])), flush=True)
            checkpoint = dict(config=config, model=model.state_dict(),
                              optimizer=optimizer.state_dict(), scheduler=scheduler.state_dict(),
                              epoch=epoch + 1, history=history, training_seconds=seconds,
                              permutation_rng=generator.get_state(), torch_rng=torch.get_rng_state())
            temporary = path.with_suffix('.tmp')
            torch.save(checkpoint, temporary)
            temporary.replace(path)
            dump(args.output / f'{name}-progress.json', history)
    return history, accumulated + time.perf_counter() - started


def evaluate(model, test):
    model.eval()
    records, phases, latency, roundtrip_latency = [], [], [], []
    with torch.no_grad():
        model(test[:1])
        for i, x in enumerate(test.split(1)):
            begin = time.perf_counter()
            phase = model(x)
            latency.append(time.perf_counter() - begin)
            # Paper timing comparison to Lin's CNN includes an extra FFT/IFFT.
            begin = time.perf_counter()
            torch.fft.ifft2(torch.fft.fft2(torch.exp(1j * phase)))
            roundtrip_latency.append(time.perf_counter() - begin)
            intensity = farfield_intensity(phase)
            records.append(dict(index=i, npcc=float(npcc_loss(intensity, x)),
                                **optical_metrics(intensity[0, 0].numpy(), x[0, 0].numpy())))
            phases.append(phase[0, 0].numpy())
    return dict(records=records, median_batch1_seconds=statistics.median(latency),
                median_extra_fft_ifft_seconds=statistics.median(roundtrip_latency),
                times_seconds=latency, extra_fft_ifft_seconds=roundtrip_latency), np.array(phases)


def wgs_baseline(test, iterations, seed):
    from slmsuite.holography.algorithms import Hologram
    records, latency = [], []
    for i, target in enumerate(test.numpy()[:, 0]):
        phase = np.random.default_rng(seed + i).uniform(-np.pi, np.pi, target.shape).astype(np.float32)
        started = time.perf_counter()
        solver = Hologram(np.sqrt(target), phase=phase)
        solver.optimize(method='WGS-Leonardo', maxiter=iterations,
                        feedback_exponent=.8, verbose=False)
        result = solver.get_phase().copy()
        latency.append(time.perf_counter() - started)
        intensity = farfield_intensity(torch.from_numpy(result)[None, None])
        records.append(dict(index=i, npcc=float(npcc_loss(intensity, test[i:i+1])),
                            **optical_metrics(intensity[0, 0].numpy(), target)))
    return dict(records=records, median_batch1_seconds=statistics.median(latency),
                times_seconds=latency)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--image', type=int, default=128)
    p.add_argument('--spots', type=int, default=100, choices=[100, 400, 900])
    p.add_argument('--samples', type=int, default=3000)
    p.add_argument('--epochs', type=int, default=200)
    p.add_argument('--batch', type=int, default=2)
    p.add_argument('--width', type=int, default=8)
    p.add_argument('--depth', type=int, default=2)
    p.add_argument('--modes', type=int, default=4)
    p.add_argument('--threads', type=int, default=1)
    p.add_argument('--seed', type=int, default=20261102)
    p.add_argument('--resume', action='store_true')
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    if args.samples < 10 or args.epochs < 1 or args.batch < 1:
        p.error('Need >=10 samples and positive epochs/batch')
    if args.depth < 1 or args.image % (2**args.depth):
        p.error('Image side must be divisible by 2**depth')
    if args.output.exists() and (not args.resume or (args.output / 'metrics.json').exists()):
        p.error('Choose a new output directory, or --resume an unfinished run')
    args.output.mkdir(parents=True, exist_ok=True)
    config = {k: v for k, v in vars(args).items() if k not in ('resume', 'output')}
    if (args.output / 'config.json').exists():
        if json.loads((args.output / 'config.json').read_text()) != config:
            p.error('Resume config differs')
    else:
        dump(args.output / 'config.json', config)
    torch.set_num_threads(args.threads)
    started = time.perf_counter()
    data_path = args.output / 'targets.npz'
    if data_path.exists():
        with np.load(data_path) as saved:
            targets = saved['targets']
    else:
        targets = static_targets(args.samples, args.image, args.spots, args.seed)
        np.savez_compressed(data_path, targets=targets)
    split = int(.9 * args.samples)
    train, test = torch.from_numpy(targets[:split]), torch.from_numpy(targets[split:])
    methods = {}
    # WGS first: persist independent baselines before the longer training.
    for iterations in (2, 30):
        name = f'wgs{iterations}'
        result_path = args.output / f'{name}.json'
        methods[name] = (json.loads(result_path.read_text()) if result_path.exists()
                         else wgs_baseline(test, iterations, args.seed + 100000))
        dump(result_path, methods[name])
        print(json.dumps(dict(method=name, median_batch1_seconds=methods[name]['median_batch1_seconds'],
                              first_test_record=methods[name]['records'][0])), flush=True)
    for name, fourier in (('fourier_unet', True), ('unet', False)):
        torch.manual_seed(args.seed)
        model = PhaseUNet(args.width, args.depth, args.modes, fourier)
        history, training_seconds = fit(name, model, train, args, config)
        result, phases = evaluate(model, test)
        result.update(training_seconds=training_seconds, history=history,
                      parameters=sum(p.numel() for p in model.parameters()))
        methods[name] = result
        dump(args.output / f'{name}.json', result)
        np.savez_compressed(args.output / f'{name}-phases.npz', phase=phases)
    summary = {name: {key: float(np.mean([r[key] for r in result['records']]))
                      for key in ('npcc', 'efficiency', 'uniformity', 'percent_std')}
               for name, result in methods.items()}
    result = dict(paper='https://doi.org/10.1609/aaai.v40i32.39967', paper_reproduced=False,
                  scope='Local reconstruction of Eqs.3–4, static targets, shared U-Net ablation and WGS',
                  config=config, train_samples=split, test_samples=len(test),
                  dataset_sha256=hashlib.sha256(targets.tobytes()).hexdigest(),
                  summary=summary, methods=methods,
                  selection='Final epoch, fixed first 90% train / last 10% test, no test selection',
                  paper_table2={'unet': {'100': [7.46,96.19,3.03], '400': [7.16,85.59,13.19], '900': [9.76,88.11,7.60]},
                                'fourier_unet': {'100': [9.40,96.78,2.76], '400': [8.21,87.48,8.21], '900': [12.44,89.66,6.08]},
                                'columns': ['efficiency_percent', 'uniformity_percent', 'percent_std']},
                  elapsed_this_invocation_seconds=time.perf_counter()-started,
                  peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss *
                      (1 if sys.platform == 'darwin' else 1024),
                  environment=dict(python=platform.python_version(), torch=torch.__version__,
                                   numpy=np.__version__, slmsuite=__import__('slmsuite').__version__),
                  limitations=['No author code/data; grid, binary spot profile, sampling, seed, widths, depth, ReLU and modes are local choices.',
                               'Paper static budget 3000 samples, 90/10 split, 200 epochs, Adam batch2 lr1e-4 cosine to1e-7; actual budget in config.',
                               'Paper does not specify checkpoint selection; final epoch is a local rule.',
                               'WGS uses public slmsuite Leonardo exponent0.8, not confirmed author variant; 2/30 iterations as paper.',
                               'Static only; dynamic paths, supervised CNN comparison and 400/900 conditions require separate runs.',
                               'Single-pixel trap sampling of ideal uniform-illumination scalar FFT; paper pixel resolution/spot profile unspecified.',
                               'CPU batch1 timing with other concurrent jobs is not RTX4090 timing.'])
    dump(args.output / 'metrics.json', result)
    dump(args.output / 'run.json', dict(status='passed', exit_code=0,
                                      command=[sys.executable, *sys.argv], scope=result['scope'],
                                      paper_reproduced=False))
    print(json.dumps(dict(summary=summary, elapsed_seconds=result['elapsed_this_invocation_seconds'])), flush=True)


if __name__ == '__main__':
    main()
