"""Intervene on the GRU carry and scalar readout of a frozen GHZ4 recurrent PPO."""
import argparse
import csv
import json
from pathlib import Path

from flax import serialization
import jax
import jax.numpy as jnp
import numpy as np
from measurement_feedback import Config, FeedbackModel
from measurement_ppo import PPO, PPOConfig

ROOT = Path(__file__).resolve().parents[1]/'results'
OLD = ROOT/'measurement-ghz4-born-exact-full-20261104'
DATA = ROOT/'ghz-policy-20261222'
MODES = ('normal', 'reset', 'blind', 'reset_blind', 'zero')


class Intervention:
    """Only intercept the controller inputs. Do not modify the physics or RNG splitting."""
    def __init__(self, net, mode):
        self.net, self.mode = net, mode

    def apply(self, params, hidden, observations):
        if 'reset' in self.mode:
            hidden = jnp.zeros_like(hidden)
        if 'blind' in self.mode:
            observations = observations.at[..., -1].set(0.)
        return self.net.apply(params, hidden, observations)


def export(trainer, settings, folder):
    """Extract numeric network parameters only, excluding training state and optimizer."""
    key, init_key = jax.random.split(jax.random.PRNGKey(settings['seed']))
    template = dict(state=trainer.initialize(init_key), key=key, completed=0, elapsed_seconds=0.)
    restored = serialization.from_bytes(template, (folder/'checkpoint.msgpack').read_bytes())
    if restored['completed'] != 20000:
        raise ValueError('Expected the final checkpoint')
    data = serialization.to_bytes(restored['state'].params)
    params = serialization.msgpack_restore(data)
    with np.load(folder/'evaluation.npz', allow_pickle=False) as old:
        ref = trainer.evaluate(params, jax.random.PRNGKey(100042), 1000)
        for key in ('energy','fidelity','reward','control'):
            np.testing.assert_allclose(ref[key], old[key], rtol=1e-6, atol=2e-6)
    return data


def replay(model, key, controls):
    """Replay fixed actions with the original reset and per-step physics keys."""
    key, reset = jax.random.split(key)
    state, _ = model.reset(reset, controls.shape[1])

    def step(carry, inputs):
        state, rng = carry
        t, control = inputs
        rng, _, dynamics = jax.random.split(rng, 3)
        state, _, _, energy, fidelity = model.step(
            state, control, dynamics, t == model.config.steps - 1)
        return (state, rng), dict(energy=energy, fidelity=fidelity)

    return jax.lax.scan(step, (state, key), (jnp.arange(model.config.steps), controls))[1]


def paired(values, base, *, swapped=False):
    """Calculate episode-level paired differences on the same random number stream."""
    x = np.asarray(values, float)
    z = x - np.asarray(base, float)
    # Both members of a swap depend on the same two trajectories.
    units = z.reshape(-1, 2).mean(axis=1) if swapped else z
    radius = 1.96*units.std(ddof=1)/np.sqrt(len(units))
    return dict(independent_units=len(units), mean=x.mean(), sd=x.std(ddof=1), delta=z.mean(),
                ci95=[z.mean()-radius,z.mean()+radius])


def run(output, archive=DATA/'params.msgpack', source=None):
    """Replay the original seed and four fresh batches without any checkpoint selection."""
    record = json.loads((OLD/'run.json').read_text())
    settings = record['settings']
    if (record['completed_updates'], settings['seed'], settings['eval_episodes']) != (20000,42,1000):
        raise ValueError('Unexpected archived protocol')
    model = FeedbackModel(Config(**settings['physical']))
    cfg = PPOConfig(**settings['ppo'])
    if source:
        if archive.exists():
            raise FileExistsError(archive.name)
        archive.write_bytes(export(PPO(model,cfg), settings, source))
    params = serialization.msgpack_restore(archive.read_bytes())
    output.parent.mkdir(exist_ok=True, parents=True)
    fixed = jax.jit(lambda key, u: replay(model, key, u))
    batches = {}
    for mode in MODES:
        trainer = PPO(model,cfg)
        if mode not in ('normal','zero'):
            trainer.network = Intervention(trainer.network, mode)
        for seed in range(100042,100047):
            result = trainer.evaluate(params,jax.random.PRNGKey(seed),1000,zero=(mode=='zero'))
            if mode == 'normal':
                key, ctrl = jax.random.PRNGKey(seed), result['control']
                same = fixed(key, ctrl)
                for k, v in same.items():
                    np.testing.assert_allclose(v, result[k], atol=2e-6, rtol=1e-6)
                other = fixed(key, ctrl[:, np.arange(ctrl.shape[1]) ^ 1])
                batches[seed] = {'swapped': {k:np.asarray(v) for k,v in other.items()}}
            batches.setdefault(seed,{})[mode] = {k:np.asarray(result[k]) for k in ('energy','fidelity')}
    for key, expected in [('energy',-2.9776034355163574),('fidelity',.4962880313396454)]:
        np.testing.assert_allclose(batches[100042]['normal'][key][-1].mean(), expected, atol=2e-6)
    report = {}
    with output.with_name('curves.csv').open('w', newline='') as stream:
        w = csv.writer(stream,lineterminator='\n')
        w.writerow(['seed','mode','step','mean_fidelity','mean_energy'])
        for seed, runs in batches.items():
            report[seed] = {}
            for mode, traces in runs.items():
                for i in range(10):
                    w.writerow([seed,mode,i+1,*[traces[k][i].mean(dtype=float) for k in ('fidelity','energy')]])
                report[seed][mode] = {k:paired(v[-1],runs['normal'][k][-1], swapped=mode=='swapped') for k,v in traces.items()}
                report[seed][mode]['delta_paper_pp'] = 100*report[seed][mode]['fidelity']['mean']-99.79
    output.write_text(json.dumps(report, indent=2, allow_nan=False)+'\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--archive', type=Path, default=DATA/'params.msgpack')
    parser.add_argument('--source', type=Path, help='Optional original training directory for export')
    args = parser.parse_args()
    run(args.output,args.archive,args.source)
