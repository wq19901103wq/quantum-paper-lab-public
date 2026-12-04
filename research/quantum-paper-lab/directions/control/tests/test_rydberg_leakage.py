"""末端惩罚不改传播；泄漏是空间外概率而非激发数或占据积分。"""
from pathlib import Path
import sys

import numpy as np
from threadpoolctl import threadpool_limits

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
from rydberg_control import Dynamics, Parameters
from run_rydberg_warm_start import ResidualEnv
from run_rydberg_leakage import LeakageEnv, population_summary


def test_terminal_cost_once_and_identical_dynamics():
    """同脉冲逐步传播完全相同，λL只在最后一步进入回报且日志与奖励总和一致。"""
    with threadpool_limits(limits=1):
        dynamics = Dynamics(Parameters(duration=.016, intervals=4))
        reference = np.zeros((4, 4))
        original = ResidualEnv(dynamics, reference)
        changed = LeakageEnv(dynamics, reference, 10)
        original.reset()
        changed.reset()
        base_sum = new_sum = 0.
        for index, action in enumerate(np.random.default_rng(11).uniform(0, 1, (4, 4))):
            base = original.step(action)
            new = changed.step(action)
            base_sum += base[1]
            new_sum += new[1]
            np.testing.assert_array_equal(original.channel_states, changed.channel_states)
            np.testing.assert_array_equal(base[0], new[0])
            if index < 3:
                assert base[1] == new[1]
        terminal = new[4]['episode_metrics']
        assert terminal['leakage'] > 0
        np.testing.assert_allclose(base_sum-new_sum, 10*terminal['leakage'], atol=1e-12)
        np.testing.assert_allclose(terminal['return_value'], new_sum, atol=1e-12)
        np.testing.assert_allclose(terminal['weighted_return_value'], base_sum, atol=1e-12)
        components = population_summary(changed.states)['mean']
        np.testing.assert_allclose(sum(components[k] for k in ('e_only', 'r_only', 'e_and_r')),
                                   terminal['leakage'], atol=1e-10)


def test_mutually_exclusive_leakage_including_double_excitation():
    """00、ee、rr、er各占1/4时，泄漏为3/4，rr和er不能双算。"""
    states = np.zeros((4, 16, 16), complex)
    for i, state in enumerate([0, 10, 15, 11]):
        states[i, state, state] = 1
    summary = population_summary(states)
    assert summary['mean'] == dict(e_only=.25, r_only=.25, e_and_r=.25, leakage=.75)
    assert summary['per_input']['leakage'] == [0., 1., 1., 1.]
