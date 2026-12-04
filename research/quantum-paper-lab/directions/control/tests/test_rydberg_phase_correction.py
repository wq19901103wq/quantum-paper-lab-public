"""追加段必须可连续执行，且保留原脉冲后的完整物理态。"""
import sys
from pathlib import Path

import numpy as np
from threadpoolctl import threadpool_limits

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from rydberg_control import Dynamics, Parameters, LOGICAL
from run_rydberg_phase_correction import correction_pulse, ramp_off, propagate


def test_correction_control_limits_include_join_and_endpoint():
    p = Parameters()
    for previous in ([1, 1, 1, -1], [0, 0, -1, 1], [.4, .7, .3, -.5]):
        previous = np.array(previous) * p.scale
        for x in (np.full(9, -3.), np.full(9, 3.), np.tile([-3., 3.], 5)[:9]):
            for pulse in (correction_pulse(x, previous, p), ramp_off(previous, p)):
                normalized = pulse / p.scale
                assert np.max(np.abs(normalized)) <= 1 + 1e-12
                assert normalized[:, :2].min() >= 0
                change = np.diff(np.vstack([previous / p.scale, normalized]), axis=0)
                assert np.max(np.abs(change)) <= p.xi + 1e-12
                np.testing.assert_array_equal(pulse[-1, :2], 0)
                np.testing.assert_array_equal(pulse[9:, 1], 0)


def test_continuation_matches_whole_sequence_without_projection():
    with threadpool_limits(limits=1):
        dynamics = Dynamics(Parameters(duration=.016, intervals=4))
        pulse = np.array([[.2, .3, .4, -.2], [.3, .2, -.3, .5],
                          [.4, .1, .2, .3], [.2, 0, .1, .3]]) * dynamics.p.scale
        whole, exposure, _ = propagate(dynamics, pulse, exact=True)
        prefix, first, _ = propagate(dynamics, pulse[:2], exact=True)
        unchanged, empty_exposure, _ = propagate(dynamics, [], prefix, exact=True)
        np.testing.assert_array_equal(unchanged, prefix)
        np.testing.assert_array_equal(empty_exposure, 0)
        joined, second, _ = propagate(dynamics, pulse[2:], prefix, exact=True)
        np.testing.assert_allclose(joined, whole, atol=1e-12)
        np.testing.assert_allclose(first + second, exposure, atol=1e-12)
        # Discarding nonlogical population/coherence at the join changes the gate.
        projected = np.zeros_like(prefix)
        projected[:, LOGICAL[:, None], LOGICAL[None, :]] = prefix[:, LOGICAL][:, :, LOGICAL]
        lost, _, _ = propagate(dynamics, pulse[2:], projected, exact=True)
        assert np.max(np.abs(lost[:, LOGICAL][:, :, LOGICAL] - whole[:, LOGICAL][:, :, LOGICAL])) > 1e-5
