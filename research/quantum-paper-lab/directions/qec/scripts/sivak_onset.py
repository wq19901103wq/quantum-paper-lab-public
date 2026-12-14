"""Paired ten-update diagnostic of the initial reward baseline in Fig. 5b."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from sivak_static import BATCH, Policy
from sivak_threshold import ArityMemory, OUTPUT, mechanisms, write_csv


def seeds(d, stream, t):
    key = 1_000_000*d+900_000+BATCH*t
    alt = 82_000_000+10_000*d+1_000*stream+BATCH*t
    if stream >= 2:
        return alt, alt+1_000_000
    return (alt if stream == 1 and t == 0 else key), key


def diagnose(job):
    folder, d = job
    out = folder/f'onset_d{d}.csv'
    if out.exists():
        return
    env = ArityMemory(d, 30, folder)
    mu = np.random.default_rng(seeds(d, 0, 0)[0]).uniform(-2, 2, env.model.n_params)
    rates = env.model.get_error(0, mu)
    np.testing.assert_array_equal(rates, np.load(env.path/'rates_0.npy'))
    x0 = mechanisms(env.labelled, rates)

    def batch(agent, z_seed, stim_seed):
        z = np.random.default_rng(z_seed).standard_normal((BATCH, len(mu)))
        return z, env.batch_rewards(agent.mu + agent.std*z, stim_seed)

    def initial():
        agent = Policy(.004, .03, gates=env.n, controls=30, groups=d*d-1)
        agent.mu[:] = mu
        return agent

    pilot = batch(initial(), 80_000_000+10_000*d, 81_000_000+10_000*d)[1].mean(0)
    rows = []
    for stream in range(4):
        for mode, base in [('fixed', -.08), ('pilot', pilot)]:
            agent = initial()
            agent.base[:] = base
            for t in range(10):
                z, rewards = batch(agent, *seeds(d, stream, t))
                if t == 0:
                    rmse = np.sqrt(np.mean((rewards.mean(0)-agent.base)**2))
                agent.update(z, rewards, env.mask, 1e-6)
            rates = env.model.get_error(0, agent.mu)
            if stream == 0 and mode == 'fixed':
                np.testing.assert_array_equal(rates, np.load(env.path/'rates_10.npy'))
            x = mechanisms(env.labelled, rates)
            rows.append(dict(d=d, stream=stream, baseline=mode, initial_b=np.mean(base),
                             initial_rmse=rmse, x0=x0, x10=x, relative=x/x0-1))
    tmp = out.with_suffix('.tmp')
    write_csv(tmp, rows)
    tmp.replace(out)
    print(out, flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=OUTPUT)
    args = parser.parse_args()
    with ProcessPoolExecutor(3) as pool:
        list(pool.map(diagnose, [(args.source, d) for d in (11, 13, 15)]))
