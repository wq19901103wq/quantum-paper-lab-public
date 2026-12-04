"""Appendix E2 two-level GRAPE/NN comparison (Phys. Rev. Applied 26, 034070).

One representative seed per smoothing weight, without the unspecified qutrit
refinement. This is not the paper's final 20-NN/50-GRAPE ensemble. IQ values
are dimensionless in Omega_2pi units; their initialization and Adam rate are
local choices because neither was located in the published description.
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

from robust_gate import product, propagate, quantities, save_json
from robust_gateset import Gateset, adaptive


class FixedPulse(Gateset):
    def forward(self, t):
        return super().forward(torch.full_like(t, math.pi/2), t)


class ContinuousAdapter:
    def __init__(self, pulse):
        self.pulse = pulse

    def __call__(self, theta, t):
        return self.pulse(torch.ones_like(theta)*t)


def reduce_time(q):
    """Balanced chronological product; arbitrary leading batch dimensions."""
    while q.shape[-2] > 1:
        n = q.shape[-2]//2*2
        paired = product(q[..., 1:n:2, :], q[..., 0:n:2, :])
        q = torch.cat((paired, q[..., -1:, :]), -2) if n != q.shape[-2] else paired
    return q[..., 0, :]


def grape_propagate(iq, delta):
    """Exact piecewise-IQ evolution in the same interaction frame as the NN.

    H_rot=(Ix+Qy-delta*z)/2, U=Rz(pi) prod(exp(-i H_rot dt)) Rz(pi).
    iq is [models, segments, 2]; delta is [batch]. Both endpoint rotations
    are essential: without them a zero drive would incorrectly implement Z.
    """
    dt = 2*math.pi/iq.shape[1]
    xy = iq[:, None].expand(-1, len(delta), -1, -1)
    z = -delta[None, :, None, None].expand(iq.shape[0], -1, iq.shape[1], 1)
    h = torch.cat((xy, z), -1)
    norm = torch.linalg.vector_norm(h, dim=-1)
    angle = norm*dt/2
    scale = dt/2*torch.sinc(angle/math.pi)
    q = reduce_time(torch.cat((angle.cos()[..., None], scale[..., None]*h), -1))
    zangle = delta*math.pi/2
    rz = torch.stack((zangle.cos(), torch.zeros_like(delta), torch.zeros_like(delta), zangle.sin()), -1)
    rz = rz[None].expand_as(q)
    return product(rz, product(q, rz))


def smoothness(iq):
    return (iq[:, 1:]-iq[:, :-1]).square().sum(dim=(1, 2))


def evaluate(iq, pulse, output, segments):
    delta = torch.linspace(-3, 3, 1201)
    inside = (delta >= -.8-1e-12) & (delta <= 1.1+1e-12)
    arrays = {'delta': delta.numpy(), 'delta_mhz_60ns': delta.numpy()/.06,
              'iq': iq.detach().numpy()}
    rows = {}
    with torch.no_grad():
        neural = torch.cat([adaptive(ContinuousAdapter(pulse), torch.full_like(d, math.pi/2), d)
                            for d in delta.split(128)])
        grape = torch.cat([grape_propagate(iq, d) for d in delta.split(128)], dim=1)
        rectangular = grape_propagate(torch.tensor([[[.25, 0.]]]), delta)[0]
        names = ['neural', 'rectangular', *[f'grape_s{s:g}' for s in (.01, .1, 1, 10, 100)]]
        for name, c in zip(names, [neural, rectangular, *grape]):
            arrays[name+'_coefficients'] = c.numpy()
            values = quantities(c)
            values['single_pulse_p1'] = c[:, 1:3].square().sum(-1)
            rows[name] = {}
            for metric, v in values.items():
                arrays[name+'_'+metric] = v.numpy()
                rows[name][metric] = {label: {'mean': values_.mean().item(),
                    'min': values_.min().item(), 'max': values_.max().item()}
                    for label, values_ in [('training_range', v[inside]), ('all_grid', v)]}
        convergence = {}
        for count in (segments, 512, 1024):
            discrete = torch.cat([propagate(pulse, d, count) for d in delta.split(128)])
            convergence[str(count)] = {'max_coefficient_error': (discrete-neural).abs().max().item(),
                'max_loss_error': (quantities(discrete)['loss']-quantities(neural)['loss']).abs().max().item()}
        t = torch.linspace(-math.pi, math.pi, 1025)
        a, p = pulse(t)
        arrays.update(neural_time=t.numpy(), neural_amplitude=a.numpy(), neural_phase=p.numpy())
        np.savez_compressed(output/'curves.npz', **arrays)
    return {'paper_reproduced': False, 'records': rows, 'smoothness': smoothness(iq).detach().tolist(),
            'neural_discretization_vs_dopri5': convergence,
            'neural_max_unitarity_error': (neural.square().sum(-1)-1).abs().max().item(),
            'evaluation': 'GRAPE exact segment exponentials; NN dopri5 rtol1e-9/atol1e-11; uniform delta grid'}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output', required=True, type=Path)
    ap.add_argument('--iterations', type=int, default=50000)
    ap.add_argument('--batch', type=int, default=500)
    ap.add_argument('--initial-candidates', type=int, default=50)
    ap.add_argument('--nn-segments', type=int, default=256)
    ap.add_argument('--lr', type=float, default=.001)
    ap.add_argument('--iq-std', type=float, default=.1)
    ap.add_argument('--seed', type=int, default=20261102)
    ap.add_argument('--resume', action='store_true')
    a = ap.parse_args()
    torch.set_num_threads(1)
    torch.set_default_dtype(torch.float64)
    torch.manual_seed(a.seed)
    cfg = {k: v for k, v in vars(a).items() if k not in ('output', 'resume')}
    hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
              for p in (Path(__file__), Path(__file__).with_name('robust_gate.py'), Path(__file__).with_name('robust_gateset.py'))}
    started, prior, completed = time.perf_counter(), 0., 0
    weights = torch.tensor([.01, .1, 1, 10, 100])
    pulse = FixedPulse()
    iq = nn.Parameter(torch.zeros(5, 60, 2))
    optimizer = torch.optim.Adam([*pulse.parameters(), iq], lr=a.lr)
    if a.resume:
        run = json.loads((a.output/'run.json').read_text())
        if run['config'] != cfg or run['source_sha256'] != hashes:
            raise ValueError('Resume requires identical sources/config.')
        if run['status'] == 'passed':
            print('Already complete; outputs retained.'); return
        state = torch.load(a.output/'checkpoint.pt', weights_only=False)
        pulse.load_state_dict(state['neural'])
        with torch.no_grad():
            iq.copy_(state['iq'])
        optimizer.load_state_dict(state['optimizer'])
        torch.set_rng_state(state['rng'])
        completed, prior = state['iteration'], state['seconds']
    else:
        a.output.mkdir(parents=True, exist_ok=False)
        run = {'status': 'running', 'paper_reproduced': False,
               'command': [sys.executable, *sys.argv], 'config': cfg, 'source_sha256': hashes,
               'paper': 'doi:10.1103/4zzl-qbsf Appendix E2',
               'scope': 'qubit-stage GRAPE and neural pulses; one seed per setting; no qutrit refinement',
               'local_choices': ['dimensionless IQ and smoothing units', 'IQ N(0,0.1^2) default',
                   'Adam lr=0.001 default', 'NN zero biases / three hidden layers', 'one seed per setting',
                   'common uniform training detunings, final iteration selection', 'NN training discretization and evaluation tolerances'],
               'versions': {'python': platform.python_version(), 'torch': torch.__version__}}
        save_json(a.output/'run.json', run)
        delta = torch.rand(a.batch)*1.9-.8
        initial = []
        best_nn, best_grape = float('inf'), torch.full((5,), float('inf'))
        with torch.no_grad():
            for k in range(a.initial_candidates):
                candidate = FixedPulse()
                nn_loss = quantities(propagate(candidate, delta, a.nn_segments))['loss'].mean().item()
                candidate_iq = torch.randn_like(iq)*a.iq_std
                raw = quantities(grape_propagate(candidate_iq, delta))['loss'].mean(-1)
                grape_loss = raw+weights*smoothness(candidate_iq)
                improved = grape_loss < best_grape
                iq[improved] = candidate_iq[improved]
                best_grape = torch.minimum(best_grape, grape_loss)
                if nn_loss < best_nn:
                    best_nn = nn_loss
                    pulse.load_state_dict(candidate.state_dict())
                initial.append({'index': k, 'neural_loss': nn_loss, 'grape_total_loss': grape_loss.tolist()})
        save_json(a.output/'initialization.json', {'records': initial, 'best_neural': best_nn,
                  'best_grape_total': best_grape.tolist(), 'seconds': time.perf_counter()-started})

    def checkpoint(iteration):
        tmp = a.output/'checkpoint.tmp'
        torch.save({'neural': pulse.state_dict(), 'iq': iq.detach(), 'optimizer': optimizer.state_dict(),
                    'rng': torch.get_rng_state(), 'iteration': iteration,
                    'seconds': prior+time.perf_counter()-started}, tmp)
        tmp.replace(a.output/'checkpoint.pt')

    if not a.resume:
        checkpoint(0)
    with (a.output/'training.jsonl').open('a') as log:
        for iteration in range(completed+1, a.iterations+1):
            delta = torch.rand(a.batch)*1.9-.8
            nn_loss = quantities(propagate(pulse, delta, a.nn_segments))['loss'].mean()
            grape_lu = quantities(grape_propagate(iq, delta))['loss'].mean(-1)
            sm = smoothness(iq)
            value = nn_loss+(grape_lu+weights*sm).sum()  # Independent gradients, no averaging across models.
            optimizer.zero_grad(set_to_none=True)
            value.backward()
            optimizer.step()
            if iteration == 1 or iteration % 100 == 0 or iteration == a.iterations:
                row = {'iteration': iteration, 'neural_loss': nn_loss.item(),
                       'grape_lu': grape_lu.detach().tolist(), 'grape_smoothness': sm.detach().tolist(),
                       'elapsed_seconds': prior+time.perf_counter()-started}
                log.write(json.dumps(row)+'\n'); log.flush()
                save_json(a.output/'progress.json', row)
                print(json.dumps(row), flush=True)
                checkpoint(iteration)
    run['training_seconds_including_search'] = prior+time.perf_counter()-started
    metrics = evaluate(iq, pulse, a.output, a.nn_segments)
    save_json(a.output/'metrics.json', metrics)
    run.update(status='passed', wall_seconds=prior+time.perf_counter()-started,
               peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*(1 if platform.system()=='Darwin' else 1024))
    save_json(a.output/'run.json', run)
    print(json.dumps({'status': run['status'], 'wall_seconds': run['wall_seconds']}), flush=True)


if __name__ == '__main__':
    main()
