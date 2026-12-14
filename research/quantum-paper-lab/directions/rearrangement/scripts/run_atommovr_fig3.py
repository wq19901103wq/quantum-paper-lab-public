"""AtomMovr Fig. 3, independent shots at the paper's full budget."""
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
import sys

from run_atommovr_fig4 import (Benchmarking, COMMIT, core, dump, environment,
                               now, np, seeded_loading, sha)
from atommovr.algorithms.single_species import Hungarian, ParallelHungarian, BCv2
from atommovr.algorithms.source import scaling_lower_bound as lb
from atommovr.utils.AtomArray import AtomArray
from atommovr.utils.errormodels import ZeroNoise
from scipy.sparse import csr_matrix

RESERVOIR = (10, 14, 18, 22, 26, 30)
TARGET = (7, 9, 12, 15, 18, 21)
ALGOS = (Hungarian, ParallelHungarian, BCv2)
SHOTS = 100
SEED = 20261210
BLOCK = 10
METHODS = ('Hungarian', 'ParHungarian', 'BalanceCompact', 'notebook', 'same_target')


def setup():
    return (core.PhysicalParams(AOD_speed=.1, spacing=5e-6, loading_prob=.5),
            ZeroNoise(putdown_time=0, pickup_time=0, accel_time=0, decel_time=0))


def heuristic(pool, method, index, first):
    side = RESERVOIR[index]
    params, noise = setup()
    algo = ALGOS[method]()
    pattern = core.Configurations.MIDDLE_FILL
    bench = Benchmarking([algo], sys_sizes=[side], target_configs=[pattern],
                         error_models_list=[noise], phys_params_list=[params],
                         n_shots=1, n_species=1, check_sufficient_atoms=True)
    bench.tweezer_array.params = params
    bench.tweezer_array.shape = [side, side]
    bench.tweezer_array.error_model = noise
    samples = []
    for shot in range(first, first + BLOCK):
        bench.init_config_storage = pool[shot:shot + 1]
        success, time_s, fill, _, _, count, _ = bench._run_benchmark_round(
            algo, pattern=pattern, num_rounds=1)
        assert count == [TARGET[index]**2] and success == (fill[0] == 1)
        samples.append(dict(shot=shot, success=bool(success), fill=fill[0],
                            time_ms=time_s * 1000 if success else None))
    return samples


def distances(array, crosscheck):
    positions, targets = lb.define_current_and_target_new(array.matrix[:, :, 0],
                                                          array.target[:, :, 0])
    xy = np.abs(np.array(positions)[:, None] - np.array(targets))
    little, big = np.min(xy, axis=2), np.max(xy, axis=2)
    values = {}
    for metric, dist in [('euclidean', np.sqrt(np.sum(xy**2, axis=2))),
                         ('moves', little*np.sqrt(2) + (big-little))]:
        cost = lb.make_cost_matrix_square(dist)
        graph = csr_matrix(cost.max() + 1 - cost)
        match = lb.bttl_threshold(graph.indptr, graph.indices, graph.data, *graph.shape)['match']
        assert np.array_equal(np.sort(match), np.arange(len(cost)))
        bound = cost[np.arange(len(cost)), match].max()
        if crosscheck:
            assert bound == lb.calculate_Zstar_better(array.matrix, array.target, metric=metric)
        values[metric + '_ms'] = bound * array.params.spacing / array.params.AOD_speed * 1000
    return values


def lower(method, index, first):
    target = (RESERVOIR if method == 3 else TARGET)[index]
    side = int(np.ceil(np.sqrt(target**2/.5)))
    params, noise = setup()
    array = AtomArray(shape=[side, side], params=params, error_model=noise, n_species=1)
    array.generate_target(core.Configurations.MIDDLE_FILL, middle_size=[target, target])
    assert np.sum(array.target) == target**2
    samples = []
    for shot in range(first, first + BLOCK):
        for attempt in range(1, 1001):
            array.load_tweezers()
            if array.matrix.sum() >= target**2:
                break
        else:
            raise ValueError('Insufficient loading after 1000 attempts')
        samples.append(dict(shot=shot, draws=attempt, loaded=int(array.matrix.sum()),
                            target_sites=target**2, reservoir_side=side,
                            **distances(array, index == 0 and shot < 2)))
    return samples


def simulate(method, index, first, pool_file):
    # Share reloading draws across the heuristic algorithms at each size.
    stream = ((max(2, method) * 6 + index) * SHOTS + first)
    with seeded_loading(SEED, stream):
        if method < 3:
            return heuristic(np.load(pool_file, allow_pickle=False), method, index, first)
        return lower(method, index, first)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--workers', type=int, default=6)
    args = parser.parse_args()
    out = args.output
    out.mkdir(exist_ok=True, parents=True)
    chunks = out/'shots'
    chunks.mkdir(exist_ok=True)
    pool_file = out/'initial-pool.npy'
    if not pool_file.exists():
        np.save(pool_file, core.generate_random_init_configs(SHOTS, .5, 30,
                rng=np.random.default_rng(np.random.SeedSequence([SEED, 0]))))
    import json
    config = dict(seed=SEED, shots=SHOTS, block=BLOCK, commit=COMMIT,
                  script_sha256=sha(__file__), pool_sha256=sha(pool_file))
    if (out/'run.json').exists():
        assert json.loads((out/'run.json').read_text())['config'] == config
    run = dict(status='running', started_at=now(), config=config, command=sys.argv,
               environment=environment(), workers=args.workers, run_format='standalone',
               planned_heuristic_shots=1800, planned_paired_bound_initial_states=1200)
    dump(out/'run.json', run)
    try:
        with ProcessPoolExecutor(args.workers) as executor:
            futures = {}
            for i in reversed(range(6)):
                for first in range(0, SHOTS, BLOCK):
                    for m, name in enumerate(METHODS):
                        path = chunks/f'{name}-{i}-{first:02}.json'
                        if not path.exists():
                            f = executor.submit(simulate, m, i, first, pool_file)
                            futures[f] = path
            for f in as_completed(futures):
                dump(futures[f], f.result())
        run.update(status='passed', exit_code=0, completed_at=now(), completed_chunks=len(list(chunks.glob('*.json'))))
        assert run['completed_chunks'] == 300
    except BaseException as exc:
        run.update(status='failed', exit_code=1, error=repr(exc))
        raise
    finally:
        dump(out/'run.json', run)


if __name__ == '__main__':
    main()
