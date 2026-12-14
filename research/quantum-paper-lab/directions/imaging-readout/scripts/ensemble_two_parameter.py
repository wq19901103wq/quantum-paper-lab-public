"""Run Anteneh et al. Fig. 10 from the project root: prepare, train, then test.

Use the pinned author's PyTorch ensemble. On CPU, skip numerically negligible
Gaussian tails in its normalized differentiable histogram. Build the native
kernel with a C compiler. Independent seeded members can train concurrently.
"""
import argparse
import ctypes
import json
import subprocess
import time
from pathlib import Path
from multiprocessing import get_context

import numpy as np
import torch
from torch import nn

from ensemble_author_inference import load_neural_classes, sha
from ensemble_rabi_shift import simulate, survival

DIRECTION = Path(__file__).resolve().parents[1]
RESULT = DIRECTION / 'results/ensemble-two-parameter-20261210'
SOURCE = Path('tmp/research-all/ensemble-source')
CACHE = Path('tmp/anteneh-2d')
LABELS = Path('tmp/research-all/ensemble-test/validation-deltas-2D-delta-omega-nsets-10000.npy')
LIBRARY = CACHE/'histogram.so'
KERNEL = Path(__file__).with_name('ensemble_gaussian_histogram.c')
SEED = 20261210


def save_json(path, values):
    tmp = path.with_suffix('.part')
    tmp.write_text(json.dumps(values, indent=2) + '\n')
    tmp.replace(path)


def generate_training(n, split):
    rng = np.random.default_rng([SEED, 10, split])
    labels = rng.uniform([0, .25], [3, 5], size=(n, 2))
    gaps = np.empty((n, 48), dtype='float32')
    max_error, crossings = 0., 0
    # Invert the exact no-click probability for each continuous parameter pair.
    for begin in range(0, n, 1000):
        batch = labels[begin:begin+1000]
        delta, omega = batch.T[:, :, None]
        z = (delta-.5j)/2
        k = np.sqrt(z*z+omega**2)
        a, b = (1+z/k)/2, (1-z/k)/2
        c = omega/(2*k)
        slow_sq, fast_sq = abs(a)**2+abs(c)**2, abs(b)**2+abs(c)**2
        cross = a*b.conj()-abs(c)**2
        def probability(t):
            phase = 2*k.real*t
            return (slow_sq*np.exp(2*(z-k).imag*t) + fast_sq*np.exp(2*(z+k).imag*t)
                    + 2*np.exp(-.5*t)*(cross.real*np.cos(phase)-cross.imag*np.sin(phase)))
        target = rng.uniform(size=(len(batch), 48))
        mean_wait = 2+(4*delta**2+1)/(4*omega**2)
        lo, hi = np.zeros_like(target), np.broadcast_to(8*mean_wait, target.shape).copy()
        while np.any(probability(hi) > target):
            hi = np.where(probability(hi) > target, 2*hi, hi)
        for _ in range(41):
            mid = (lo+hi)*.5
            keep = probability(mid) > target
            lo, hi = np.where(keep, mid, lo), np.where(keep, hi, mid)
        intervals = (lo+hi)*.5
        # Compare directly with complex amplitudes, independently of this real expansion.
        q = survival(intervals[0], omega[0,0], delta[0,0])
        max_error = max(max_error, float(np.max(abs(q-target[0]))))
        # Training generator carries the final state across windows and offsets
        # the first time stamp of each new segment by its last stored click.
        times = intervals.cumsum(axis=1)
        window = 1.2*48*mean_wait
        segments = (times/window).astype(int)
        assert not segments[:, 0].any() and np.diff(segments).max() <= 1
        offset = np.zeros(len(batch))
        for j in range(1, 48):
            idx = np.flatnonzero(segments[:, j] > segments[:, j-1])
            if len(idx):
                offset[idx] += times[idx, j-1]-segments[idx, j-1]*window[idx,0]
                intervals[idx,j] = offset[idx]+times[idx,j]-segments[idx,j]*window[idx,0]
                crossings += len(idx)
        gaps[begin:begin+len(batch)] = intervals
    assert max_error < 1e-8
    path = CACHE/f'split-{split}.npz'
    np.savez(path, gaps=gaps, labels=labels.astype('float32'))
    return dict(n=n, sha256=sha(path), max_inverse_probability_error=max_error,
                training_window_crossings=crossings)


def prepare():
    CACHE.mkdir(parents=True, exist_ok=True)
    RESULT.mkdir(parents=True, exist_ok=True)
    subprocess.run(['cc','-O3','-fPIC','-shared',str(KERNEL),'-o',str(LIBRARY)], check=True)
    info = {name:generate_training(n,i) for i,(name,n) in
            enumerate([('train',160000), ('validation',400)])}
    save_json(RESULT/'sample-generation.json', info)


def setup():
    torch.set_num_threads(1)
    load_neural_classes(SOURCE.resolve())
    from ml.models import DeepEnsemble, EnsembleComponent
    torch.manual_seed(42)
    return DeepEnsemble([EnsembleComponent(num_bins=300, init_sigma=.1,
                        hidden_dims=[128,64,32,16], output_dim=2) for _ in range(10)])


def load_kernel():
    func = ctypes.CDLL(str(LIBRARY.resolve())).histogram
    func.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int, ctypes.c_int,
                     ctypes.c_int, ctypes.c_float, ctypes.c_void_p, ctypes.c_void_p]
    func.restype = None
    return func


class Counts(torch.autograd.Function):
    @staticmethod
    def forward(ctx, x, centers, log_sigma, kernel):
        x = x.contiguous()
        counts = x.new_zeros(len(x), len(centers))
        deriv = torch.zeros_like(counts) if ctx.needs_input_grad[2] else None
        kernel(x.data_ptr(), centers.data_ptr(), len(x), x.shape[1], len(centers),
               log_sigma.exp().item(), counts.data_ptr(), deriv.data_ptr() if deriv is not None else None)
        ctx.save_for_backward(deriv)
        return counts

    @staticmethod
    def backward(ctx, grad):
        derivative, = ctx.saved_tensors
        return None, None, (grad*derivative).sum(), None


def histogram_forward(layer, kernel):
    def forward(x):
        counts = Counts.apply(x, layer.bin_centers, layer.log_sigma, kernel)
        return counts/(counts.sum(1, keepdim=True)+1e-8)
    return forward


def check_kernel(layer, gaps, kernel):
    probe = gaps[:25]
    coeff = torch.linspace(-1,1,300).expand_as(layer(probe))
    orig = layer(probe)
    grad, = torch.autograd.grad((orig*coeff).sum(), layer.log_sigma)
    fast = histogram_forward(layer,kernel)(probe)
    grad_fast, = torch.autograd.grad((fast*coeff).sum(), layer.log_sigma)
    errs = [float((orig-fast).detach().abs().max()), float(abs(grad-grad_fast))]
    assert errs[0] < 2e-6 and errs[1] < 3e-5, errs
    return errs


def split(idx):
    with np.load(CACHE/f'split-{idx}.npz') as data:
        return torch.from_numpy(data['gaps']), torch.from_numpy(data['labels'])


def train(idx):
    net = setup().models[idx]
    x, y = split(0)
    vx, vy = split(1)
    layer = net.hidden_layers[0]
    kernel = load_kernel()
    original = layer.forward
    checks = [check_kernel(layer,x,kernel)]
    layer.forward = histogram_forward(layer,kernel)
    optimizer = torch.optim.Adam(net.parameters(),lr=.001,betas=(.9,.999))
    loss_fn = nn.GaussianNLLLoss()
    # Match DataLoader's base seed + RandomSampler seed draws, including the
    # epoch-99 validation pass; members have no training-time dropout.
    shuffle_rng = torch.Generator().set_state(torch.get_rng_state())
    def loader_perm(n):
        torch.empty((),dtype=torch.int64).random_(generator=shuffle_rng)
        seed = torch.empty((),dtype=torch.int64).random_(generator=shuffle_rng).item()
        return torch.randperm(n,generator=torch.Generator().manual_seed(seed))
    for _ in range(idx*(100+1)*2):
        torch.empty((),dtype=torch.int64).random_(generator=shuffle_rng)
    ckpt = CACHE/f'member-{idx}.pt'
    final = RESULT/f'member-{idx:02}.pt'
    if final.exists() and (RESULT/f'member-{idx:02}.json').exists():
        return
    epoch0, losses, val = 0, [], None
    if ckpt.exists():
        s = torch.load(ckpt, weights_only=True)
        net.load_state_dict(s['model'])
        optimizer.load_state_dict(s['optimizer'])
        shuffle_rng.set_state(s['rng'])
        epoch0, losses, val = s['epoch'], s['losses'], s['val']
    start = time.monotonic()
    for epoch in range(epoch0+1,101):
        net.train()
        costs = []
        for batch in loader_perm(len(x)).split(1000):
            optimizer.zero_grad(set_to_none=True)
            out = net(x[batch])
            loss = loss_fn(out[:,:2], y[batch], out[:,2:])
            loss.backward()
            optimizer.step()
            costs.append(loss.detach())
        losses.append(torch.stack(costs).mean().item())
        if epoch == 99:
            perm = loader_perm(len(vx))
            net.eval()
            with torch.no_grad():
                out = net(vx[perm])
                val = float(((out[:,:2]-vy[perm]).square().mean()+1e-8).sqrt())
        if epoch % 10 == 0:
            tmp = ckpt.with_suffix('.part')
            torch.save(dict(model=net.state_dict(),optimizer=optimizer.state_dict(),rng=shuffle_rng.get_state(),
                            epoch=epoch,losses=losses,val=val), tmp)
            tmp.replace(ckpt)
            print(f'member {idx} epoch {epoch} NLL {losses[-1]:.5f} elapsed {time.monotonic()-start:.1f}s',flush=True)
    layer.forward = original
    checks.append(check_kernel(layer,vx,kernel))
    assert np.isfinite(losses).all() and np.isfinite(val)
    torch.save(net.state_dict(), final)
    save_json(RESULT/f'member-{idx:02}.json', dict(member=idx, epochs=100, updates=16000,
              nll_by_epoch=losses, epoch99_validation_rmse=val, final_sigma=float(layer.log_sigma.exp().detach()),
              kernel_count_and_gradient_max_errors=checks, weights_sha256=sha(final)))


def init_test():
    global test_net, test_labels, raw_forward
    test_net = setup().eval()
    test_labels = np.load(LABELS)
    assert np.array_equal(test_labels, np.stack(np.meshgrid(*(
        np.unique(test_labels[:, i]) for i in range(2)), indexing='ij'), -1).reshape(-1,2))
    kernel = load_kernel()
    raw_forward = []
    for i, member in enumerate(test_net.models):
        weight_file = RESULT/f'member-{i:02}.pt'
        info = json.loads((RESULT/f'member-{i:02}.json').read_text())
        assert info['updates'] == 16000 and sha(weight_file) == info['weights_sha256']
        member.load_state_dict(torch.load(weight_file,weights_only=True))
        hist = member.hidden_layers[0]
        raw_forward.append(hist.forward)
        hist.forward = histogram_forward(hist,kernel)


@torch.inference_mode()
def test_point(i):
    delta, omega = test_labels[i]
    gaps, restarts, inv_error, expm_error = simulate(omega,delta,np.random.default_rng([SEED,11,i]))
    x = torch.from_numpy(gaps)
    fast = torch.cat([test_net(batch)[0] for batch in x.split(1000)])
    probes = np.linspace(0,len(x)-1,12,dtype=int)
    means = []
    for member, author_forward in zip(test_net.models,raw_forward):
        hist = member.hidden_layers[0]
        optimized = hist.forward
        hist.forward = author_forward
        means.append(member(x[probes])[:,:2])
        hist.forward = optimized
    reference_error = float((fast[probes]-torch.stack(means).mean(0)).abs().max())
    assert reference_error < 1e-5, (i,reference_error)
    err = (fast.numpy().astype(float)-test_labels[i])**2
    rmse = np.sqrt(err.mean()+1e-8)
    se = err.mean(axis=1).std(ddof=1)/(2*rmse*np.sqrt(len(x)))
    assert np.isfinite(rmse) and np.isfinite(se)
    return [*test_labels[i], *err.mean(axis=0), rmse, se, restarts, inv_error, expm_error, reference_error]


def test_grid(workers):
    rows = []
    start = time.monotonic()
    with get_context('spawn').Pool(workers, initializer=init_test) as pool:
        for row in pool.imap(test_point,range(1600),chunksize=1):
            rows.append(row)
            if len(rows)%100 == 0:
                print(f'{len(rows)}/1600 conditions, {time.monotonic()-start:.1f}s',flush=True)
    result = np.array(rows)
    assert np.array_equal(result[:,:2],np.load(LABELS))
    np.savez_compressed(RESULT/'test-grid.npz', labels=result[:,:2], mse_delta=result[:,2],
              mse_omega=result[:,3], rmse=result[:,4], rmse_se=result[:,5],
              window_restarts=result[:,6].astype(int), inverse_error=result[:,7],
              expm_error=result[:,8], reference_error=result[:,9])
    save_json(RESULT/'test-timing.json',dict(seconds=time.monotonic()-start, workers=workers,
              parameter_pairs=1600, trajectories_per_pair=10000, waits_per_trajectory=48))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('stage', choices=['prepare','train','test'])
    p.add_argument('--workers', type=int,default=4)
    args=p.parse_args()
    if args.stage == 'prepare':
        prepare()
    elif args.stage == 'train':
        with get_context('spawn').Pool(args.workers) as pool:
            pool.map(train,range(10),chunksize=1)
    else:
        test_grid(args.workers)


if __name__ == '__main__':
    main()
