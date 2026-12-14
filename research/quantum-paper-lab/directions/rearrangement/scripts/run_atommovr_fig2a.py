#!/usr/bin/env python3
"""AtomMovr Fig. 2a. Run the public BCv2 sweep with a shared loading pool."""
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import json
from pathlib import Path
import sys
import time
import warnings

from run_atommovr_fig4 import (BCv2, Benchmarking, COMMIT, FIELDS, UniformVacuumTweezerError,
                               core, dump, environment, now, np, seeded_loading, sha)

SIDES = tuple(range(8, 89, 8))
TARGETS = (36, 144, 324, 576, 900, 1369, 1849, 2401, 3025, 3721, 4624)
LIFETIMES = (10, 100, 1000, 10000)


def benchmark(side, lifetime, shots, seed, batch_id):
    loss = UniformVacuumTweezerError(
        lifetime=lifetime, pickup_time=200e-6, putdown_time=200e-6,
        accel_time=12.5e-6, decel_time=12.5e-6, pickup_fail_rate=0, putdown_fail_rate=0,
        seed=np.random.SeedSequence([seed, 2, batch_id]))
    return Benchmarking(algos=[BCv2()], target_configs=[core.Configurations.MIDDLE_FILL],
                        error_models_list=[loss], sys_sizes=[side], n_shots=shots,
                        phys_params_list=[core.PhysicalParams(AOD_speed=.2, spacing=5e-6)])


def simulate(pool, side, lifetime, seed, batch_id):
    bench = benchmark(side, lifetime, len(pool), seed, batch_id)
    bench.tweezer_array.params = bench.phys_params_list[0]
    bench.tweezer_array.error_model = bench.error_models_list[0]
    bench.tweezer_array.shape = [side, side]
    bench.init_config_storage = pool
    with seeded_loading(seed, batch_id), warnings.catch_warnings():
        # The native benchmark averages an empty time list when no shot succeeds.
        warnings.filterwarnings('ignore', 'Mean of empty slice', RuntimeWarning)
        warnings.filterwarnings('ignore', 'invalid value encountered in scalar divide', RuntimeWarning)
        result = dict(zip(FIELDS, bench._run_benchmark_round(bench.algos[0],
                          pattern=core.Configurations.MIDDLE_FILL, num_rounds=1)))
    n = TARGETS[SIDES.index(side)]
    fractions = np.array(result['filling_fraction'])
    assert fractions.size == len(pool) and set(result['n_targets']) == {n}
    vacancies = np.rint((1 - fractions) * n).astype(int)
    assert np.all((vacancies >= 0) & (vacancies <= n))
    np.testing.assert_allclose(fractions, (n - vacancies) / n, rtol=0, atol=1e-14)
    assert (vacancies == 0).mean() == result['success_rate']
    return vacancies


def run_batch(pool_path, side, lifetime, seed, first, count):
    pool = np.load(pool_path, mmap_mode='r')[first:first+count]
    batch_id = (first * len(SIDES) + SIDES.index(side)) * len(LIFETIMES) + LIFETIMES.index(lifetime)
    return dict(side=side, lifetime_s=lifetime, first_shot=first,
                vacancies=simulate(pool, side, lifetime, seed, batch_id))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--seed', type=int, default=20261210)
    parser.add_argument('--shots', type=int, default=500)
    parser.add_argument('--batch-size', type=int, default=10)
    parser.add_argument('--workers', type=int, default=10)
    args = parser.parse_args()
    if min(args.workers, args.shots, args.batch_size) < 1 or args.seed < 0:
        parser.error('Positive counts and a nonnegative seed required.')
    out = args.output
    batches = out / 'batches'
    batches.mkdir(parents=True, exist_ok=True)
    config = dict(commit=COMMIT, algorithm='BCv2', reservoir_sides=list(SIDES), target_sites=list(TARGETS),
                  lifetimes_s=list(LIFETIMES), loading_prob=.6, target='MIDDLE_FILL', rounds=1,
                  aod_speed_m_s=.2, spacing_m=5e-6, pickup_s=200e-6, putdown_s=200e-6,
                  accel_s=12.5e-6, decel_s=12.5e-6, operation_error_probability=0,
                  seed=args.seed, shots_per_point=args.shots, batch_size=args.batch_size,
                  runner_sha256=sha(__file__), shared_helper_sha256=sha(Path(__file__).with_name('run_atommovr_fig4.py')))
    cfg = out / 'config.json'
    if cfg.exists() and json.loads(cfg.read_text()) != config:
        parser.error('This output already contains a different configuration.')
    dump(cfg, config)
    pool_path = out / 'initial-pool.npy'
    if not pool_path.exists():
        pool = core.generate_random_init_configs(args.shots, load_prob=.6, max_sys_size=max(SIDES),
            n_species=1, rng=np.random.default_rng(np.random.SeedSequence([args.seed, 0])))
        np.save(pool_path, np.asarray(pool))
    run = dict(status='running', exit_code=None, run_format='standalone', identity='fresh_simulation',
               paper_reproduced=False, started_at=now(), command=[sys.executable, *sys.argv],
               environment=environment(), python=sys.version, workers=args.workers,
               initial_pool_sha256=sha(pool_path), completed_evaluations=0,
               requested_evaluations=len(SIDES)*len(LIFETIMES)*args.shots)
    begin = time.monotonic()
    dump(out / 'run.json', run)
    vacancies = np.full((len(SIDES), len(LIFETIMES), args.shots), -1, dtype=np.int16)
    def collect(result, key):
        i, j, first, count = key
        assert (result['side'], result['lifetime_s'], result['first_shot']) == (SIDES[i], LIFETIMES[j], first)
        values = np.asarray(result['vacancies'])
        assert values.shape == (count,) and np.all((values >= 0) & (values <= TARGETS[i]))
        vacancies[i, j, first:first+count] = values
        run['completed_evaluations'] += count
    try:
        with ProcessPoolExecutor(max_workers=args.workers) as executor:
            jobs = {}
            for first in range(0, args.shots, args.batch_size):
                count = min(args.batch_size, args.shots-first)
                for i in reversed(range(len(SIDES))):
                    for j, lifetime in enumerate(LIFETIMES):
                        path = batches / f's{SIDES[i]}-t{lifetime}-{first:04d}.json'
                        key = (i, j, first, count)
                        if path.exists():
                            collect(json.loads(path.read_text()), key)
                        else:
                            job = executor.submit(run_batch, pool_path, SIDES[i], lifetime, args.seed, first, count)
                            jobs[job] = (key, path)
            for job in as_completed(jobs):
                key, path = jobs[job]
                result = job.result()
                collect(result, key)
                dump(path, result)
                run.update(last_update=now(), elapsed_s=time.monotonic()-begin)
                dump(out / 'run.json', run)
                if run['completed_evaluations'] % 1000 == 0:
                    print(f"{run['completed_evaluations']}/{run['requested_evaluations']}", flush=True)
        assert np.all(vacancies >= 0) and run['completed_evaluations'] == vacancies.size
        np.savez_compressed(out / 'shots.npz', sides=SIDES, lifetimes_s=LIFETIMES,
                            target_sites=TARGETS, vacancies=vacancies)
        run.update(status='passed', exit_code=0, completed_at=now(), elapsed_s=time.monotonic()-begin)
    except BaseException as exc:
        run.update(status='failed', exit_code=1, last_update=now(), error=repr(exc))
        raise
    finally:
        dump(out / 'run.json', run)


if __name__ == '__main__':
    main()
