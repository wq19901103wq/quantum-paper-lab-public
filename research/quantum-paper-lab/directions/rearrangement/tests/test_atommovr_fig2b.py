"""Check Fig. 2b round handling against the public sweep and its displayed range."""
import sys
from pathlib import Path
from unittest.mock import patch
import warnings

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import run_atommovr_fig2b as sim
from compare_atommovr_fig2b import summarize


def test_round_limits_match_native_sweep():
    seed = 1906
    pool = np.asarray(sim.core.generate_random_init_configs(2, .6, 50, rng=np.random.default_rng(17)))
    before = pool.copy()
    for r in (1, 2, 3):
        model = sim.UniformVacuumTweezerError(
            lifetime=15, putdown_time=200e-6, pickup_time=200e-6, accel_time=12.5e-6,
            decel_time=12.5e-6, pickup_fail_rate=0, putdown_fail_rate=0, accel_fail_rate=0,
            decel_fail_rate=0, seed=np.random.SeedSequence([seed, 2, 0, r]))
        params = sim.core.PhysicalParams(AOD_speed=.2, spacing=5e-6, middle_size=[36, 36])
        native = sim.Benchmarking(algos=[sim.Hungarian()], target_configs=[sim.core.Configurations.MIDDLE_FILL],
                                  sys_sizes=[50], rounds_list=[r], error_models_list=[model],
                                  phys_params_list=[params], n_shots=len(pool))
        with patch('atommovr.utils.benchmarking.generate_random_init_configs', return_value=pool), warnings.catch_warnings():
            warnings.simplefilter('ignore', RuntimeWarning)
            native.run()
        observed = sim.run_batch(pool, seed, 0, r)
        np.testing.assert_array_equal(native.benchmarking_results['filling fraction'].values.item(),
                                      observed['filling_fraction'])
        np.testing.assert_array_equal(before, pool)


def test_underflow_and_upper_endpoint_count_all_shots():
    targets = np.full((3, 1000), 1296)
    fractions = np.ones((3, 1000))
    fractions[:, 0] = 1000 / 1296
    for group in summarize(fractions, targets)['groups']:
        assert group['below_85_pct'] == 1
        assert group['full_shots'] == group['counts'][-1] == 999
