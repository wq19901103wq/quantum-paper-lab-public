"""奖励权重不得改变物理衰减、占据积分或完整门指标。"""
import sys
from pathlib import Path

import numpy as np
from threadpoolctl import threadpool_limits

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from rydberg_control import Dynamics, Parameters, RydbergEnv
from run_rydberg_training_tradeoff import occupation_penalty, weighted_return, ZERO_RETURN


def test_penalty_weights_preserve_physics_and_change_only_return():
    """同一非零脉冲在四种权重下物理结果相同，回报差精确为权重差乘 P。"""
    with threadpool_limits(limits=1):
        dynamics = Dynamics(Parameters(duration=.016, intervals=4))
        weights = [0., .1, .3, 1.]
        envs = [RydbergEnv('iu', dynamics, initial_amplitude=.3, objective='haar', penalty_scale=w)
                for w in weights]
        for env in envs:
            env.reset()
        for action in np.random.default_rng(25).uniform(-1, 1, (4, 4)):
            results = [env.step(action) for env in envs]
            for env, result in zip(envs[1:], results[1:]):
                np.testing.assert_array_equal(result[0], results[0][0])
                np.testing.assert_array_equal(env.channel_states, envs[0].channel_states)
                np.testing.assert_array_equal(env.exposure, envs[0].exposure)
        row = results[0][-1]['episode_metrics']
        penalty = occupation_penalty(row, dynamics.p)
        assert penalty > 0
        assert row['leakage'] > 0
        for weight, env in zip(weights, envs):
            np.testing.assert_allclose(env.episode_return, row['return_value']-weight*penalty, atol=1e-12)
            np.testing.assert_allclose(env.episode_return,
                                       weighted_return(row['haar_fidelity'], penalty, weight), atol=1e-12)
        for weight in weights:
            np.testing.assert_allclose(weighted_return(.4, 0, weight), ZERO_RETURN, atol=1e-12)
