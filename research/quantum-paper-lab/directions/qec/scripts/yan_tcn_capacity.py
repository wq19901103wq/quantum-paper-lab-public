"""Measure online FP32 training throughput for the two TCNs in Yan et al., Table 19."""
import argparse
import math
import platform
import subprocess
import sys
import time
from importlib.metadata import version
from pathlib import Path

import torch

from run_author_neural import make_model, save_json


def contiguous_bn_input(module, inputs):
    return (inputs[0].contiguous(),)


def contiguous_bn_gradient(module, inputs, output):
    output.register_hook(lambda grad: grad.contiguous())


def saved_forward_bytes(model, x, y):
    """Count distinct tensor storage kept by autograd through one forward pass."""
    storage_sizes = {}

    def pack(tensor):
        storage = tensor.untyped_storage()
        storage_sizes[storage.data_ptr()] = storage.nbytes()
        return tensor.detach()

    with torch.autograd.graph.saved_tensors_hooks(pack, lambda tensor: tensor):
        loss = torch.nn.functional.binary_cross_entropy_with_logits(model(x), y)
    return sum(storage_sizes.values())


def measure(author, device, distance, batch, warmup, updates):
    """Time complete AdamW updates including two fresh Stim batches per update."""
    torch.manual_seed(17)
    ratio = .5 if distance == 5 else 1.
    circuit = author.make_surface_code_circuit(distance, distance, .005)
    sampler = circuit.compile_detector_sampler(seed=20261211)
    model = make_model(author, 'tcn', circuit, None, distance, distance, ratio).to(device).train()
    if device == 'mps':
        # Metal's native batch-norm backward rejects some strided tensors.
        for module in model.modules():
            if isinstance(module, (torch.nn.BatchNorm2d, torch.nn.BatchNorm1d)):
                module.register_forward_pre_hook(contiguous_bn_input)
                module.register_forward_hook(contiguous_bn_gradient)
    optimizer = torch.optim.AdamW(model.parameters(), lr=5e-4, weight_decay=.001)
    times = []
    for step in range(warmup + updates):
        if device == 'mps':
            torch.mps.synchronize()
        started = time.perf_counter()
        optimizer.zero_grad(set_to_none=True)
        losses = []
        for _ in range(2):
            events, flips = sampler.sample(batch, separate_observables=True)
            x, y = (torch.from_numpy(arr).to(device=device, dtype=torch.float32)
                    for arr in (events, flips))
            loss = torch.nn.functional.binary_cross_entropy_with_logits(model(x), y)
            (loss / 2).backward()
            losses.append(loss.detach())
        grad_norm = torch.nn.utils.clip_grad_norm_(model.parameters(), 1.)
        optimizer.step()
        if device == 'mps':
            torch.mps.synchronize()
        elapsed = time.perf_counter() - started
        if not all(math.isfinite(v.item()) for v in [grad_norm, *losses]):
            raise ValueError('Non-finite loss or gradient norm')
        times.append(elapsed)
    shots = batch * 2 * updates
    return dict(distance=distance, ratio=ratio, batch=batch, model=model.get_arch_info(),
                parameters=sum(p.numel() for p in model.parameters()),
                warmup_seconds=times[:warmup], measured_seconds=times[warmup:],
                shots=shots, shots_per_second=shots / sum(times[warmup:]),
                backward_saved_storage_bytes=saved_forward_bytes(model, x, y))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True, help='New JSON file')
    parser.add_argument('--device', choices=['cpu', 'mps'], required=True)
    parser.add_argument('--case', nargs=2, type=int, action='append', required=True,
                        metavar=('DISTANCE', 'BATCH'))
    parser.add_argument('--threads', type=int, default=6)
    parser.add_argument('--warmup', type=int, default=2)
    parser.add_argument('--updates', type=int, default=6)
    args = parser.parse_args()
    if args.output.exists() or min(args.warmup, args.updates, args.threads) < 1:
        parser.error('Use a new output file and positive step/thread counts.')
    if any(d not in (5, 7) or batch < 1 for d, batch in args.case):
        parser.error('Use d=5 or d=7 and a positive batch.')
    torch.set_num_threads(args.threads)
    torch.set_num_interop_threads(1)
    if args.device == 'mps' and not torch.backends.mps.is_available():
        parser.error('Metal is unavailable in this process')
    sys.path.insert(0, str(args.source.resolve()))
    import qec_decoder as author

    if Path(author.__file__).resolve().parent != args.source.resolve() / 'qec_decoder':
        raise ValueError('Wrong author checkout')
    run = dict(device=args.device, command=sys.argv, threads=args.threads, platform=platform.platform(),
               bn_contiguous_layout=(args.device == 'mps'),
               versions={p: version(p) for p in ('torch', 'stim', 'numpy', 'brevitas')},
               source_commit=subprocess.check_output(['git', '-C', args.source, 'rev-parse', 'HEAD'],
                                                     text=True).strip(), results=[])
    args.output.parent.mkdir(parents=True, exist_ok=True)
    for distance, batch in args.case:
        row = measure(author, args.device, distance, batch, args.warmup, args.updates)
        run['results'].append(row)
        save_json(args.output, run)
        print(f'{args.device} d={distance} batch={batch}: {row["shots_per_second"]:.1f} shots/s',
              flush=True)


if __name__ == '__main__':
    main()
