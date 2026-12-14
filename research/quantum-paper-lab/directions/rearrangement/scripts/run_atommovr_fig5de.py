"""AtomMovr Fig. 5d/e. Share each loading pool across the six author curves."""
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import json
from pathlib import Path
import sys
import time
import warnings
from unittest.mock import patch

from run_atommovr_fig4 import Benchmarking, COMMIT, FIELDS, core, dump, environment, now, np, sha
from atommovr.algorithms.dual_species import InsideOut, NaiveParHung
from atommovr.utils.AtomArray import AtomArray
from atommovr.utils.errormodels import ZeroNoise

PROBS = [.1, .2, .225, .25, .275, .3, .4, .5, .6, .7, .8, .85, .9, .925, .95, .975, 1.]
LAYOUTS = ['CHECKERBOARD', 'ZEBRA_HORIZONTAL', 'SEPARATE']
ALGOS = ['InsideOut', 'NaiveParHung']


def benchmark(prob, shots):
    array = AtomArray(n_species=2, shape=[20, 20])
    targets = []
    for name in LAYOUTS:
        array.generate_target(getattr(core.Configurations, name), middle_size=[10, 10])
        assert list(array.target.sum(axis=(0, 1))) == [50, 50]
        targets.append(array.target.copy())
    return Benchmarking([InsideOut(), NaiveParHung()], sys_sizes=[20], n_species=2,
                        n_shots=shots, phys_params_list=[core.PhysicalParams(loading_prob=prob, AOD_speed=.2)],
                        error_models_list=[ZeroNoise(200e-6, 200e-6, 12.5e-6, 12.5e-6)],
                        target_configs=np.array([targets], dtype=object), check_sufficient_atoms=False)


def run_batch(pool_path, point, start, stop):
    pool = np.load(pool_path, mmap_mode='r')[point, start:stop]
    bench = benchmark(PROBS[point], len(pool))
    bench.init_config_storage = pool
    array = bench.tweezer_array
    array.params = bench.phys_params_list[0]
    array.shape = [20, 20]
    array.error_model = bench.error_models_list[0]
    evaluate = array.evaluate_moves
    results = []
    for layout in range(len(LAYOUTS)):
        array.target = bench.target_configs[0, layout]
        for algo in bench.algos:
            shot_times = []

            def timed_moves(move_list):
                result = evaluate(move_list)
                shot_times.append(float(result[0]))
                return result

            with patch.object(array, 'evaluate_moves', timed_moves), warnings.catch_warnings():
                warnings.filterwarnings('ignore', 'Mean of empty slice', RuntimeWarning)
                warnings.filterwarnings('ignore', 'invalid value encountered in scalar divide', RuntimeWarning)
                fields = dict(zip(FIELDS, bench._run_benchmark_round(algo, num_rounds=1)))
            fills = np.array(fields['filling_fraction'])
            success = fills == 1
            times = np.asarray(shot_times)
            assert fills.shape == times.shape == (stop-start,)
            assert set(fields['n_targets']) == {100} and np.isfinite(times).all()
            assert success.mean() == fields['success_rate']
            if success.any():
                np.testing.assert_allclose(times[success].mean(), fields['mean_success_time_s'])
            results.append(dict(filled=np.rint(100*fills).astype(int), time_s=times,
                                sufficient_count=round(fields['sufficient_rate']*len(pool))))
    return dict(point=point, start=start, stop=stop, results=results)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--shots', type=int, default=400)
    parser.add_argument('--workers', type=int, default=10)
    parser.add_argument('--batch-size', type=int, default=10)
    parser.add_argument('--seed', type=int, default=20261210)
    args = parser.parse_args()
    if min(args.shots, args.workers, args.batch_size) < 1 or args.seed < 0:
        parser.error('Positive counts and a nonnegative seed required.')
    out = args.output
    batches = out/'batches'
    batches.mkdir(parents=True, exist_ok=True)
    config = dict(upstream_commit=COMMIT, probabilities=PROBS, layouts=LAYOUTS, algorithms=ALGOS,
                  reservoir=[20, 20], target_sites_per_species=[50, 50], target_shape=[10, 10],
                  noise='ZeroNoise', rounds=1, check_sufficient_atoms=False, do_ejection=False,
                  AOD_speed_m_s=.2, spacing_m=5e-6, pickup_s=.0002, putdown_s=.0002,
                  accel_s=.0000125, decel_s=.0000125, seed=args.seed, shots_per_cell=args.shots,
                  batch_size=args.batch_size, runner_sha256=sha(__file__),
                  helper_sha256=sha(Path(__file__).with_name('run_atommovr_fig4.py')))
    if (out/'config.json').exists() and json.loads((out/'config.json').read_text()) != config:
        parser.error('Output belongs to a different configuration.')
    dump(out/'config.json', config)
    pool_path = out/'initial-pools.npy'
    if not pool_path.exists():
        pools = [core.generate_random_init_configs(args.shots, prob, 20, 2,
                 rng=np.random.default_rng(np.random.SeedSequence([args.seed, point])))
                 for point, prob in enumerate(PROBS)]
        np.save(pool_path, pools)
    pools = np.load(pool_path, mmap_mode='r')
    assert pools.shape == (len(PROBS), args.shots, 20, 20, 2) and (pools.sum(axis=-1) <= 1).all()
    species_counts = pools.sum(axis=(2, 3))
    shape = (len(ALGOS), len(LAYOUTS), len(PROBS), args.shots)
    filled = np.full(shape, -1, dtype=np.int16)
    times = np.full(shape, np.nan)
    sufficient = np.zeros(shape[:-1], dtype=int)
    run = dict(status='running', scope='AtomMovr Fig. 5d/e', paper_reproduced=False,
               run_format='standalone', identity='fresh_simulation', environment=environment(),
               command=[sys.executable, *sys.argv], python=sys.version, workers=args.workers,
               started_at=now(), initial_pool_sha256=sha(pool_path), completed_evaluations=0,
               requested_evaluations=filled.size, exit_code=None)
    begin = time.monotonic()

    def collect(row, key):
        p, lo, hi = key
        assert (row['point'], row['start'], row['stop']) == key and len(row['results']) == 6
        for j, group in enumerate(row['results']):
            layout, algo = divmod(j, 2)
            assert len(group['filled']) == len(group['time_s']) == hi-lo
            filled[algo, layout, p, lo:hi] = group['filled']
            times[algo, layout, p, lo:hi] = group['time_s']
            sufficient[algo, layout, p] += group['sufficient_count']
        run['completed_evaluations'] += 6*(hi-lo)

    dump(out/'run.json', run)
    try:
        with ProcessPoolExecutor(max_workers=args.workers) as executor:
            futures = {}
            for lo in range(0, args.shots, args.batch_size):
                hi = min(args.shots, lo+args.batch_size)
                for p in reversed(range(len(PROBS))):
                    key = (p, lo, hi)
                    dest = batches/f'p{p:02}-{lo:03}.json'
                    if dest.exists():
                        collect(json.loads(dest.read_text()), key)
                    else:
                        futures[executor.submit(run_batch, pool_path, *key)] = (dest, key)
            for future in as_completed(futures):
                dest, key = futures[future]
                row = future.result()
                collect(row, key)
                dump(dest, row)
                run.update(last_update=now(), elapsed_s=time.monotonic()-begin)
                dump(out/'run.json', run)
                if run['completed_evaluations'] % 1200 == 0:
                    print(run['completed_evaluations'], '/', filled.size, flush=True)
        assert np.all((filled >= 0) & (filled <= 100)) and np.isfinite(times).all()
        assert run['completed_evaluations'] == filled.size
        np.savez_compressed(out/'shots.npz', filled=filled, time_s=times, species_counts=species_counts,
                            sufficient_count=sufficient, probabilities=PROBS, algorithms=ALGOS, layouts=LAYOUTS)
        run.update(status='passed', completed_at=now(), exit_code=0, elapsed_s=time.monotonic()-begin)
    except BaseException as exc:
        run.update(status='failed', error=repr(exc), exit_code=1)
        raise
    finally:
        dump(out/'run.json', run)


if __name__ == '__main__':
    main()
