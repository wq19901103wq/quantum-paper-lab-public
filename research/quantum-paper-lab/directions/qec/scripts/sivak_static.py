"""Sivak Fig. 5b,c. Static sparse policy training with finite Stim observations."""
import argparse
import csv
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import re
import time

import numpy as np
import pymatching
from scipy.sparse import csr_matrix
import stim

from sivak_scaling import DISTANCES, detector_gates, write_csv
from sivak_stim import Policy, dependencies

BATCH, SHOTS, CYCLES, EPOCHS = 40, 4096, 10, 500
PARAMETERS = (30, 10, 1)


def per_cycle(f):
    return -.5*np.expm1(np.log1p(-2*f)/CYCLES)


def interval(k, n):
    """Wilson limits on memory failure probability, then invert the parity model."""
    z = 1.959963984540054
    f = k/n
    centre = f + z*z/(2*n)
    radius = z*np.sqrt(f*(1-f)/n + z*z/(4*n*n))
    if (centre+radius)/(1+z*z/n) >= .5:
        raise ValueError('Too close to random guessing to estimate a per-cycle rate')
    return tuple(per_cycle(max(0, x/(1+z*z/n))) for x in (centre-radius, centre+radius))


class Memory:
    def __init__(self, d, p):
        circuit, noise, model = dependencies()
        self.d, self.p = d, p
        self.model = model.MultiParamError(d, P=p, seed=100+d, mean_omega=.004/p)
        self.n = self.model.n_gates
        ideal = circuit.surface_code_XZZX(d, CYCLES, 'X')
        prior = noise.add_si1000_noise(ideal, .001)
        self.decoder = pymatching.Matching.from_detector_error_model(
            prior.detector_error_model(decompose_errors=True))
        # Substitution only changes the gate error probabilities, not the schedule.
        tagged = noise.add_learnable_noise(d, ideal, (1000+np.arange(self.n))/10000)
        template = str(tagged).replace('{', '{{').replace('}', '}}')
        self.template = re.sub(r'(?<=DEPOLARIZE[12]\()0\.\d+(?=\))',
                               lambda m: '{%d}' % (round(float(m[0])*10000)-1000), template)
        floor = self.model.irreducible_error
        if self.noisy(floor) != noise.add_learnable_noise(d, ideal, floor):
            raise ValueError('Rate tags changed the circuit')
        positions = {}
        self.group = np.full(ideal.num_detectors, -1)
        mask = np.zeros((d*d-1, self.n), bool)
        for i, xy, gates in detector_gates(d, ideal, noise):
            self.group[i] = j = positions.setdefault(xy, len(positions))
            mask[j, gates] = True
        self.counts = np.bincount(self.group, minlength=d*d-1)
        if not mask.any(axis=0).all() or not np.all(np.abs(self.counts-CYCLES) == 1):
            raise ValueError('Missing channel or inconsistent grouping')
        self.mask = csr_matrix(mask)

    def initial_controls(self, key):
        return np.random.default_rng(key).uniform(-2, 2, self.model.n_params)

    def perturbations(self, seed, width):
        return np.random.default_rng(seed).standard_normal((BATCH, width))

    def noisy(self, rates):
        return stim.Circuit(self.template.format(*rates.tolist()))

    def observe(self, rates, seed):
        sampler = self.noisy(rates).compile_detector_sampler(seed=seed)
        totals = sampler.sample(SHOTS).sum(axis=0, dtype=np.int64)
        return -np.bincount(self.group, weights=totals) / (SHOTS*self.counts)

    def batch_rewards(self, candidates, offset):
        return np.array([self.observe(self.model.get_error(0, a), offset+j)
                         for j, a in enumerate(candidates)])

    def initial_baseline(self, agent):
        return -.08

    def measure(self, rates, epoch, seed, *, shots=None):
        c = self.noisy(rates)
        dem = c.detector_error_model().flattened()
        physical = np.mean([i.args_copy()[0] for i in dem if i.type == 'error'])
        if shots is None:
            shots = 2**(22 if self.d >= 11 else 20) if epoch in (-1, EPOCHS) else (
                2**(17 if self.d <= 7 else 16))
        if shots <= 0 or shots % 8192:
            raise ValueError('Use whole decoder batches')
        sampler = c.compile_detector_sampler(seed=seed)
        failures = 0
        for _ in range(shots//8192):
            det, obs = sampler.sample(8192, separate_observables=True, bit_packed=True)
            pred = self.decoder.decode_batch(det, bit_packed_shots=True)
            failures += np.count_nonzero(obs != pred)  # one logical observable
        lo, hi = interval(failures, shots)
        return dict(d=self.d, P=self.p, epoch=epoch, seed=seed, physical=physical,
                    shots=shots, failures=failures, ler=per_cycle(failures/shots), lo=lo, hi=hi)


def train(job, memory_cls=Memory, *, checkpoint=False, key=None):
    folder, d, p = job
    path = folder/f'P{p}_d{d}'
    path.mkdir(exist_ok=True)
    if (path/'completed.csv').exists():
        return
    start = time.monotonic()
    env = memory_cls(d, p)
    model = env.model
    if key is None:
        key = 1_000_000*d+30_000*p
    agent = Policy(.004, .03, gates=env.n, controls=p, groups=d*d-1)
    agent.mu[:] = env.initial_controls(key)
    trace, evaluations, begin = [], [], 0
    state = path/'state.npz'
    if checkpoint and state.exists():
        with np.load(state) as saved:
            begin = agent.step = int(saved['epoch'])
            agent.params[:], agent.m[:], agent.v[:] = saved['params'], saved['m'], saved['v']
        with (path/'training.csv').open() as f:
            trace = list(csv.DictReader(f))[:begin]
        with (path/'evaluation.csv').open() as f:
            evaluations = [r for r in csv.DictReader(f) if int(r['epoch']) < begin]
        if len(trace) != begin or len(evaluations) != begin//10 + (p == 30):
            raise ValueError('Incomplete checkpoint history')
    else:
        agent.base[:] = env.initial_baseline(agent)
    # p=0 is identical for all P at the same distance. Evaluate only once.
    if p == 30 and not begin:
        evaluations.append(env.measure(model.irreducible_error, -1, key+29_999))
    for t in range(begin, EPOCHS+1):
        if t % 10 == 0:
            rates = model.get_error(0, agent.mu)
            evaluations.append(env.measure(rates, t, key+25_000+t))
            write_csv(path/'evaluation.tmp', evaluations)
            (path/'evaluation.tmp').replace(path/'evaluation.csv')
            if checkpoint and t:
                write_csv(path/'training.tmp', trace)
                (path/'training.tmp').replace(path/'training.csv')
                np.savez(path/'state.tmp.npz', epoch=t, params=agent.params, m=agent.m, v=agent.v)
                (path/'state.tmp.npz').replace(state)
            if t % 100 == 0:
                print(path.name, t, round(time.monotonic()-start, 1), 's', flush=True)
            if t == EPOCHS:
                break
        offset = key + t*BATCH
        z = env.perturbations(offset, len(agent.mu))
        candidates = agent.mu + agent.std*z
        rewards = env.batch_rewards(candidates, offset)
        trace.append(dict(epoch=t, seed=offset, edr=-rewards.mean(),
                          rms=np.sqrt(np.mean(agent.mu**2)), std=agent.std.mean(),
                          baseline=agent.base.mean()))
        agent.update(z, rewards, env.mask, 1e-6)
    if not checkpoint:
        write_csv(path/'training.csv', trace)
    write_csv(path/'completed.csv', [dict(d=d, P=p, seed=key, controls=model.n_params,
              epochs=EPOCHS, candidates=BATCH, shots=SHOTS, cycles=CYCLES,
              seconds=round(time.monotonic()-start, 3))])


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('output', type=Path)
    ap.add_argument('--workers', type=int, default=4)
    ap.add_argument('--parameters', type=int, choices=PARAMETERS, nargs='+', default=PARAMETERS)
    ap.add_argument('--distances', type=int, choices=DISTANCES, nargs='+', default=DISTANCES)
    args = ap.parse_args()
    args.output.mkdir(exist_ok=True, parents=True)
    jobs = [(args.output, d, p) for p in args.parameters for d in sorted(args.distances, reverse=True)]
    with ProcessPoolExecutor(args.workers) as pool:
        list(pool.map(train, jobs))
