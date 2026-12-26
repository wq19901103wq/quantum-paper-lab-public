"""Frozen Fig. 5a policies on matched offsets and loading draws, without training."""
import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
from scipy.stats import t
import torch

from mot import GAMMA_MHZ, ImageGenerator, MOT, Network
from mot_limits import FAST, MODES, RESULTS, deployment, replay, reward_ceiling, write
from run_mot import act, episode

N, SEED = 512, 20261226
ARCHIVE = RESULTS/'mot-adaptation-20261226'
INIT = RESULTS/'mot-fig5a-init-20261224'
GENERATOR = 'cb43e86214a6af5d147a2640283e8b69466d28fbe14f24a667f878b44faaaac1'
RATES = ('0', *FAST)


def digest(file):
    return sha256(file.read_bytes()).hexdigest()


def inputs():
    rng = np.random.default_rng(SEED)
    return rng.uniform(-5, 10, N), rng.normal(1, .2, (N, 25))


def condition(mode, rate, offsets):
    """The initial policy and the fixed rule depend on drift sign, not approach speed."""
    shift = 5*GAMMA_MHZ*np.sign(float(rate))
    total = shift+offsets if mode == 'add' else np.full(len(offsets), shift)
    action = np.clip((12+shift+(2.5 if mode == 'add' else 0))/50, 0, 1)
    return total, np.r_[np.repeat(action, 24), 1.]


def policy(folder, mode, rate, hashes):
    """Load only a trusted local snapshot produced by this project's training scripts."""
    path = folder/'checkpoint.pt'
    saved = torch.load(path, map_location='cpu', weights_only=False)
    cfg = saved['config']
    last = 30000 if folder == INIT else 140000
    if (saved['completed'] != last or saved['learner']['updates'] != last-1000
            or cfg['seed'] != 42 or cfg['generator_sha256'] != GENERATOR
            or cfg['author_commit'] != 'f2ba16c5e97fbd3dad724815a82908116dfba8bf'):
        raise ValueError(f'Wrong snapshot: {folder.name}')
    if folder != INIT and (cfg.get('offset_mode', 'add') != mode
                           or cfg['rate_Gamma_per_1e4'] != float(rate)
                           or cfg['exploration'] or not cfg['learning']):
        raise ValueError(f'Wrong condition: {folder.name}')
    hashes[folder.name] = digest(path)
    actor = Network()
    actor.load_state_dict(saved['learner']['actor'])
    return actor.eval()


def rollout(env, actor, offsets, draws):
    """Archive raw float32 actions and the three measured terminal values."""
    values = np.empty((N, 28))
    for i, (offset, noise) in enumerate(zip(offsets, draws, strict=True)):
        def choose(stack, measurement, step):
            if step == 0:
                env.det_off = offset
            return act(actor, stack, measurement)
        stream = iter(noise)
        env.rng.gauss = lambda mean, sd: next(stream)
        _, _, actions, _ = episode(env, choose)
        values[i] = [*actions, env.Natoms, env.Temp, env.reward]
    return values


def infer(data, out):
    """Run the six distinct initial and ten final evaluations once each."""
    generator = data/'MOT_fluo_img_generator.h5'
    if digest(generator) != GENERATOR:
        raise ValueError('Unexpected generator')
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    torch.manual_seed(SEED)
    env = MOT(data, ImageGenerator(generator), SEED)
    offsets, draws = inputs()
    hashes, arrays = {}, {}
    initial = policy(INIT, None, None, hashes)
    for mode in MODES:
        for rate in RATES:
            total, _ = condition(mode, rate, offsets)
            tag = initial_tag(mode, rate)
            if tag not in arrays:
                arrays[tag] = rollout(env, initial, total, draws)
            actor = policy(deployment(mode, rate), mode, rate, hashes)
            arrays[f'{mode}_{rate}'] = rollout(env, actor, total, draws)
            print(mode, rate, 'frozen policy evaluated', flush=True)
    write(out/'checkpoints.json', hashes)
    np.savez_compressed(out/'actions.npz', **arrays)


def initial_tag(mode, rate):
    return f'init_{mode}_{int(np.sign(float(rate)))}'


def interval(diff):
    """Two-sided paired t interval, Bonferroni correction over eight groups by three contrasts."""
    difference = float(np.mean(diff))
    radius = float(t.ppf(1-.05/(2*24), len(diff)-1)*np.std(diff, ddof=1)/np.sqrt(len(diff)))
    return dict(mean=difference, low=difference-radius, high=difference+radius)


def verify(env, array, offsets, draws):
    if array.shape != (N, 28) or not np.isfinite(array).all():
        raise ValueError('Invalid action archive')
    actual = np.array([replay(env, s, row[:25], g)
                       for row, s, g in zip(array, offsets, draws, strict=True)])
    err = float(abs(actual-array[:, 25:]).max())
    if err > 1e-9 or not np.isfinite(err):
        raise ValueError('Action replay mismatch')
    return actual[:, 2], err


def compare(data, archive, out):
    """Recompute every terminal reward, even when the original weights are unavailable."""
    env = MOT(data, None)
    env.observe = lambda: None
    offsets, draws = inputs()
    errors, rows, summary, cache = [], [], [], {}
    with np.load(archive/'actions.npz', allow_pickle=False) as arrays:
        for mode in MODES:
            for rate in RATES:
                total, rule = condition(mode, rate, offsets)
                tag = initial_tag(mode, rate)
                if tag not in cache:
                    init, err = verify(env, arrays[tag], total, draws)
                    errors.append(err)
                    fixed = np.array([replay(env, s, rule, g)[2] for s, g in zip(total, draws)])
                    bound = np.array([reward_ceiling(env, s, g)[2] for s, g in zip(total, draws)])
                    cache[tag] = init, fixed, bound
                init, fixed, bound = cache[tag]
                final, err = verify(env, arrays[f'{mode}_{rate}'], total, draws)
                errors.append(err)
                if rate == '0':
                    zero = final
                if np.any(np.maximum.reduce([final, init, fixed]) > bound+1e-9):
                    raise ValueError('Upper bound violated')
                series = dict(final=final, initial=init, zero=zero, fixed=fixed, upper=bound)
                means = {k: float(v.mean()) for k, v in series.items()}
                summary.append(dict(mode=mode, rate=float(rate), **means,
                                    zero_ratio=means['final']/means['zero'],
                                    upper_ratio=means['final']/means['upper'],
                                    contrasts={k: interval(final-series[k]) for k in ('initial','zero','fixed')}
                                    if rate != '0' else {}))
                rows.extend([mode, rate, i, total[i], *[v[i] for v in series.values()]] for i in range(N))
    with (out/'paired.csv').open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow('mode rate trial offset_MHz final initial zero fixed upper'.split())
        w.writerows(rows)
    write(out/'metrics.json', dict(status='passed', paper_reproduced=False, seed=SEED, trials=N,
                                  replayed=N*len(errors), max_replay_error=max(errors), groups=summary))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--infer', action='store_true', help='requires the trusted local training checkpoints')
    args = parser.parse_args()
    args.out.mkdir(exist_ok=True, parents=True)
    data = args.source/'exp_MOT_dataset/FluoImgs7_results'
    if args.infer:
        infer(data, args.out)
    compare(data, args.out if args.infer else ARCHIVE, args.out)
