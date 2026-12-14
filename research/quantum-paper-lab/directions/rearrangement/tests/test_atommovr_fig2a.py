"""Keep Fig. 2a's native loading, target-size and fit-range behavior."""
from pathlib import Path
import sys
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import run_atommovr_fig2a as sim
from compare_atommovr_fig2a import metrics, sigmoid


def test_batch_matches_public_run():
    seed = 101
    pool = np.asarray(sim.core.generate_random_init_configs(3, .6, 88, rng=np.random.default_rng(15)))
    # Force the native reload branch and leave two independent cropped initial states.
    pool[0] = 0
    original = pool.copy()
    for side in (8, 24):
        bench = sim.benchmark(side, 10, len(pool), seed, 1)
        with patch('atommovr.utils.benchmarking.generate_random_init_configs', return_value=pool), sim.seeded_loading(seed, 1):
            bench.run()
        values = bench.benchmarking_results['filling fraction'].values.item()
        n = sim.TARGETS[sim.SIDES.index(side)]
        vacancies = np.rint(n * (1 - np.array(values))).astype(int)
        np.testing.assert_array_equal(sim.simulate(pool, side, 10, seed, 1), vacancies)
    np.testing.assert_array_equal(pool, original)


def test_threshold_excludes_first_size_and_flags_extrapolation():
    n = np.asarray(sim.TARGETS)
    thresholds = [240, 900, 3000, 7000]
    rates = np.column_stack([sigmoid(n, a, b) for a, b in zip(thresholds, [.01, .003, .001, .0007])])
    counts = np.rint(500*rates).astype(int)
    counts[0] = 0
    fits = metrics(counts, 'test')['sigmoid_fits']
    np.testing.assert_allclose([f['threshold_sites'] for f in fits], thresholds, atol=20, rtol=0)
    assert [f['extrapolated'] for f in fits] == [False, False, False, True]
