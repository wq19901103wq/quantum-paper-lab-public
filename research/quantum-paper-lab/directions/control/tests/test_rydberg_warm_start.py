"""保证残差起点真实恢复旧控制，且不放宽原 IU 动作约束。"""
import json
from pathlib import Path
import sys

import numpy as np
import pytest
from threadpoolctl import threadpool_limits

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from rydberg_control import Dynamics, Parameters, RydbergEnv
from run_rydberg_control import make_model
from run_rydberg_gate_objective import logical_channel, gate_metrics
from run_rydberg_warm_start import REFERENCE, WEIGHT, ResidualEnv, pulse_actions, residual_rollout, zero_actor


def test_zero_actor_restores_archived_pulse_and_gate():
    """真实策略的零均值精确恢复旧脉冲；初始探索尺度和完整门指标也保持。"""
    with threadpool_limits(limits=1):
        dynamics = Dynamics()
        pulse = np.array(json.loads(REFERENCE.read_text())['controls'])
        model = make_model(ResidualEnv(dynamics, pulse), 0, np.log(.03))
        zero_actor(model)
        np.testing.assert_allclose(model.policy.log_std.detach().exp().numpy(), .03, rtol=1e-6)
        actual, metrics = residual_rollout(dynamics, pulse,
                                          lambda obs: model.predict(obs, deterministic=True)[0])
        np.testing.assert_allclose(actual, pulse, rtol=0, atol=1e-10)
        expected, _ = gate_metrics(logical_channel(dynamics, pulse, exact=False))
        np.testing.assert_allclose(metrics['haar_fidelity'], expected['haar_fidelity'], atol=1e-10)
        assert metrics['composed_clip_fraction'] == 0


def test_cold_start_matches_original_iu_with_time_added():
    """包括越界动作在内，零基准的物理状态、奖励与原 IU 完全相同。"""
    with threadpool_limits(limits=1):
        dynamics = Dynamics(Parameters(duration=.016, intervals=4))
        original = RydbergEnv('iu', dynamics, objective='haar', penalty_scale=WEIGHT)
        residual = ResidualEnv(dynamics, np.zeros((4, 4)))
        original.reset()
        residual.reset()
        for index, action in enumerate(np.random.default_rng(31).uniform(-2, 2, (4, 4)), 1):
            base = original.step(action)
            result = residual.step(action)
            np.testing.assert_array_equal(result[0][:-1], base[0])
            np.testing.assert_allclose(result[0][-1], index/4)
            assert result[1:4] == base[1:4]
            np.testing.assert_array_equal(residual.channel_states, original.channel_states)


def test_reference_phase_wrap_and_unreachable_pulse():
    """跨 ±π 取短增量；拒绝超过幅度或原逐段限制的基准。"""
    parameters = Parameters(duration=.048, intervals=12)
    normalized = np.zeros((12, 4))
    normalized[:, 2] = ((np.arange(1, 13)*.09 + 1) % 2)-1
    pulse = normalized*parameters.scale
    actions = pulse_actions(pulse, parameters)
    np.testing.assert_allclose(actions[:, 2], .9, atol=1e-12)
    pulse[0, 0] = .2*parameters.scale[0]
    with pytest.raises(ValueError, match='increment'):
        pulse_actions(pulse, parameters)
    pulse[0, 0] = 1.01*parameters.scale[0]
    with pytest.raises(ValueError, match='amplitudes'):
        pulse_actions(pulse, parameters)
