"""Keep the paired samples, success-conditioned times and published plotting range."""
from pathlib import Path
import sys
from unittest.mock import patch
import warnings

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import run_atommovr_fig5de as sim
from compare_atommovr_fig5de import time_slice


def test_six_conditions_match_native_sweep(tmp_path):
    pool = np.asarray(sim.core.generate_random_init_configs(
        4, .6, 20, n_species=2, rng=np.random.default_rng(203)))
    pool[1] = 0  # This input must count as a failure for every target and algorithm.
    pool_path = tmp_path / 'pools.npy'
    np.save(pool_path, pool[None])
    point, start, stop = 0, 1, 4
    direct = sim.benchmark(sim.PROBS[point], stop - start)
    with patch('atommovr.utils.benchmarking.generate_random_init_configs', return_value=pool[start:stop]), warnings.catch_warnings():
        warnings.simplefilter('ignore', RuntimeWarning)
        direct.run()
    batch = sim.run_batch(pool_path, point, start, stop)
    for layout in range(3):
        for algo in range(2):
            result = direct.benchmarking_results.isel(
                {'algorithm': algo, 'target': layout, 'sys size': 0, 'error model': 0,
                 'physical params': 0, 'num rounds': 0})
            saved = batch['results'][layout * 2 + algo]
            np.testing.assert_allclose(saved['filled'] / 100, result['filling fraction'].item())
            success = saved['filled'] == 100
            assert not success[0]
            assert np.mean(success) == result['success rate'].item()
            assert saved['sufficient_count'] == round(result['sufficient rate'].item() * len(success))
            expected_time = result['time'].item()
            if success.any():
                np.testing.assert_allclose(saved['time_s'][success].mean(), expected_time)
            else:
                assert np.isnan(expected_time)
    np.testing.assert_array_equal(np.load(pool_path)[0], pool)


def test_time_curves_use_notebook_endpoints():
    for algo in range(2):
        for layout in range(3):
            shown = sim.PROBS[time_slice(algo, layout)]
            assert shown[0] == .275
            assert shown[-1] == (.9 if (algo, layout) == (1, 2) else 1.)
