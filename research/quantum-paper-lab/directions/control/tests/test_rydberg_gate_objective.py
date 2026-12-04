"""完整门指标必须识别相位、保留泄漏，并正确传播复数相干。"""
import sys
from pathlib import Path

import numpy as np
import qutip as qt
from threadpoolctl import threadpool_limits

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from rydberg_control import (Dynamics, Parameters, RydbergEnv, logical_matrix_units,
                             full_gate_scores)
from run_rydberg_gate_objective import CNOT, LOGICAL, logical_channel, channel_outputs, gate_metrics


def test_ideal_identity_and_coherent_phase_error():
    """基态满分可对应错误相干门；解析相位修正须与显式复合通道一致。"""
    ideal, _ = gate_metrics(qt.to_super(CNOT))
    np.testing.assert_allclose([ideal[k] for k in ('basis_fidelity', 'process_fidelity', 'haar_fidelity')], 1)
    identity, _ = gate_metrics(qt.to_super(qt.qeye(4)))
    np.testing.assert_allclose([identity[k] for k in ('basis_fidelity', 'process_fidelity', 'haar_fidelity')],
                               [.5, .25, .4])
    angle = 1.1
    wrong = qt.to_super(qt.Qobj(np.diag([1, 1, np.exp(1j*angle), np.exp(1j*angle)])) * CNOT)
    measured, _ = gate_metrics(wrong)
    np.testing.assert_allclose(measured['basis_fidelity'], 1)
    np.testing.assert_allclose(measured['process_fidelity'], np.cos(angle/2)**2)
    phase = measured['hypothetical_control_phase']
    np.testing.assert_allclose(phase['theta_rad'], -angle)
    fixed = qt.to_super(qt.Qobj(np.diag([1, 1, np.exp(1j*phase['theta_rad']),
                                        np.exp(1j*phase['theta_rad'])]))) * wrong
    np.testing.assert_allclose(gate_metrics(fixed)[0]['haar_fidelity'], phase['haar_fidelity'])
    np.testing.assert_allclose(phase['haar_fidelity'], 1)


def test_uniform_and_input_dependent_leakage():
    """单 Kraus 收缩通道可解析积分；统一 +1 或按存活率归一化均会高估。"""
    uniform, _ = gate_metrics(.8 * qt.to_super(CNOT))
    np.testing.assert_allclose([uniform[k] for k in ('survival', 'process_fidelity', 'haar_fidelity')], .8)
    amplitudes = np.array([1., .9, .7, .2])
    leaking = qt.to_super(CNOT * qt.Qobj(np.diag(amplitudes)))
    actual, _ = gate_metrics(leaking)
    np.testing.assert_allclose(actual['haar_fidelity'],
                               (sum(amplitudes**2) + sum(amplitudes)**2) / 20)
    # An independent Haar Monte Carlo integral uses complex input states.
    rng = np.random.default_rng(9)
    states = rng.normal(size=(50000, 4)) + 1j*rng.normal(size=(50000, 4))
    states /= np.linalg.norm(states, axis=1)[:, None]
    overlaps = (np.abs(states)**2 @ amplitudes)**2
    np.testing.assert_allclose(overlaps.mean(), actual['haar_fidelity'], atol=.002)


def test_matrix_units_match_direct_complex_state_propagation():
    """完整通道与直接传播复叠加态一致，避免转置或共轭方向出错。"""
    with threadpool_limits(limits=1):
        dynamics = Dynamics(Parameters(duration=.008, intervals=2))
        pulse = np.array([[.25, .3, .4, -.2], [.3, .2, -.3, .5]]) * dynamics.p.scale
        channel = logical_channel(dynamics, pulse)
        ket = np.array([1, 1j, -1, np.exp(.3j)]) / 2
        rho = np.outer(ket, ket.conj())
        physical = np.zeros((1, 16, 16), dtype=complex)
        physical[:, LOGICAL[:, None], LOGICAL[None, :]] = rho
        for controls in pulse:
            physical, _ = dynamics.advance(physical, controls, exact=True)
        np.testing.assert_allclose(channel_outputs(channel, [rho]),
                                   physical[:, LOGICAL][:, :, LOGICAL], atol=1e-10)
        assert np.linalg.eigvalsh(qt.to_choi(channel).full()).min() > -1e-10


def test_training_score_matches_qutip_for_phase_and_leakage():
    """训练端直接求和应与 QuTiP Choi 计算一致，包括非保迹复数通道。"""
    units = logical_matrix_units()[:, LOGICAL][:, :, LOGICAL]
    for op in (qt.qeye(4), CNOT, qt.Qobj(np.diag([1, 1, -1, -1])) * CNOT,
               CNOT * qt.Qobj(np.diag([1., .9j, -.7, .2]))):
        channel = qt.to_super(op)
        physical = np.zeros((16, 16, 16), complex)
        physical[:, LOGICAL[:, None], LOGICAL[None, :]] = channel_outputs(channel, units)
        training = full_gate_scores(physical)
        expected, _ = gate_metrics(channel)
        for key in training:
            np.testing.assert_allclose(training[key], expected[key], atol=1e-12)


def test_haar_changes_only_terminal_objective_for_same_pulse():
    """传播相干项不能改变四基态观测、惩罚或中间奖励；终点只替换 F。"""
    with threadpool_limits(limits=1):
        dynamics = Dynamics(Parameters(duration=.016, intervals=4))
        basis = RydbergEnv(dynamics=dynamics, initial_amplitude=.2)
        haar = RydbergEnv(dynamics=dynamics, initial_amplitude=.2, objective='haar')
        np.testing.assert_array_equal(basis.reset()[0], haar.reset()[0])
        pulse = []
        for step, action in enumerate(np.random.default_rng(25).uniform(-1, 1, (4, 4))):
            bo, br, done, _, bi = basis.step(action)
            ho, hr, _, _, hi = haar.step(action)
            np.testing.assert_allclose(bo, ho, atol=1e-7)
            np.testing.assert_allclose(basis.states, haar.states, atol=1e-12)
            np.testing.assert_allclose(basis.exposure, haar.exposure, atol=1e-12)
            pulse.append(hi['controls'])
            if not done:
                np.testing.assert_allclose(br, hr, atol=1e-12)
            else:
                expected_delta = np.log10((1-bi['basis_fidelity'])/(1-hi['haar_fidelity']))
                np.testing.assert_allclose(hr-br, expected_delta, atol=1e-12)
                np.testing.assert_allclose(haar.episode_return-basis.episode_return,
                                           expected_delta, atol=1e-12)
        exact, _ = gate_metrics(logical_channel(dynamics, pulse))
        for key in ('process_fidelity', 'haar_fidelity', 'survival'):
            np.testing.assert_allclose(hi[key], exact[key], atol=1e-5)
