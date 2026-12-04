#!/usr/bin/env python3
"""Fig. 4 with fixed upstream atommovr; author data and fresh shots stay separate."""
import argparse
import ast
from concurrent.futures import ProcessPoolExecutor, as_completed
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import sys
import time
from unittest.mock import patch

# Avoid hidden numerical-library thread pools in each simulation worker.
for _key in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[_key] = '1'
os.environ.setdefault('MPLBACKEND', 'Agg')
os.environ.setdefault('MPLCONFIGDIR', '/tmp/atommovr-mpl-cache')
import numpy as np
from atommovr.algorithms.single_species import Hungarian, BCv2
from atommovr.utils import core
from atommovr.utils.benchmarking import Benchmarking
from atommovr.utils.errormodels import UniformVacuumTweezerError

COMMIT = 'cca2553985bb9d81b19cae9b83074df4816502f9'
AUTHOR_SHA = '5bc6959de8778bd063c6343e9c6eb761ce0499d62bb85cefd1cedcfcda0910d9'
ERRORS = np.logspace(-3.301, -2.301, 20)[::-1]
LIFETIMES = np.logspace(.301, 2.301, 20)
ALGORITHMS = ['Hungarian', 'Balance & Compact']
FIELDS = ['success_rate', 'mean_success_time_s', 'filling_fraction',
          'wrong_places', 'atoms_in_array', 'n_targets', 'sufficient_rate']


def now():
    return datetime.now(timezone.utc).isoformat()


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def dump(path, data):
    """Atomic JSON replacement; non-finite means become explicit nulls."""
    def clean(v):
        if isinstance(v, dict):
            return {k: clean(x) for k, x in v.items()}
        if isinstance(v, (list, tuple)):
            return [clean(x) for x in v]
        if isinstance(v, np.ndarray):
            return clean(v.tolist())
        if isinstance(v, np.generic):
            return clean(v.item())
        if isinstance(v, float) and not np.isfinite(v):
            return None
        return v
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(clean(data), indent=2, ensure_ascii=False, allow_nan=False) + '\n')
    tmp.replace(path)


@contextmanager
def seeded_loading(seed, point):
    """Supply upstream's missing default resampling RNG, without changing physics."""
    rng = np.random.default_rng(np.random.SeedSequence([seed, 1, point]))
    with patch.object(core, '_coerce_rng', lambda supplied: rng if supplied is None else supplied):
        yield


def make_benchmark(shots, seed, point):
    ei, li = divmod(point, 20)
    model = UniformVacuumTweezerError(
        pickup_fail_rate=ERRORS[ei] / 2, putdown_fail_rate=ERRORS[ei] / 2,
        lifetime=LIFETIMES[li], pickup_time=200e-6, putdown_time=200e-6,
        accel_time=12.5e-6, decel_time=12.5e-6,
        seed=np.random.SeedSequence([seed, 2, point]),
    )
    return Benchmarking(
        [Hungarian(), BCv2()], sys_sizes=[16],
        target_configs=[core.Configurations.MIDDLE_FILL], error_models_list=[model],
        phys_params_list=[core.PhysicalParams(AOD_speed=.2, spacing=5e-6)],
        n_shots=shots, n_species=1, check_sufficient_atoms=True,
    )


def simulate_point(pool, seed, point):
    start = time.perf_counter()
    with seeded_loading(seed, point):
        bench = make_benchmark(len(pool), seed, point)
        bench.tweezer_array.params = bench.phys_params_list[0]
        bench.tweezer_array.shape = [16, 16]
        bench.tweezer_array.error_model = bench.error_models_list[0]
        bench.init_config_storage = pool
        results = [dict(zip(FIELDS, bench._run_benchmark_round(
            algo, do_ejection=False, pattern=core.Configurations.MIDDLE_FILL,
            num_rounds=1))) for algo in bench.algos]
    for result in results:
        assert len(result['filling_fraction']) == len(pool)
        assert set(result['n_targets']) == {144}
        assert np.mean(np.array(result['filling_fraction']) == 1) == result['success_rate']
    ei, li = divmod(point, 20)
    return dict(point=point, tweezer_error=ERRORS[ei], lifetime_s=LIFETIMES[li],
                shots_per_algorithm=len(pool), algorithms=ALGORITHMS,
                results=results, wall_seconds=time.perf_counter() - start)


def environment():
    return {name: importlib.metadata.version(name) for name in
            ['atommovr', 'numpy', 'scipy', 'matplotlib', 'xarray', 'pandas']}


def summarize(rates, times, shots, identity):
    ratio = np.divide(rates[0], rates[1], out=np.full((20, 20), np.nan), where=rates[1] != 0)
    return dict(identity=identity, algorithms=ALGORITHMS, shots_per_algorithm_point=shots,
                tweezer_errors=ERRORS, vacuum_lifetimes_s=LIFETIMES,
                array_order='algorithm, tweezer_error_index, lifetime_index',
                success_rate=rates, mean_success_time_s=times, ratio_h_over_bc=ratio,
                linecut_lifetime_index=8, linecut_lifetime_s=LIFETIMES[8],
                linecut_ratio=ratio[:, 8], linecut_author_style_error=ratio[:, 8] / np.sqrt(shots),
                success_rate_range=[[np.nanmin(r), np.nanmax(r)] for r in rates],
                grid_points_higher={'Hungarian': int(np.sum(ratio > 1)),
                                    'Balance & Compact': int(np.sum(ratio < 1)),
                                    'ties': int(np.sum(ratio == 1))},
                error_bar_note='Original ratio/sqrt(shots), not a 95% confidence interval',
                time_note='Mean physical rearrangement seconds among successes only; not CPU time')


def plot(rates, output, title, shots):
    import matplotlib.pyplot as plt
    from matplotlib.colors import TwoSlopeNorm
    from matplotlib.ticker import NullFormatter
    from scipy.ndimage import gaussian_filter
    ratio = rates[0] / rates[1]
    fig, axs = plt.subplots(2, 2, figsize=(11, 8), constrained_layout=True)
    for ax, matrix, label in zip(axs.flat[:3], [rates[0], rates[1], ratio],
                                 ['Hungarian success rate', 'Balance & Compact success rate', 'rH / rBC']):
        norm = TwoSlopeNorm(vmin=0, vcenter=1, vmax=max(1.01, float(np.nanmax(ratio)))) if label == 'rH / rBC' else None
        kwargs = {'norm': norm} if norm else {'vmin': 0, 'vmax': 1}
        im = ax.pcolormesh(ERRORS * 100, LIFETIMES, matrix.T, shading='auto', cmap='RdBu', **kwargs)
        fig.colorbar(im, ax=ax)
        ax.set(xscale='log', yscale='log', xlabel='Tweezer error [%]', ylabel='Lifetime [s]', title=label)
        ax.set_xlim(ERRORS[-1] * 100, ERRORS[0] * 100)
        ax.set_ylim(LIFETIMES[0], LIFETIMES[-1])
        if label == 'rH / rBC':
            con = ax.contour(ERRORS * 100, LIFETIMES, gaussian_filter(matrix.T, 1),
                             levels=[.75, 1, 1.25], colors='k', linewidths=.8)
            ax.clabel(con, fontsize=8)
            ax.axhline(LIFETIMES[8], color='#208d58', linestyle='-.')
    ax = axs[1, 1]
    ax.errorbar(ERRORS * 100, ratio[:, 8], yerr=ratio[:, 8] / np.sqrt(shots), fmt='v-', color='#208d58', ms=4)
    ax.axhline(1, color='k', linestyle='--', linewidth=.8)
    ax.set(xscale='log', xlabel='Tweezer error [%]', ylabel='rH / rBC',
           title=f'Lifetime = {LIFETIMES[8]:.2f} s; bars = ratio / sqrt({shots})')
    for ax in axs.flat:
        ax.set_xticks([.05, .1, .5], labels=['0.05', '0.1', '0.5'])
        ax.xaxis.set_minor_formatter(NullFormatter())
    fig.suptitle(title, fontsize=14)
    fig.savefig(output, dpi=180)
    fig.savefig(output.with_suffix('.pdf'))
    plt.close(fig)


def author_data(args):
    import xarray as xr
    start = time.perf_counter()
    source = Path(args.source).resolve()
    assert sha(source) == AUTHOR_SHA, 'Unexpected author data version'
    out = Path(args.output)
    out.mkdir(parents=True, exist_ok=False)
    with xr.open_dataset(source) as ds:
        assert ds['algorithm'].values.tolist() == ALGORITHMS
        rates = ds['success rate'].values[:, 0, 0, :, 0, 0].reshape(2, 20, 20)
        times = ds['time'].values[:, 0, 0, :, 0, 0].reshape(2, 20, 20)
        fills = np.array([ast.literal_eval(x) for x in ds['filling fraction'].values.ravel()]).reshape(2, 20, 20, 400)
        targets = np.array([ast.literal_eval(x) for x in ds['n targets'].values.ravel()])
        assert targets.shape == (800, 400) and np.all(targets == 144)
        np.testing.assert_array_equal(rates, np.mean(fills == 1, axis=-1))
        sufficient = ds['sufficient rate'].values[:, 0, 0, :, 0, 0].reshape(2, 20, 20)
    np.savez_compressed(out / 'arrays.npz', success_rate=rates, mean_success_time_s=times,
                        filling_fraction=fills, sufficient_rate=sufficient)
    dump(out / 'metrics.json', summarize(rates, times, 400, 'author_data_recalculation'))
    plot(rates, out / 'figure4.png', 'atommovr Fig. 4 — author archived data', 400)
    dump(out / 'run.json', dict(status='passed', exit_code=0, run_format='standalone',
         identity='author_data_recalculation', source_path=str(source), source_sha256=AUTHOR_SHA,
         upstream_commit=COMMIT, completed_at=now(), wall_seconds=time.perf_counter()-start,
         new_simulation_shots=0, environment=environment(), command=sys.argv))
    print(json.dumps({'output': str(out), 'author_rates_match_per_shot_fills': True}))


def simulate(args):
    out = Path(args.output)
    out.mkdir(parents=True, exist_ok=True)
    (out / 'points').mkdir(exist_ok=True)
    config = dict(shots=args.shots, seed=args.seed, points=args.points, upstream_commit=COMMIT,
                  script_sha256=sha(__file__))
    config_path = out / 'config.json'
    if config_path.exists():
        assert json.loads(config_path.read_text()) == config, 'Resume configuration/code mismatch'
    else:
        dump(config_path, config)
    pool_path = out / 'initial-pool.npy'
    if not pool_path.exists():
        pool = core.generate_random_init_configs(args.shots, load_prob=.6, max_sys_size=16,
                    n_species=1, rng=np.random.default_rng(np.random.SeedSequence([args.seed, 0])))
        np.save(pool_path, pool)
    pool = np.load(pool_path, allow_pickle=False)
    run = dict(status='running', run_format='standalone', exit_code=None,
               identity='fresh_simulation', started_at=now(), command=sys.argv, config=config,
               workers=args.workers, environment=environment(), python=sys.version,
               initial_pool_sha256=sha(pool_path), initial_pool_insufficient=int(np.sum(pool.reshape(args.shots, -1).sum(axis=1) < 144)),
               rng='SeedSequence([master, 0]) initial; [master, 1, point] loading; [master, 2, point] losses',
               rng_adapter='Only core._coerce_rng(None) gets seeded resampling stream; upstream files unchanged',
               requested_evaluations=len(args.points)*2*args.shots)
    start = time.perf_counter()
    done = [p for p in args.points if (out / 'points' / f'{p:03d}.json').exists()]
    run['resumed_points'] = len(done)
    dump(out / 'run.json', run)
    try:
        with ProcessPoolExecutor(max_workers=args.workers) as executor:
            futures = {executor.submit(simulate_point, pool, args.seed, p): p for p in args.points if p not in done}
            for future in as_completed(futures):
                point = futures[future]
                result = future.result()
                dump(out / 'points' / f'{point:03d}.json', result)
                done.append(point)
                run.update(completed_points=len(done), completed_evaluations=len(done)*2*args.shots,
                           last_update=now(), invocation_wall_seconds=time.perf_counter()-start)
                dump(out / 'run.json', run)
                print(f'{len(done)}/{len(args.points)} points; last {point}; {result["wall_seconds"]:.1f}s; '
                      f'elapsed {run["invocation_wall_seconds"]:.1f}s', flush=True)
        if args.points == list(range(400)):
            aggregate(out)
        run.update(status='passed', exit_code=0, completed_at=now(),
                   completed_points=len(done), completed_evaluations=len(done)*2*args.shots,
                   invocation_wall_seconds=time.perf_counter()-start)
        dump(out / 'run.json', run)
    except BaseException as exc:
        run.update(status='failed', exit_code=1, error=repr(exc), last_update=now())
        dump(out / 'run.json', run)
        raise


def aggregate(out):
    records = [json.loads((out / 'points' / f'{p:03d}.json').read_text()) for p in range(400)]
    shots = records[0]['shots_per_algorithm']
    assert all(r['shots_per_algorithm'] == shots for r in records)
    rates = np.array([[r['results'][a]['success_rate'] for r in records] for a in range(2)]).reshape(2,20,20)
    times = np.array([[r['results'][a]['mean_success_time_s'] for r in records] for a in range(2)], dtype=float).reshape(2,20,20)
    np.savez_compressed(out / 'arrays.npz', success_rate=rates, mean_success_time_s=times)
    dump(out / 'metrics.json', summarize(rates, times, shots, 'fresh_simulation'))
    plot(rates, out / 'figure4.png', f'atommovr Fig. 4 — fresh simulation ({shots} shots / point)', shots)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest='mode', required=True)
    a = sub.add_parser('author-data')
    a.add_argument('--source', required=True)
    a.add_argument('--output', required=True)
    a.set_defaults(func=author_data)
    s = sub.add_parser('simulate')
    s.add_argument('--output', required=True)
    s.add_argument('--shots', type=int, default=400)
    s.add_argument('--seed', type=int, default=20261106)
    s.add_argument('--workers', type=int, default=6)
    s.add_argument('--points', type=int, nargs='+', default=list(range(400)))
    s.set_defaults(func=simulate)
    args = p.parse_args()
    if args.mode == 'simulate':
        if args.shots < 1 or args.workers < 1 or len(set(args.points)) != len(args.points) or any(not 0 <= v < 400 for v in args.points):
            p.error('Positive shots/workers and unique points in [0, 399] required')
    args.func(args)


if __name__ == '__main__':
    main()
