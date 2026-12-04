"""Dual-species adapter versus upstream sweep, including forced reloading."""
import sys
from pathlib import Path
from unittest.mock import patch
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import run_atommovr_fig5c as fig5
from atommovr.algorithms.Algorithm_class import Algorithm


def test_adapter_matches_author_and_repeat_with_reloading():
    pool = np.array(fig5.core.generate_random_init_configs(3,.6,20,n_species=2,
                    rng=np.random.default_rng(821)))
    pool[0] = 0
    original = pool.copy()
    point, seed = 3, 20261107
    with fig5.random_streams(seed,point):
        direct = fig5.make_benchmark(len(pool),[point])
        with patch('atommovr.utils.benchmarking.generate_random_init_configs',return_value=pool):
            direct.run(do_ejection=False)
    split = fig5.simulate_point(pool,seed,point)
    variables = ['success rate','time','filling fraction','wrong places',
                 'n atoms','n targets','sufficient rate']
    for a in range(2):
        for key,var in zip(fig5.FIELDS,variables):
            np.testing.assert_equal(split['results'][a][key],
                direct.benchmarking_results[var].values[a,0,0,0,0,0])
    np.testing.assert_array_equal(pool,original)
    assert split['results'] == fig5.simulate_point(pool,seed,point)['results']


def test_targets_and_success_require_correct_species():
    bench = fig5.make_benchmark(1,list(range(6)))
    for p in range(6):
        target = np.asarray(bench.target_configs[0,p],dtype=np.uint8)
        np.testing.assert_array_equal(target.sum(axis=(0,1)),[fig5.SIDES[p]**2//2]*2)
        assert Algorithm.get_success_flag(target,target)
        assert not Algorithm.get_success_flag(target[:,:,::-1],target)
        extra = target.copy()
        extra[0,0,0] = 1
        assert Algorithm.get_success_flag(extra,target,do_ejection=False)
        assert not Algorithm.get_success_flag(extra,target,do_ejection=True)
