"""只覆盖容易改变物理结论的约定：动作、相位盲区、泄漏和分步误差。"""
import sys
from pathlib import Path

import numpy as np
from threadpoolctl import threadpool_limits

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from rydberg_control import Dynamics, Parameters, RydbergEnv, initial_states, scores, vectorize, unvectorize, replay
from run_rydberg_pulse_search import smooth_pulse
from run_rydberg_exploration import return_parts


def test_return_parts_keep_episode_boundaries_and_common_normalization():
    """密集惩罚只累计本回合剩余段，三个分量使用同一优势尺度才能相加。"""
    rewards = np.array([-.2, -.3, 1.6, -.1, -.2, .5])
    terminal = np.array([0., 0., 2., 0., 0., 1.])
    values = np.array([.3, .2, .1, .4, .2, .1])
    parts = return_parts(rewards, terminal, values, horizon=3)
    np.testing.assert_allclose(parts['terminal'], [2, 2, 2, 1, 1, 1])
    np.testing.assert_allclose(parts['negative_penalty'], [-.9, -.7, -.4, -.8, -.7, -.5])
    advantage = np.array([1.1, 1.3, 1.6, .2, .3, .5]) - values
    np.testing.assert_allclose(sum(parts.values()), advantage)
    scale = advantage.std(ddof=1)
    np.testing.assert_allclose(sum((p-p.mean())/scale for p in parts.values()),
                               (advantage-advantage.mean())/scale)


def test_basis_metric_misses_phase_and_keeps_leakage():
    """相位错误可保留完美基态分数；泄漏不能通过投影归一化抹掉。"""
    states = initial_states(True)
    perm = np.arange(16)
    perm[[4, 5]] = perm[[5, 4]]
    states = states[:, perm][:, :, perm]
    assert np.isclose(scores(states)['basis_fidelity'], 1)
    assert np.isclose(scores(states)['superposition_fidelity'], 1)
    phase = np.ones(16)
    phase[5] = -1
    wrong = states * phase[:, None] * phase[None, :]
    assert np.isclose(scores(wrong)['basis_fidelity'], 1)
    assert scores(wrong)['superposition_fidelity'] < .6
    leaking = .8 * states
    leaking[:, 15, 15] += .2
    assert np.isclose(scores(leaking)['basis_fidelity'], .8)
    assert np.isclose(scores(leaking)['leakage'], .2)


def test_split_dynamics_matches_full_generator():
    """随机跳变脉冲同时比较状态、积分和迹，检测符号/向量化/分裂错误。"""
    with threadpool_limits(limits=1):
        dynamics = Dynamics()
        split = initial_states(True)
        exact = split.copy()
        np.testing.assert_allclose(unvectorize(vectorize(split)), split)
        rng = np.random.default_rng(12)
        for _ in range(4):
            controls = rng.uniform([0, 0, -1, -1], [1, 1, 1, 1]) * dynamics.p.scale
            split, si = dynamics.advance(split, controls)
            exact, ei = dynamics.advance(exact, controls, exact=True)
            np.testing.assert_allclose(si, ei, atol=1e-7)
        np.testing.assert_allclose(split, exact, atol=1e-4)
        np.testing.assert_allclose(np.trace(split, axis1=1, axis2=2), 1, atol=1e-10)
        assert np.linalg.eigvalsh(split).min() > -1e-10


def test_action_semantics_and_zero_drive():
    """相同归一化动作在 IU 中累加、在 TU 中直接设值；零驱动为恒等演化。"""
    with threadpool_limits(limits=1):
        dynamics = Dynamics()
        iu, tu = RydbergEnv('iu', dynamics), RydbergEnv('tu', dynamics)
        iu.reset()
        tu.reset()
        obs, _, _, _, info = iu.step(np.zeros(4))
        assert obs.shape == (24,)
        assert np.isclose(info['basis_fidelity'], .5)
        for _ in range(2):
            iu.step(np.array([1., -1., 1., -1.]))
            tu.step(np.array([1., -1., 1., -1.]))
        np.testing.assert_allclose(iu.controls, [.2, 0, .2, -.2])
        np.testing.assert_allclose(tu.controls, [1, 0, 1, -1])


def test_reward_ablation_preserves_dynamics_and_original_scoring():
    """关闭训练惩罚不能改动物理传播；固定脉冲重算仍扣原惩罚。"""
    with threadpool_limits(limits=1):
        dynamics = Dynamics(Parameters(duration=.008, intervals=2))
        original = RydbergEnv(dynamics=dynamics, initial_amplitude=.1)
        ablated = RydbergEnv(dynamics=dynamics, initial_amplitude=.1, penalty_scale=0)
        obs, _ = original.reset()
        ablated.reset()
        np.testing.assert_allclose(obs[-4:], [.1, .1, 0, 0])
        pulse = []
        for _ in range(2):
            original.step([.2, -.1, .1, -.1])
            _, _, _, _, info = ablated.step([.2, -.1, .1, -.1])
            pulse.append(info['controls'])
        np.testing.assert_allclose(original.states, ablated.states)
        result, _ = replay(dynamics, pulse)
        assert result['penalty'] > 0
        assert np.isclose(original.episode_return, result['return_value'])
        assert np.isclose(ablated.episode_return - original.episode_return, result['penalty'])


def test_smooth_search_pulse_is_iu_reachable_and_basis_only_scoring_agrees():
    """极端节点仍满足逐段 IU 限制；省去叠加输入不能改变搜索目标。"""
    with threadpool_limits(limits=1):
        dynamics = Dynamics()
        x = np.tile([[3., -3., 3., -3.], [-3., 3., -3., 3.]], (3, 1))[:5].ravel()
        pulse = smooth_pulse(x, dynamics.p)
        normalized = pulse / dynamics.p.scale
        assert np.all((normalized[:, :2] >= 0) & (normalized[:, :2] <= 1))
        assert np.max(np.abs(normalized[:, 2:])) <= 1
        actions = np.diff(np.vstack([np.zeros(4), normalized]), axis=0) / dynamics.p.xi
        assert np.max(np.abs(actions)) <= 1 + 1e-12
        env = RydbergEnv('iu', dynamics)
        env.reset()
        for action in actions:
            env.step(action)
        four, _ = replay(dynamics, pulse, include_superpositions=False)
        ten, _ = replay(dynamics, pulse)
        for key in ('basis_fidelity', 'leakage', 'penalty', 'return_value'):
            np.testing.assert_allclose(four[key], ten[key], atol=1e-10)
        np.testing.assert_allclose(env.episode_return, four['return_value'], atol=1e-10)
        np.testing.assert_allclose(scores(env.states)['basis_fidelity'], four['basis_fidelity'], atol=1e-10)
