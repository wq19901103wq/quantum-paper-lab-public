"""Check that splitting the author sweep preserves a direct seeded run, including reloading."""
import sys
from pathlib import Path
from unittest.mock import patch
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import run_atommovr_fig4 as fig4


def test_adapter_matches_author_run_with_resampling():
    pool = np.array(fig4.core.generate_random_init_configs(
        4, .6, 16, rng=np.random.default_rng(910)))
    pool[0] = 0  # Force the author's insufficient-atom reload branch.
    original = pool.copy()
    point, seed = 208, 20261106
    with fig4.seeded_loading(seed, point):
        direct = fig4.make_benchmark(len(pool), seed, point)
        with patch('atommovr.utils.benchmarking.generate_random_init_configs', return_value=pool):
            direct.run(do_ejection=False)
    split = fig4.simulate_point(pool, seed, point)
    variables = ['success rate', 'time', 'filling fraction', 'wrong places',
                 'n atoms', 'n targets', 'sufficient rate']
    for ai in range(2):
        for key, var in zip(fig4.FIELDS, variables):
            expected = direct.benchmarking_results[var].values[ai, 0, 0, 0, 0, 0]
            np.testing.assert_equal(split['results'][ai][key], expected)
    np.testing.assert_array_equal(pool, original)
    repeat = fig4.simulate_point(pool, seed, point)
    assert split['results'] == repeat['results']
