"""Observe the final target after the fixed Fig. 5c baseline moves, without new draws."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import csv
from pathlib import Path
from unittest.mock import patch

import numpy as np
from atommovr.utils import benchmarking

from run_atommovr_fig5c import make_benchmark, random_streams

SOURCE = Path(__file__).resolve().parents[1]/'results/atommovr-fig5c-20261210'


def replay(task):
    point, batch = task
    first = 25*batch
    pool = np.load(SOURCE/'initial-pool.npy', allow_pickle=False)[first:first+25]
    with np.load(SOURCE/'arrays.npz', allow_pickle=False) as archive:
        expected = {k: archive[k][1, point, first:first+25] for k in
                    ('wrong_places', 'atoms_in_array', 'filling_fraction', 'n_targets')}
    rows = []
    with random_streams(20261107, point, batch):
        bench = make_benchmark(len(pool), [point])
        a = bench.tweezer_array
        a.params = bench.phys_params_list[0]
        a.shape = [20,20]
        a.target = bench.target_configs[0,0]
        a.error_model = bench.error_models_list[0]
        bench.init_config_storage = pool.copy()
        baseline = bench.algos[1]
        moves = baseline.get_moves
        count = benchmarking._count_wrong_places

        def verify_initial(array):
            if not np.array_equal(array.matrix, pool[len(rows)]):
                raise ValueError('input changed')
            return moves(array)

        def capture(matrix, target, do_ejection):
            d = count(matrix, target, do_ejection)
            j = len(rows)
            sites = target.sum(axis=2) == 1
            occupied = matrix.sum(axis=2)
            if np.any(occupied > 1):
                raise ValueError('dual occupancy')
            vacant = int(np.count_nonzero(sites & (occupied == 0)))
            incorrect = int(np.count_nonzero(sites & (occupied == 1) & ((matrix*target).sum(axis=2) == 0)))
            n = int(sites.sum())
            if (d != vacant+incorrect or d != expected['wrong_places'][j]
                    or matrix.sum() != expected['atoms_in_array'][j] or n != expected['n_targets'][j]
                    or (n-d)/n != expected['filling_fraction'][j]):
                raise ValueError((point, first+j, d, vacant, incorrect))
            rows.append((n, first+j, vacant, incorrect))
            return d

        with patch.object(baseline, 'get_moves', verify_initial), \
                patch.object(benchmarking, '_count_wrong_places', capture):
            bench._run_benchmark_round(baseline, do_ejection=False, pattern=None, num_rounds=1)
    if len(rows) != len(pool):
        raise ValueError('incomplete batch')
    return rows


def main(output, workers):
    jobs = [(p, b) for p in range(6) for b in range(40)]
    with ProcessPoolExecutor(workers) as pool:
        rows = []
        for batch in pool.map(replay, jobs):
            rows.extend(batch)
            if len(rows) % 500 == 0:
                print(len(rows), flush=True)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open('w', newline='') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(('n_targets', 'shot', 'vacant', 'wrong_species'))
        writer.writerows(rows)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--workers', type=int, default=4)
    args = parser.parse_args()
    main(args.output, args.workers)
