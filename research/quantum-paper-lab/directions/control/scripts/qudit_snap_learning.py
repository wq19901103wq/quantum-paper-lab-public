"""SNAP angle-to-pulse learning using the physical model in qudit_snap.py.

Reconstructs Sec. 2.2 of arXiv:2506.03323v1: filtered optimal-control labels,
angular smoothing, MLP / soft MoE / hard MR, MSE pretraining, then physical
infidelity fine-tuning. Unpublished architectures and sampling schedules are
explicit local choices; neither the default data size nor network names claim
to reproduce the paper's architecture search. All test angles are held out.
"""
import argparse
from dataclasses import asdict
import hashlib
import json
import pickle
import platform
import resource
import sys
import time
from pathlib import Path

# Import first: configures CPU thread defaults and JAX double precision.
from qudit_snap import (Config, initial_guess, make_propagator,
                        metrics_from_blocks, save_json)
import jax
import jax.numpy as jnp
import flax
from flax import linen as nn, serialization
import numpy as np
import optax
from scipy.optimize import minimize


class Regressor(nn.Module):
    widths: tuple
    outputs: int = 32

    @nn.compact
    def __call__(self, x):
        for width in self.widths:
            x = nn.relu(nn.Dense(width, dtype=jnp.float64)(x))
        return nn.Dense(self.outputs, dtype=jnp.float64)(x)


def hard_regions(angles_pi):
    """Published MR boundaries; not refitted to this regenerated data set."""
    return jnp.sum(angles_pi[..., None] >= jnp.array([-.490, -.426, 0., .682]), axis=-1)


class PulseNetwork(nn.Module):
    widths: tuple = (16, 16)
    kind: str = 'mlp'
    experts: int = 5
    selector_widths: tuple = ()

    @nn.compact
    def __call__(self, x):
        if self.kind == 'mlp':
            return Regressor(self.widths, name='regressor')(x)
        count = 5 if self.kind == 'mr' else self.experts
        values = jnp.stack([Regressor(self.widths, name=f'expert_{i}')(x)
                            for i in range(count)], axis=-2)
        if self.kind == 'mr':
            weights = jax.nn.one_hot(hard_regions(x[..., 0]), count)
        else:
            weights = jax.nn.softmax(Regressor(self.selector_widths or self.widths, count, name='selector')(x), axis=-1)
        return jnp.sum(weights[..., :, None]*values, axis=-2)


def smooth_labels(angles, coefficients, width=np.pi/100, sample_count=0):
    """Average a 1.8 degree full-width window, truncated at +/- pi.

    The historical default uses angular width for reduced data sets. For the
    published 50-sample average, pass sample_count=50: average indices i-25
    through i+24 after filtering, truncating at endpoints. The paper does not
    specify even-window centering or boundary padding; these are local choices.
    No periodic wrap assumes equal optimizer branches at -pi and pi.
    """
    if sample_count:
        if sample_count < 1 or np.any(np.diff(angles) <= 0):
            raise ValueError('Sample smoothing needs a positive window and sorted angles.')
        index = np.arange(len(angles))
        lower = np.maximum(index-sample_count//2, 0)
        upper = np.minimum(index+(sample_count+1)//2, len(angles))
        prefix = np.concatenate([np.zeros_like(coefficients[:1]),
                                 np.cumsum(coefficients, axis=0)], axis=0)
        return (prefix[upper]-prefix[lower])/(upper-lower)[:, None]
    return np.stack([coefficients[np.abs(angles-alpha) <= width/2+1e-12].mean(axis=0)
                     for alpha in angles])


def sampling_weights(errors, round_index, rounds):
    """Local linear mixture: error-proportional first, uniform in last round."""
    errors = np.maximum(np.asarray(errors, dtype=float), 0.)
    uniform = np.full(errors.shape, 1/len(errors))
    weighted = errors/errors.sum() if errors.sum() > 0 else uniform
    mix = round_index/max(rounds-1, 1)
    return (1-mix)*weighted + mix*uniform


def atomic_pickle(path, data):
    temporary = path.with_suffix('.tmp')
    with temporary.open('wb') as f:
        pickle.dump(jax.device_get(data), f, protocol=5)
    temporary.replace(path)


def atomic_npz(path, **data):
    temporary = path.with_suffix('.tmp')
    with temporary.open('wb') as f:
        np.savez_compressed(f, **data)
    temporary.replace(path)


def physical_functions(config):
    propagate = make_propagator(config)
    def loss(theta, alpha):
        return metrics_from_blocks(propagate(theta), alpha, config.target_photon)[
            config.fidelity+'_infidelity']
    return jax.jit(loss), jax.jit(jax.value_and_grad(loss))


def generate_labels(args, config, emit):
    path = args.output/'raw-labels.npz'
    # Uniform midpoint angles are a local deterministic choice; author angles
    # were not released. No label is reused from an unrelated configuration.
    angles = (np.arange(args.samples)+.5)*2*np.pi/args.samples-np.pi
    raw = np.zeros((args.samples, 32))
    errors = np.full(args.samples, np.nan)
    iterations = np.zeros(args.samples, dtype=int)
    successes = np.zeros(args.samples, dtype=bool)
    completed = 0
    if path.exists():
        with np.load(path, allow_pickle=False) as old:
            np.testing.assert_array_equal(old['angles'], angles)
            raw, errors = old['coefficients'].copy(), old['errors'].copy()
            iterations, successes = old['iterations'].copy(), old['successes'].copy()
            completed = int(old['completed'])
    loss, value_grad = physical_functions(config)
    for i in range(completed, args.samples):
        started = time.perf_counter()
        def objective(theta):
            value, gradient = value_grad(theta, angles[i])
            return float(value), np.asarray(gradient, dtype=float)
        result = minimize(objective, initial_guess(angles[i], config), method='L-BFGS-B',
                          jac=True, options=dict(maxiter=args.iterations, ftol=1e-14,
                                                 gtol=1e-8, maxls=40))
        raw[i], errors[i], iterations[i], successes[i] = result.x, result.fun, result.nit, result.success
        # Keep every failed result and resume at the next angle, not the first.
        atomic_npz(path, angles=angles, coefficients=raw, errors=errors,
                   iterations=iterations, successes=successes, completed=i+1)
        emit(dict(stage='labels', completed=i+1, samples=args.samples, alpha_pi=angles[i]/np.pi,
                  infidelity=float(result.fun), iterations=int(result.nit),
                  optimizer_success=bool(result.success), message=str(result.message),
                  angle_seconds=time.perf_counter()-started))
    keep = np.isfinite(errors) & (errors <= 1e-4) & np.isfinite(raw).all(axis=1)
    if keep.sum() < 20:
        raise ValueError(f'Only {keep.sum()} labels survived the published 1e-4 filter.')
    alpha, theta = angles[keep], raw[keep]
    smoothed = smooth_labels(alpha, theta, sample_count=args.smoothing_samples)
    # Filter and smooth before splitting, as described in the paper. Thus a
    # held-out smoothed label is not an independently optimized training target;
    # physical gate evaluation on its angle is the meaningful generalization test.
    order = np.random.default_rng(args.seed).permutation(len(alpha))
    ntrain, ndev = int(.8*len(alpha)), int(.1*len(alpha))
    train, dev, test = order[:ntrain], order[ntrain:ntrain+ndev], order[ntrain+ndev:]
    atomic_npz(args.output/'dataset.npz', angles=alpha, raw=theta, smoothed=smoothed,
               source_indices=np.flatnonzero(keep), train=train, dev=dev, test=test)
    return dict(angles=alpha, raw=theta, smoothed=smoothed, train=train, dev=dev, test=test,
                rejected=int((~keep).sum()), optimizer_failures=int((~successes).sum()))


def evaluate_coefficients(theta, angles, config):
    """Sequential batch map avoids retaining reverse-mode histories at test."""
    propagate = make_propagator(config)
    @jax.jit
    def evaluate_one(t, a):
        return metrics_from_blocks(propagate(t), a, config.target_photon)
    rows = [evaluate_one(jnp.asarray(t), a) for t, a in zip(theta, angles)]
    arrays = {key: np.asarray([float(row[key]) for row in rows]) for key in rows[0]}
    summary = {key: dict(mean=float(values.mean()), maximum=float(values.max()))
               for key, values in arrays.items()}
    return summary, arrays


def train_model(kind, args, config, data, emit):
    folder = args.output/kind
    folder.mkdir(exist_ok=True)
    if (folder/'metrics.json').exists():
        return json.loads((folder/'metrics.json').read_text())
    train, dev, test = (data[key] for key in ('train', 'dev', 'test'))
    x = data['angles'][:, None]/np.pi
    center = data['smoothed'][train].mean(axis=0)
    # One global scale preserves raw-coefficient MSE up to a scalar factor.
    scale = max(float(np.sqrt(np.mean((data['smoothed'][train]-center)**2))), 1e-8)
    y = (data['smoothed']-center)/scale
    model = PulseNetwork(tuple(args.widths), kind, args.experts)
    params = model.init(jax.random.PRNGKey(args.seed), jnp.zeros((1, 1)))
    steps_per_epoch = int(np.ceil(len(train)/args.batch_size))
    total_steps = args.epochs*steps_per_epoch
    schedule = optax.exponential_decay(1e-3, max(total_steps-1, 1), .01)
    optimizer = optax.adam(schedule)
    optimizer_state = optimizer.init(params)
    rng = np.random.default_rng(args.seed+1)
    best_loss, best_params = np.inf, params
    epoch, ft_round, phase, prior_seconds = 0, 0, 'supervised', 0.
    checkpoint = folder/'checkpoint.pkl'
    if checkpoint.exists():
        with checkpoint.open('rb') as f:
            state = pickle.load(f)
        params, optimizer_state = state['params'], state['optimizer_state']
        best_loss, best_params = state['best_loss'], state['best_params']
        epoch, ft_round, phase = state['epoch'], state['ft_round'], state['phase']
        prior_seconds, rng.bit_generator.state = state['seconds'], state['rng']
    started = time.perf_counter()
    def save():
        atomic_pickle(checkpoint, dict(params=params, optimizer_state=optimizer_state,
            best_params=best_params, best_loss=best_loss, epoch=epoch, ft_round=ft_round,
            phase=phase, seconds=prior_seconds+time.perf_counter()-started,
            rng=rng.bit_generator.state))
    @jax.jit
    def mse_step(p, state, xb, yb):
        def objective(pp):
            return jnp.mean((model.apply(pp, xb)-yb)**2)
        value, gradient = jax.value_and_grad(objective)(p)
        updates, state = optimizer.update(gradient, state, p)
        return optax.apply_updates(p, updates), state, value
    prediction = jax.jit(model.apply)
    while phase == 'supervised' and epoch < args.epochs:
        permutation = rng.permutation(train)
        losses = []
        for index in range(0, len(permutation), args.batch_size):
            batch = permutation[index:index+args.batch_size]
            params, optimizer_state, value = mse_step(params, optimizer_state, x[batch], y[batch])
            losses.append(float(value))
        dev_loss = float(jnp.mean((prediction(params, x[dev])-y[dev])**2))
        if dev_loss < best_loss:
            best_loss, best_params = dev_loss, params
        epoch += 1
        save()
        if epoch == 1 or epoch % 10 == 0:
            emit(dict(stage='supervised', model=kind, epoch=epoch,
                      train_mse=float(np.mean(losses)), dev_mse=dev_loss,
                      best_dev_mse=best_loss))
    fine_optimizer = optax.adam(1e-3)
    if phase == 'supervised':
        params = best_params
        optimizer_state = fine_optimizer.init(params)
        phase = 'physical_finetuning'
        save()
    test_angles = data['angles'][test]
    before_path = folder/'before-finetuning.json'
    if not before_path.exists():
        before_theta = np.asarray(prediction(best_params, x[test]))*scale+center
        summary, arrays = evaluate_coefficients(before_theta, test_angles, config)
        save_json(before_path, summary)
        atomic_npz(folder/'before-finetuning.npz', angles=test_angles, coefficients=before_theta, **arrays)
    loss, _ = physical_functions(config)
    def physical_single(p, angle):
        theta = model.apply(p, (angle/np.pi).reshape(1, 1))[0]*scale+center
        return loss(theta, angle)
    # Accumulate one-example gradients in a loop. A vmap over matrix-exponential
    # reverse histories can consume several GB for 16 x 512 time steps.
    single_gradient = jax.value_and_grad(physical_single)
    @jax.jit
    def fine_step(p, state, angles):
        empty_gradient = jax.tree_util.tree_map(jnp.zeros_like, p)
        def accumulate(carry, angle):
            value_sum, gradient_sum = carry
            value, gradient = single_gradient(p, angle)
            gradient_sum = jax.tree_util.tree_map(jnp.add, gradient_sum, gradient)
            return (value_sum+value, gradient_sum), None
        (value, gradient), _ = jax.lax.scan(accumulate, (jnp.array(0.), empty_gradient), angles)
        gradient = jax.tree_util.tree_map(lambda g: g/len(angles), gradient)
        updates, state = fine_optimizer.update(gradient, state, p)
        return optax.apply_updates(p, updates), state, value/len(angles)
    # Fresh uniform pool is independent of all held-out grid angles. The same
    # deterministic pool is used for all methods; probabilities depend on each
    # current model. It is regenerated identically when resuming.
    pool = np.random.default_rng(args.seed+2).uniform(-np.pi, np.pi, args.pool_size)
    pool_loss = jax.jit(lambda p, angles: jax.lax.map(lambda a: physical_single(p, a), angles))
    while ft_round < args.rounds:
        errors = np.asarray(pool_loss(params, jnp.asarray(pool)))
        weights = sampling_weights(errors, ft_round, args.rounds)
        selected = rng.choice(len(pool), size=(args.batches_per_round, 16), p=weights)
        losses = []
        round_start = time.perf_counter()
        for batch in selected:
            params, optimizer_state, value = fine_step(params, optimizer_state, jnp.asarray(pool[batch]))
            losses.append(float(value))
        ft_round += 1
        save()
        emit(dict(stage='physical_finetuning', model=kind, round=ft_round,
                  pool_mean_infidelity=float(errors.mean()), pool_max_infidelity=float(errors.max()),
                  mean_batch_infidelity=float(np.mean(losses)),
                  round_seconds=time.perf_counter()-round_start))
    final_theta = np.asarray(prediction(params, x[test]))*scale+center
    final = {}
    for segments in (config.segments, 2*config.segments, 4*config.segments):
        fine_config = Config(**{**asdict(config), 'segments': segments})
        summary, arrays = evaluate_coefficients(final_theta, test_angles, fine_config)
        final[str(segments)] = summary
        atomic_npz(folder/f'test-{segments}.npz', angles=test_angles, coefficients=final_theta, **arrays)
    (folder/'model.msgpack').write_bytes(serialization.to_bytes(params))
    atomic_npz(folder/'normalization.npz', center=center, scale=scale)
    result = dict(model=kind, widths=args.widths, experts=(args.experts if kind=='moe' else 5 if kind=='mr' else 1),
        parameters=sum(z.size for z in jax.tree_util.tree_leaves(params)),
        test_samples=len(test), best_dev_normalized_mse=float(best_loss),
        mse_scale_squared=scale**2, before_finetuning=json.loads(before_path.read_text()),
        final=final, seconds=prior_seconds+time.perf_counter()-started,
        selection='Best development MSE, then fixed final fine-tuning round; no test selection.',
        paper_reproduced=False)
    save_json(folder/'metrics.json', result)
    emit(dict(stage='completed_model', **result))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--samples', type=int, default=512)
    parser.add_argument('--segments', type=int, default=512)
    parser.add_argument('--exponential', choices=['pade', 'spectral'], default='pade')
    parser.add_argument('--smoothing-samples', type=int, default=0,
                        help='0: historical 1.8 degree window; 50: published sample count.')
    parser.add_argument('--iterations', type=int, default=1500)
    parser.add_argument('--seed', type=int, default=20261102)
    parser.add_argument('--models', nargs='+', choices=['mlp', 'moe', 'mr'], default=['mlp', 'moe', 'mr'])
    parser.add_argument('--widths', nargs='+', type=int, default=[16, 16])
    parser.add_argument('--experts', type=int, default=5)
    parser.add_argument('--epochs', type=int, default=50)
    parser.add_argument('--batch-size', type=int, default=32)
    parser.add_argument('--rounds', type=int, default=10)
    parser.add_argument('--batches-per-round', type=int, default=25)
    parser.add_argument('--pool-size', type=int, default=512)
    parser.add_argument('--resume', action='store_true')
    args = parser.parse_args()
    if min(args.samples, args.segments, args.iterations, args.epochs, args.batch_size,
           args.rounds, args.batches_per_round, args.pool_size, *args.widths) < 1:
        parser.error('All budgets and widths must be positive.')
    if args.samples < 24:
        parser.error('At least 24 labels required for three nonempty splits.')
    if args.smoothing_samples < 0:
        parser.error('Smoothing sample count cannot be negative.')
    config = Config(segments=args.segments, exponential=args.exponential)
    settings = {key: value for key, value in vars(args).items() if key not in ('output', 'resume')}
    prior_seconds = 0.
    if args.resume:
        run = json.loads((args.output/'run.json').read_text())
        if settings != run['settings'] or run['status'] == 'passed':
            raise ValueError('Cannot change settings or overwrite a completed run.')
        prior_seconds = run.get('seconds', 0.)
    else:
        args.output.mkdir(parents=True, exist_ok=False)
        run = dict(status='running', paper_reproduced=False, command=[sys.executable, *sys.argv],
            scope=f'Reconstructed SNAP neural learning and physical fine-tuning; {args.samples} angles, local architectures.',
            settings=settings, physical_config=asdict(config),
            sources=['https://arxiv.org/abs/2506.03323v1'],
            versions=dict(python=platform.python_version(), jax=jax.__version__, flax=flax.__version__, optax=optax.__version__),
            script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            local_choices=['Uniform midpoint angle grid; deterministic random 80/10/10 split.',
                (f'Truncated {args.smoothing_samples}-sample smoothing after filtering and before splitting; '
                 'even window centered with one extra preceding sample, no padding.' if args.smoothing_samples
                 else 'Truncated 1.8 degree angular smoothing, after filtering and before splitting.'),
                'ReLU MLP widths and selector widths; not named MLP514 or MLP4308.',
                'Angle / pi input, train-only coefficient centering and one global RMS scale.',
                'Fresh fixed angle pool, linear error-proportional to uniform sampling over rounds.',
                'JAX/Flax/Optax rather than TensorFlow; physical units/knots/guess as qudit_snap.py.',
                'No 100-architecture search, knowledge distillation or quantization in this run.'])
    started = time.perf_counter()
    def emit(row):
        run['seconds'] = prior_seconds+time.perf_counter()-started
        row['elapsed_seconds'] = run['seconds']
        with (args.output/'progress.jsonl').open('a') as f:
            f.write(json.dumps(row, allow_nan=False)+'\n')
        if row['stage'] != 'labels' or row['completed'] <= 3 or row['completed'] % 16 == 0:
            print(json.dumps(row, allow_nan=False), flush=True)
        save_json(args.output/'run.json', run)
    save_json(args.output/'run.json', run)
    data = generate_labels(args, config, emit)
    baseline_path = args.output/'label-baselines.json'
    if not baseline_path.exists():
        baseline = {}
        test = data['test']
        for name in ('raw', 'smoothed'):
            baseline[name], arrays = evaluate_coefficients(data[name][test], data['angles'][test], config)
            atomic_npz(args.output/f'{name}-test-labels.npz', angles=data['angles'][test], **arrays)
        save_json(baseline_path, baseline)
    records = [train_model(kind, args, config, data, emit) for kind in args.models]
    metrics = dict(paper_reproduced=False, models=records,
                   accepted_labels=len(data['angles']), rejected_labels=data['rejected'],
                   optimizer_failures=data['optimizer_failures'],
                   splits={key: len(data[key]) for key in ('train', 'dev', 'test')},
                   label_baselines=json.loads(baseline_path.read_text()))
    save_json(args.output/'metrics.json', metrics)
    run.update(status='passed', seconds=prior_seconds+time.perf_counter()-started,
               peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*(1 if sys.platform=='darwin' else 1024))
    save_json(args.output/'run.json', run)


if __name__ == '__main__':
    main()
