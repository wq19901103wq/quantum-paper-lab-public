#!/usr/bin/env python3
"""Rerun the three round limits of AtomMovr Fig. 2b with a common loading pool."""
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import json
from pathlib import Path
import sys
import time
import warnings

from run_atommovr_fig4 import (
    COMMIT, FIELDS, Benchmarking, Hungarian, UniformVacuumTweezerError,
    core, dump, environment, now, np, seeded_loading, sha,
)

ROUND_LIMITS = (1, 2, 3)
TARGET_SITES = 36 * 36


def run_batch(pool, seed, start, rounds):
    # Seed independent loss histories for different batches and round limits.
    loss_seed = np.random.SeedSequence([seed, 2, start, rounds])
    model = UniformVacuumTweezerError(
        lifetime=15, pickup_time=200e-6, putdown_time=200e-6,
        accel_time=12.5e-6, decel_time=12.5e-6, pickup_fail_rate=0,
        putdown_fail_rate=0, accel_fail_rate=0, decel_fail_rate=0, seed=loss_seed,
    )
    params = core.PhysicalParams(AOD_speed=.2, spacing=5e-6, middle_size=[36, 36])
    target = core.Configurations.MIDDLE_FILL
    bench = Benchmarking(algos=[Hungarian()], target_configs=[target],
                         error_models_list=[model], phys_params_list=[params],
                         sys_sizes=[50], rounds_list=[rounds], n_shots=len(pool))
    bench.tweezer_array.params = params
    bench.tweezer_array.error_model = model
    bench.tweezer_array.shape = [50, 50]
    bench.init_config_storage = pool
    with seeded_loading(seed, 3 * start + rounds), warnings.catch_warnings():
        # Upstream takes the mean of success times even for all-incomplete batches.
        warnings.filterwarnings('ignore', 'Mean of empty slice', RuntimeWarning)
        warnings.filterwarnings('ignore', 'invalid value encountered in scalar divide', RuntimeWarning)
        result = dict(zip(FIELDS, bench._run_benchmark_round(
            bench.algos[0], pattern=target, num_rounds=rounds)))
    fractions = np.array(result['filling_fraction'])
    assert len(fractions) == len(pool) and set(result['n_targets']) == {TARGET_SITES}
    assert np.all((fractions >= 0) & (fractions <= 1))
    assert np.allclose(fractions * TARGET_SITES, np.rint(fractions * TARGET_SITES))
    assert np.mean(fractions == 1) == result['success_rate']
    return dict(first_shot=start, num_rounds=rounds, **result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--seed', type=int, default=20261210)
    parser.add_argument('--shots', type=int, default=1000)
    parser.add_argument('--batch-size', type=int, default=10)
    parser.add_argument('--workers', type=int, default=10)
    args = parser.parse_args()
    if min(args.workers, args.shots, args.batch_size) < 1 or args.seed < 0:
        parser.error('Positive counts and a nonnegative seed required.')
    out = args.output
    batches = out / 'batches'
    batches.mkdir(parents=True, exist_ok=True)
    config = dict(commit=COMMIT, algorithm='Hungarian', loading_prob=.6, reservoir_side=50,
                  target_side=36, round_limits=list(ROUND_LIMITS), lifetime_s=15,
                  aod_speed_m_s=.2, spacing_m=5e-6, pickup_s=200e-6, putdown_s=200e-6,
                  accel_s=12.5e-6, decel_s=12.5e-6, operation_error_probability=0,
                  seed=args.seed, shots_per_round_limit=args.shots, batch_size=args.batch_size,
                  runner_sha256=sha(__file__), shared_helper_sha256=sha(Path(__file__).with_name('run_atommovr_fig4.py')))
    cfg = out / 'config.json'
    if cfg.exists() and json.loads(cfg.read_text()) != config:
        parser.error('This output already contains a different configuration.')
    dump(cfg, config)
    pool = np.asarray(core.generate_random_init_configs(args.shots, load_prob=.6, max_sys_size=50,
        n_species=1, rng=np.random.default_rng(np.random.SeedSequence([args.seed, 0]))))
    np.savez_compressed(out / 'initial-pool.npz', occupancy=pool)
    run = dict(status='running', exit_code=None, run_format='standalone', identity='fresh_simulation',
               paper_reproduced=False, scope='AtomMovr Fig. 2b, final filling fraction by round limit',
               started_at=now(), command=[sys.executable, *sys.argv], workers=args.workers,
               python=sys.version, environment=environment(), initial_pool_sha256=sha(out / 'initial-pool.npz'),
               completed_evaluations=0)
    begin = time.monotonic()
    dump(out / 'run.json', run)
    counts = []
    try:
        with ProcessPoolExecutor(max_workers=args.workers) as executor:
            jobs = {}
            for start in range(0, len(pool), args.batch_size):
                chunk = pool[start:start + args.batch_size]
                for rounds in ROUND_LIMITS:
                    path = batches / f'r{rounds}-{start:04d}.json'
                    counts.append((rounds, start, len(chunk), path))
                    if path.exists():
                        run['completed_evaluations'] += len(chunk)
                    else:
                        jobs[executor.submit(run_batch, chunk, args.seed, start, rounds)] = path
            for i, job in enumerate(as_completed(jobs), 1):
                result = job.result()
                dump(jobs[job], result)
                run['completed_evaluations'] += len(result['filling_fraction'])
                run.update(last_update=now(), elapsed_s=time.monotonic()-begin)
                dump(out / 'run.json', run)
                if i % 15 == 0 or i == len(jobs):
                    print(f"{run['completed_evaluations']}/{3 * args.shots} evaluations", flush=True)
        fractions = np.empty((3, args.shots))
        targets = np.empty(fractions.shape, dtype=int)
        for rounds, start, n, path in counts:
            result = json.loads(path.read_text())
            assert (result['num_rounds'], result['first_shot'], len(result['filling_fraction'])) == (rounds, start, n)
            idx = (rounds - 1, slice(start, start + n))
            fractions[idx] = result['filling_fraction']
            targets[idx] = result['n_targets']
        assert np.all(targets == TARGET_SITES) and run['completed_evaluations'] == fractions.size
        np.savez_compressed(out / 'shots.npz', round_limits=ROUND_LIMITS, filling_fraction=fractions,
                            n_targets=targets, vacancies=np.rint(targets*(1-fractions)).astype(int))
        run.update(status='passed', exit_code=0, completed_at=now(), elapsed_s=time.monotonic()-begin)
    except BaseException as exc:
        run.update(status='failed', exit_code=1, last_update=now(), error=repr(exc))
        raise
    finally:
        dump(out / 'run.json', run)


if __name__ == '__main__':
    main()
