"""Continuous Rx gateset from Phys. Rev. Applied 26, 034070, Appendix A.

The published loss is 2*(1-F) for the UNSQUARED signed trace fidelity F.
Train on theta in [0,pi], detuning in [-.4,.4]; preserve initialization
search, final weights, random state and intermediate losses. Fixed midpoint
training follows the option in Appendix E; dopri5 evaluation uses the
continuous network, with no interpolation of saved pulse samples.
"""
import argparse
import hashlib
import json
import math
import platform
import resource
import sys
import time
from pathlib import Path

import numpy as np
import torch
from torch import nn
import torchdiffeq

from robust_gate import product, save_json


class Gateset(nn.Module):
    """Three width-20 tanh hidden layers; depth convention is a local choice."""
    def __init__(self):
        super().__init__()
        self.net = nn.Sequential(nn.Linear(2, 20), nn.Tanh(), nn.Linear(20, 20),
                                 nn.Tanh(), nn.Linear(20, 20), nn.Tanh(), nn.Linear(20, 2))
        for layer in self.net:
            if isinstance(layer, nn.Linear):
                nn.init.normal_(layer.weight, 0., 1.)  # Published weight distribution.
                nn.init.zeros_(layer.bias)  # Bias initialization is not published.

    def forward(self, theta, t):
        theta, t = torch.broadcast_tensors(theta, t)
        output = self.net(torch.stack((theta, t), -1))
        return 3 * output[..., 0].tanh(), output[..., 1]


def propagate(model, theta, delta, steps=128):
    """Chronological SU(2) exponentials. None is a rectangular Rx(theta)."""
    dt = 2 * math.pi / steps
    t = (torch.arange(steps, dtype=theta.dtype, device=theta.device)+.5)*dt-math.pi
    if model is None:
        amp = theta[:, None].expand(-1, steps)/(2*math.pi)
        phase = torch.zeros_like(amp)
    else:
        amp, phase = model(theta[:, None], t[None, :])
    angle = phase + delta[:, None]*t
    s = torch.sin(amp*dt/2)
    q = torch.stack((torch.cos(amp*dt/2), s*angle.cos(), s*angle.sin(), torch.zeros_like(s)), -1)
    while q.shape[1] > 1:
        paired = product(q[:, 1:q.shape[1]//2*2:2], q[:, 0:q.shape[1]//2*2:2])
        q = torch.cat((paired, q[:, -1:]), 1) if q.shape[1] % 2 else paired
    return q[:, 0]


def adaptive(model, theta, delta, rtol=1e-9, atol=1e-11):
    """dopri5 integrates dU/dt=-iHU using the same real SU(2) coordinates."""
    def rhs(t, c):
        amp, phase = model(theta, t) if model is not None else (theta/(2*math.pi), torch.zeros_like(theta))
        angle = phase + delta*t
        h = torch.stack((torch.zeros_like(theta), amp*angle.cos()/2,
                         amp*angle.sin()/2, torch.zeros_like(theta)), -1)
        return product(h, c)
    initial = torch.zeros((len(theta), 4), dtype=theta.dtype, device=theta.device)
    initial[:, 0] = 1
    times = torch.tensor([-math.pi, math.pi], dtype=theta.dtype, device=theta.device)
    return torchdiffeq.odeint(rhs, initial, times, rtol=rtol, atol=atol, method='dopri5')[-1]


def target(theta):
    return torch.stack((torch.cos(theta/2), torch.sin(theta/2), torch.zeros_like(theta), torch.zeros_like(theta)), -1)


def loss(c, theta):
    return ((c-target(theta))**2).sum(-1)


def samples(n):
    return torch.rand(n)*math.pi, torch.rand(n)*.8-.4


def evaluate(model, output, training_segments=128):
    """Fixed grid independent of training samples; compare both numerical solvers."""
    theta_grid, delta_grid = torch.linspace(0, math.pi, 61), torch.linspace(-.4, .4, 81)
    theta, delta = [x.flatten() for x in torch.meshgrid(theta_grid, delta_grid, indexing='ij')]
    arrays = {'theta': theta.numpy(), 'delta': delta.numpy()}
    rows = {}
    with torch.no_grad():
        for name, pulse in [('neural', model), ('rectangular', None)]:
            coeff, trained, medium, fine = [], [], [], []
            for t, d in zip(theta.split(128), delta.split(128)):
                coeff.append(adaptive(pulse, t, d))
                trained.append(propagate(pulse, t, d, training_segments))
                medium.append(propagate(pulse, t, d, 512))
                fine.append(propagate(pulse, t, d, 1024))
            c, ctrain, c512, c1024 = map(torch.cat, (coeff, trained, medium, fine))
            infidelity = 1-(c*target(theta)).sum(-1)
            training_infidelity = 1-(ctrain*target(theta)).sum(-1)
            arrays[name+'_coefficients'] = c.numpy()
            arrays[name+'_trace_infidelity'] = infidelity.numpy()
            rows[name] = {'mean_trace_infidelity': infidelity.mean().item(),
                          'max_trace_infidelity': infidelity.max().item(),
                          'min_trace_infidelity': infidelity.min().item(),
                          'mean_published_loss': loss(c, theta).mean().item(),
                          'mean_training_discretization_infidelity': training_infidelity.mean().item(),
                          'max_infidelity_error_training_vs_dopri5': (training_infidelity-infidelity).abs().max().item(),
                          'max_norm_error': ((c*c).sum(-1)-1).abs().max().item(),
                          'max_coefficient_error_512_vs_dopri5': (c512-c).abs().max().item(),
                          'max_coefficient_error_1024_vs_dopri5': (c1024-c).abs().max().item()}
        t = torch.linspace(-math.pi, math.pi, 1025)
        # Appendix A presentation: sin^2(theta/2) spaced linearly.
        shown = 2*torch.asin(torch.linspace(0, 1, 11).sqrt())
        amp, phase = model(shown[:, None], t[None, :])
        arrays.update(pulse_time=t.numpy(), pulse_theta=shown.numpy(),
                      pulse_amplitude=amp.numpy(), pulse_phase=phase.numpy())
    np.savez_compressed(output/'curves.npz', **arrays)
    return {'grid': {'theta_count': 61, 'delta_count': 81, 'uniform_in': ['theta', 'delta']},
            'records': rows, 'reference_mean_infidelity_approx': 1e-5,
            'reference_sampling_not_published': True,
            'evaluation_solver': 'torchdiffeq dopri5, rtol=1e-9, atol=1e-11',
            'paper_reproduced': False}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output', type=Path, required=True)
    ap.add_argument('--iterations', type=int, default=10000)
    ap.add_argument('--batch', type=int, default=1000)
    ap.add_argument('--segments', type=int, default=128)
    ap.add_argument('--initial-candidates', type=int, default=100)
    ap.add_argument('--lr', type=float, default=.001)
    ap.add_argument('--seed', type=int, default=20261102)
    ap.add_argument('--threads', type=int, default=1)
    ap.add_argument('--resume', action='store_true')
    ap.add_argument('--skip-evaluation', action='store_true', help='For timing pilot only.')
    a = ap.parse_args()
    torch.set_num_threads(a.threads)
    torch.set_default_dtype(torch.float64)
    torch.manual_seed(a.seed)
    cfg = {k: v for k, v in vars(a).items() if k not in ('output', 'resume')}
    digest = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    start = time.perf_counter()
    completed, previous_seconds = 0, 0.
    if a.resume:
        run = json.loads((a.output/'run.json').read_text())
        if run['config'] != cfg or run['script_sha256'] != digest:
            raise ValueError('Resume requires the identical configuration and script.')
        if run['status'] == 'passed':
            print('Already completed; existing results retained.'); return
        saved = torch.load(a.output/'checkpoint.pt', weights_only=False)
        model = Gateset()
        model.load_state_dict(saved['model'])
        optimizer = torch.optim.Adam(model.parameters(), lr=a.lr)
        optimizer.load_state_dict(saved['optimizer'])
        torch.set_rng_state(saved['rng'])
        completed, previous_seconds = saved['iteration'], saved['elapsed_seconds']
    else:
        a.output.mkdir(parents=True, exist_ok=False)
        run = {'status': 'running', 'paper': 'doi:10.1103/4zzl-qbsf, Appendix A',
               'paper_reproduced': False, 'config': cfg, 'script_sha256': digest,
               'command': [sys.executable, *sys.argv],
               'versions': {'python': platform.python_version(), 'torch': torch.__version__, 'torchdiffeq': torchdiffeq.__version__},
               'selection': 'lowest initial loss on a common sampled batch; final training iteration',
               'scope': 'closed two-level continuous Rx gateset',
               'local_choices': ['three hidden layers', 'zero biases', 'uniform independent theta/delta sampling',
                                 'fixed-step training (Appendix E option)', 'learning rate and seed',
                                 'fixed evaluation grid and dopri5 tolerances']}
        save_json(a.output/'run.json', run)
        theta, delta = samples(a.batch)
        initial_losses, best_loss, best_weights = [], float('inf'), None
        with torch.no_grad():
            for index in range(a.initial_candidates):
                candidate = Gateset()
                value = loss(propagate(candidate, theta, delta, a.segments), theta).mean().item()
                initial_losses.append(value)
                if value < best_loss:
                    best_loss = value
                    best_weights = {k: v.clone() for k,v in candidate.state_dict().items()}
                if (index+1) % 20 == 0:
                    print(json.dumps({'initial_candidates': index+1, 'best_loss': best_loss}), flush=True)
        model = Gateset()
        model.load_state_dict(best_weights)
        save_json(a.output/'initialization.json', {'losses': initial_losses,
                  'selected_index': int(np.argmin(initial_losses)), 'seconds': time.perf_counter()-start})
        optimizer = torch.optim.Adam(model.parameters(), lr=a.lr)
    def checkpoint(iteration):
        temporary = a.output/'checkpoint.tmp'
        torch.save({'model': model.state_dict(), 'optimizer': optimizer.state_dict(),
                    'rng': torch.get_rng_state(), 'iteration': iteration,
                    'elapsed_seconds': previous_seconds+time.perf_counter()-start}, temporary)
        temporary.replace(a.output/'checkpoint.pt')
    if not a.resume:
        checkpoint(0)
    with (a.output/'training.jsonl').open('a') as log:
        for iteration in range(completed+1, a.iterations+1):
            theta, delta = samples(a.batch)
            value = loss(propagate(model, theta, delta, a.segments), theta).mean()
            optimizer.zero_grad(set_to_none=True)
            value.backward()
            optimizer.step()
            if iteration == 1 or iteration % 100 == 0 or iteration == a.iterations:
                row = {'iteration': iteration, 'mean_loss': value.item(),
                       'mean_training_infidelity': value.item()/2,
                       'elapsed_seconds': previous_seconds+time.perf_counter()-start}
                print(json.dumps(row), flush=True)
                log.write(json.dumps(row)+'\n'); log.flush()
                save_json(a.output/'progress.json', row)
                checkpoint(iteration)
    run['training_seconds_including_search'] = previous_seconds+time.perf_counter()-start
    if not a.skip_evaluation:
        metrics = evaluate(model, a.output, a.segments)
        save_json(a.output/'metrics.json', metrics)
        print(json.dumps(metrics), flush=True)
    run.update(status='passed', wall_seconds=previous_seconds+time.perf_counter()-start,
               peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*(1 if platform.system()=='Darwin' else 1024))
    save_json(a.output/'run.json', run)


if __name__ == '__main__':
    main()
