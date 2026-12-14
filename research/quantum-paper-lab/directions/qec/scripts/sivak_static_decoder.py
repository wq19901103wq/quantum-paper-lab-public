"""Post-hoc Fig. 5b sensitivity to decoding priors and the memory basis."""
import argparse
from pathlib import Path

import numpy as np
import pymatching

from sivak_scaling import DATA, DISTANCES, read, write_csv
from sivak_static import CYCLES, dependencies, interval, per_cycle
from sivak_static_analysis import MIN_COUNT


def decode(ideal, noise, d, rates, basis, seed, shots):
    actual = noise.add_learnable_noise(d, ideal, rates)
    models = {'fixed': noise.add_si1000_noise(ideal, .001)}
    if basis == 'X':
        models['cz_mean'] = noise.add_si1000_noise(ideal, rates[2*d*d-1:].mean())
        models['circuit'] = actual
    decoders = [pymatching.Matching.from_detector_error_model(
        c.detector_error_model(decompose_errors=True)) for c in models.values()]
    sampler = actual.compile_detector_sampler(seed=seed)
    counts = np.zeros((len(models), 3), dtype=int)
    for _ in range(shots//8192):
        det, obs = sampler.sample(8192, separate_observables=True, bit_packed=True)
        failed = np.array([dec.decode_batch(det, bit_packed_shots=True) != obs
                           for dec in decoders])
        for i, event in enumerate([failed, failed & ~failed[0], ~failed & failed[0]]):
            counts[:, i] += event.sum(axis=(1, 2))
    dem = actual.detector_error_model().flattened()
    x = np.mean([i.args_copy()[0] for i in dem if i.type == 'error'])
    return x, dict(zip(models, counts))


def compare(folder):
    circuit, noise, model = dependencies()
    rows = []
    ref = read(DATA, 'endpoints')
    for d in DISTANCES:
        tr = read(folder/f'P30_d{d}', 'evaluation')
        env = model.MultiParamError(d, P=30, seed=100+d, mean_omega=.004/30)
        init = np.random.default_rng(1_000_000*d+900_000).uniform(-2, 2, env.n_params)
        for r in tr[(tr.epoch <= 0) & (tr.failures >= MIN_COUNT)]:
            rates = env.get_error(0, init) if r.epoch == 0 else env.irreducible_error
            target = (ref.first if r.epoch == 0 else ref.floor)[ref.d == d].item()
            for basis in 'XZ':
                ideal = circuit.surface_code_XZZX(d, CYCLES, basis)
                seed = int(r.seed)+(1000 if basis == 'Z' else 0)
                x, results = decode(ideal, noise, d, rates, basis, seed, r.shots)
                if basis == 'X' and (results['fixed'][0] != r.failures or x != r.physical):
                    raise ValueError(f'Cannot replay d={d}, t={r.epoch}. Check Stim and CPU.')
                for prior, (k, added, removed) in results.items():
                    lo, hi = interval(k, r.shots)
                    val = per_cycle(k/r.shots) if k else None
                    rows.append(dict(d=d, epoch=r.epoch, basis=basis, prior=prior,
                                physical=x, seed=seed, shots=r.shots, failures=k,
                                added=added, removed=removed, lo=lo, hi=hi, ler=val,
                                paper=target, relative=val/target-1 if val else None,
                                within_20pct=abs(val/target-1)<=.2 if k>=MIN_COUNT else None))
    write_csv(folder/'decoder.csv', rows)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    compare(parser.parse_args().folder)
