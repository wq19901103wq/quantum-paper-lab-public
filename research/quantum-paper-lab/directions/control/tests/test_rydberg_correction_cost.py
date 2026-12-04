"""缩时不能绕过幅相限速，复用初值也计入搜索预算。"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from optimization import Objective, run
from rydberg_control import Parameters
from run_rydberg_correction_cost import shortened_pulse
from run_rydberg_phase_correction import correction_pulse


def test_shortened_pulses_respect_limits_and_preserve_original_duration():
    p = Parameters()
    rng = np.random.default_rng(31)
    candidates = [np.full(9, -3.), np.full(9, 3.), np.tile([-3., 3.], 5)[:9]]
    candidates.extend(rng.uniform(-3, 3, (10, 9)))
    for initial in ([1, 1, 1, -1], [0, 0, -1, 1], [.4, .7, .3, -.5]):
        previous = np.array(initial)*p.scale
        for x in candidates:
            for n in (10, 40, 60, 80, 100):
                pulse = shortened_pulse(x, previous, n, p)
                normalized = pulse/p.scale
                assert pulse.shape == (n, 4)
                assert normalized[:, :2].min() >= 0
                assert np.max(np.abs(normalized)) <= 1+1e-12
                change = np.diff(np.vstack([initial, normalized]), axis=0)
                assert np.max(np.abs(change)) <= p.xi+1e-12
                np.testing.assert_array_equal(pulse[-1, :2], 0)
                np.testing.assert_array_equal(pulse[9:, 1], 0)
            np.testing.assert_allclose(pulse, correction_pulse(x, previous, p), atol=1e-12)


def test_cma_initial_candidate_counts_in_budget():
    objective = Objective('rastrigin', budget=17, dimension=9)
    initial = np.full(9, .2)
    objective(initial)
    run('cma_es', objective, 1, initial_mean=initial, sigma0=.3)
    assert len(objective.trace) == 17
    np.testing.assert_array_equal(objective.trace[0]['x'], initial)
