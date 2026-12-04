#!/usr/bin/env python3
"""Reproduce Fig. 5c using the fixed author implementation and all shots.

Only the sweep scheduler and random stream injection are local. Shared initial
states, target construction, planning, move evaluation and statistics are upstream.
Author archive recalculation is a separate command and never adds fresh shots.
"""
import argparse
import ast
from concurrent.futures import ProcessPoolExecutor, as_completed
from contextlib import contextmanager
import json
from pathlib import Path
import random
import sys
import time

# Reuse bookkeeping without changing the completed Fig. 4 driver.
from run_atommovr_fig4 import COMMIT, FIELDS, dump, environment, now, seeded_loading, sha
import numpy as np
from atommovr.utils import core
from atommovr.utils.AtomArray import AtomArray
from atommovr.utils.benchmarking import Benchmarking
from atommovr.algorithms.dual_species import InsideOut, NaiveParHung

ALGORITHMS = ['InsideOut', 'NaiveParHung']
SIDES = np.arange(2, 13, 2)
AUTHOR_SHA = '2656cb1bfcdb25d12f70b0776383fc4c589fc6b2efcf818a88897fe3f1b09c0b'


def make_benchmark(shots, points):
    array = AtomArray(n_species=2, shape=[20, 20])
    targets = []
    for point in points:
        side = int(SIDES[point])
        array.generate_target(core.Configurations.SEPARATE, middle_size=[side, side])
        targets.append(array.target.copy())
    return Benchmarking([InsideOut(), NaiveParHung()], sys_sizes=[20],
                        n_shots=shots, n_species=2,
                        target_configs=np.array([targets], dtype='object'))


@contextmanager
def random_streams(seed, point, batch=0):
    """Also seed Python's dual-occupancy resolver used during reloading."""
    state = random.getstate()
    random.seed(int(np.random.SeedSequence([seed, 3, point, batch]).generate_state(1)[0]))
    try:
        with seeded_loading(seed, point + 6 * batch):
            yield
    finally:
        random.setstate(state)


def simulate_point(pool, seed, point, batch=0):
    start = time.perf_counter()
    with random_streams(seed, point, batch):
        bench = make_benchmark(len(pool), [point])
        bench.tweezer_array.params = bench.phys_params_list[0]
        bench.tweezer_array.shape = [20, 20]
        bench.tweezer_array.target = bench.target_configs[0, 0]
        bench.tweezer_array.error_model = bench.error_models_list[0]
        bench.init_config_storage = pool
        results = [dict(zip(FIELDS, bench._run_benchmark_round(
            algo, do_ejection=False, pattern=None, num_rounds=1))) for algo in bench.algos]
    for result in results:
        assert len(result['filling_fraction']) == len(pool)
        assert set(result['n_targets']) == {int(SIDES[point] ** 2)}
        assert np.mean(np.array(result['filling_fraction']) == 1) == result['success_rate']
    return dict(point=point, batch=batch, target_side=int(SIDES[point]),
                shots_per_algorithm=len(pool), results=results,
                wall_seconds=time.perf_counter() - start)


def summarize(fills, times, identity):
    shots = fills.shape[-1]
    counts = np.sum(fills == 1, axis=-1)
    rates = counts / shots
    # Supplemental pointwise binomial Wilson intervals, distinct from paper bars.
    z = 1.959963984540054
    center = (rates + z*z/(2*shots)) / (1 + z*z/shots)
    half = z*np.sqrt(rates*(1-rates)/shots + z*z/(4*shots*shots)) / (1 + z*z/shots)
    return dict(identity=identity, algorithms=ALGORITHMS, target_sides=SIDES,
                n_targets=SIDES**2, shots_per_algorithm_point=shots,
                array_order='algorithm, target, shot (for per-shot arrays)',
                successes=counts, failures=shots-counts, success_rate=rates,
                author_style_error=rates/np.sqrt(shots), mean_success_time_s=times,
                supplemental_wilson95=np.stack([center-half, center+half], axis=-1),
                error_bar_note='Paper success/sqrt(shots) is not a 95% confidence interval',
                time_note='Physical seconds averaged over successes only; not CPU time',
                sufficient_rate_note='Upstream field is checked after moves on aliased storage; not pristine initial supply')


def plot(metrics, path, author=None):
    import matplotlib.pyplot as plt
    rates = np.asarray(metrics['success_rate'])
    shots = metrics['shots_per_algorithm_point']
    fig, ax = plt.subplots(figsize=(8, 5), constrained_layout=True)
    for ai, (label, color) in enumerate(zip(ALGORITHMS, ['#167a79', '#b44837'])):
        ax.errorbar(SIDES**2, rates[ai], yerr=rates[ai]/np.sqrt(shots),
                    color=color, marker='o', capsize=3, label=f'{label} — {metrics["identity"]}')
        if author:
            ar = np.asarray(author['success_rate'])[ai]
            ax.plot(SIDES**2, ar, color=color, ls='--', marker='x', label=f'{label} — author archive')
    ax.set(xlabel='Target atom count N', ylabel='Full target success rate',
           ylim=(-.03, 1.12), xticks=SIDES**2,
           title=f'atommovr Fig. 5c | {shots} shots per method and target')
    ax.grid(alpha=.2)
    ax.legend(loc='lower left', fontsize=8)
    fig.text(.99, .01, 'Bars: success / sqrt(shots), as in paper; not 95% CI', ha='right', fontsize=8)
    fig.savefig(path, dpi=180)
    fig.savefig(path.with_suffix('.pdf'))
    plt.close(fig)


def author_data(args):
    import xarray as xr
    start = time.perf_counter()
    source, out = Path(args.source).resolve(), Path(args.output)
    assert sha(source) == AUTHOR_SHA, 'Unexpected author archive'
    out.mkdir(parents=True, exist_ok=False)
    with xr.open_dataset(source) as ds:
        assert ds['algorithm'].values.tolist() == ALGORITHMS
        fills = np.array([ast.literal_eval(x) for x in ds['filling fraction'].values.ravel()]).reshape(2, 6, 1000)
        targets = np.array([ast.literal_eval(x) for x in ds['n targets'].values.ravel()]).reshape(2, 6, 1000)
        np.testing.assert_array_equal(targets, np.broadcast_to((SIDES**2)[None, :, None], targets.shape))
        np.testing.assert_array_equal(ds['success rate'].values.reshape(2, 6), np.mean(fills == 1, axis=-1))
        times = ds['time'].values.reshape(2, 6)
        sufficient = ds['sufficient rate'].values.reshape(2, 6)
    np.savez_compressed(out/'arrays.npz', filling_fraction=fills, n_targets=targets,
                        success_rate=np.mean(fills == 1, axis=-1), mean_success_time_s=times,
                        sufficient_rate=sufficient)
    metrics = summarize(fills, times, 'author_data_recalculation')
    dump(out/'metrics.json', metrics)
    plot(metrics, out/'figure5c.png')
    dump(out/'run.json', dict(status='passed', exit_code=0, run_format='standalone',
         identity='author_data_recalculation', source_path=str(source), source_sha256=AUTHOR_SHA,
         source_url=f'https://raw.githubusercontent.com/bernienlab/atommovr/{COMMIT}/data/{source.name}',
         upstream_commit=COMMIT, completed_at=now(), wall_seconds=time.perf_counter()-start,
         new_simulation_shots=0, environment=environment(), command=sys.argv))
    print(json.dumps({'output':str(out), 'success_rate':metrics['success_rate'].tolist()}))


def aggregate(out, tasks, shots, author_path=None):
    records = [json.loads((out/'batches'/f'{p}-{b:03d}.json').read_text()) for p, b, _, _ in tasks]
    arrays = {}
    for field in FIELDS[2:6]:
        arrays[field] = np.array([[sum([r['results'][a][field] for r in records if r['point'] == p], [])
                                  for p in range(6)] for a in range(2)])
        assert arrays[field].shape == (2, 6, shots)
    times = np.full((2, 6), np.nan)
    sufficient = np.empty((2, 6))
    for a in range(2):
        for p in range(6):
            rows = [r for r in records if r['point'] == p]
            success_counts = [sum(x == 1 for x in r['results'][a]['filling_fraction']) for r in rows]
            if sum(success_counts):
                times[a, p] = sum(n*r['results'][a]['mean_success_time_s'] for n, r in zip(success_counts, rows) if n)/sum(success_counts)
            sufficient[a, p] = sum(r['shots_per_algorithm']*r['results'][a]['sufficient_rate'] for r in rows)/shots
    metrics = summarize(arrays['filling_fraction'], times, 'fresh_simulation')
    np.savez_compressed(out/'arrays.npz', **arrays, success_rate=metrics['success_rate'],
                        mean_success_time_s=times, sufficient_rate=sufficient)
    dump(out/'metrics.json', metrics)
    plot(metrics, out/'figure5c.png')
    if author_path:
        author = json.loads(Path(author_path).read_text())
        diff = metrics['success_rate'] - np.array(author['success_rate'])
        dump(out/'comparison.json', dict(author_metrics_path=str(Path(author_path).resolve()),
             author_metrics_sha256=sha(author_path), difference_fresh_minus_author=diff,
             mean_absolute_difference=np.mean(abs(diff), axis=1),
             max_absolute_difference=np.max(abs(diff), axis=1),
             note='Descriptive comparison only; no post-hoc reproduction threshold or equivalence test'))
        plot(metrics, out/'comparison.png', author)


def simulate(args):
    out = Path(args.output)
    out.mkdir(parents=True, exist_ok=True)
    (out/'batches').mkdir(exist_ok=True)
    config = dict(shots=args.shots, seed=args.seed, batch_size=args.batch_size,
                  upstream_commit=COMMIT, script_sha256=sha(__file__),
                  helper_sha256=sha(Path(__file__).with_name('run_atommovr_fig4.py')),
                  model=dict(shape=[20,20], n_species=2, loading_prob=.6, target='SEPARATE',
                             sides=SIDES.tolist(), noise='ZeroNoise', rounds=1,
                             check_sufficient_atoms=True, do_ejection=False,
                             AOD_speed_m_s=.1, spacing_m=5e-6, extra_times_s=0))
    if (out/'config.json').exists():
        assert json.loads((out/'config.json').read_text()) == config, 'Resume code/config mismatch'
    else:
        dump(out/'config.json', config)
    pool_path = out/'initial-pool.npy'
    if not pool_path.exists():
        np.save(pool_path, core.generate_random_init_configs(args.shots, .6, 20, n_species=2,
                rng=np.random.default_rng(np.random.SeedSequence([args.seed, 0]))))
    pool = np.load(pool_path, allow_pickle=False)
    counts = pool.sum(axis=(1,2))
    assert pool.shape == (args.shots,20,20,2) and np.all(pool.sum(axis=-1) <= 1)
    tasks = [(p,b,lo,min(lo+args.batch_size,args.shots)) for p in range(6)
             for b,lo in enumerate(range(0,args.shots,args.batch_size))]
    done = [t for t in tasks if (out/'batches'/f'{t[0]}-{t[1]:03d}.json').exists()]
    run = dict(status='running', exit_code=None, run_format='standalone', identity='fresh_simulation',
               started_at=now(), command=sys.argv, config=config, workers=args.workers,
               environment=environment(), python=sys.version, initial_pool_sha256=sha(pool_path),
               initial_species_counts=counts, initial_total_insufficient_by_target=[int(np.sum(counts.sum(axis=1)<n*n)) for n in SIDES],
               initial_species_insufficient_by_target=[int(np.sum(np.any(counts<n*n//2,axis=1))) for n in SIDES],
               rng='Initial SeedSequence([master,0]); reload numpy [master,1,point+6*batch]; Python random seeded by SeedSequence([master,3,point,batch])',
               rng_adapter='core._coerce_rng(None) seeded in worker; upstream files unchanged',
               requested_evaluations=12*args.shots, resumed_batches=len(done))
    start = time.perf_counter()
    dump(out/'run.json',run)
    try:
        with ProcessPoolExecutor(max_workers=args.workers) as executor:
            futures = {executor.submit(simulate_point,pool[lo:hi],args.seed,p,b):(p,b,lo,hi)
                       for p,b,lo,hi in tasks if (p,b,lo,hi) not in done}
            for future in as_completed(futures):
                p,b,lo,hi = futures[future]
                result = future.result()
                result.update(shot_start=lo, shot_stop=hi)
                dump(out/'batches'/f'{p}-{b:03d}.json',result)
                done.append((p,b,lo,hi))
                run.update(completed_batches=len(done), completed_evaluations=sum(2*(t[3]-t[2]) for t in done),
                           last_update=now(), invocation_wall_seconds=time.perf_counter()-start)
                dump(out/'run.json',run)
                print(f'{len(done)}/{len(tasks)} batches; N={SIDES[p]**2}; batch={b}; '
                      f'{result["wall_seconds"]:.1f}s; elapsed={run["invocation_wall_seconds"]:.1f}s',flush=True)
        aggregate(out,tasks,args.shots,args.author_metrics)
        run.update(status='passed',exit_code=0,completed_at=now(),invocation_wall_seconds=time.perf_counter()-start)
        dump(out/'run.json',run)
    except BaseException as exc:
        run.update(status='failed',exit_code=1,error=repr(exc),last_update=now())
        dump(out/'run.json',run)
        raise


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest='mode',required=True)
    a = sub.add_parser('author-data')
    a.add_argument('--source',required=True)
    a.add_argument('--output',required=True)
    a.set_defaults(func=author_data)
    s = sub.add_parser('simulate')
    s.add_argument('--output',required=True)
    s.add_argument('--shots',type=int,default=1000)
    s.add_argument('--seed',type=int,default=20261107)
    s.add_argument('--workers',type=int,default=6)
    s.add_argument('--batch-size',type=int,default=50)
    s.add_argument('--author-metrics')
    s.set_defaults(func=simulate)
    args=p.parse_args()
    if args.mode=='simulate' and min(args.shots,args.workers,args.batch_size)<1:
        p.error('shots, workers and batch-size must be positive')
    args.func(args)


if __name__=='__main__':
    main()
