"""里德堡 CNOT 的共用动力学与 Gymnasium 环境。

对应 arXiv:2605.04628v1 式 (2)、(5)–(7) 和附录 B.1；两原子均保留
|0>, |1>, |e>, |r>。QuTiP 构造算符和 Lindblad 生成元，SciPy 做矩阵函数。
训练采用 Strang 分步传播；完整生成元的指数作用用于独立重算同一脉冲。
这里没有绝热消除、峰值时刻截断或从失败策略回退到固定脉冲。
"""
from dataclasses import dataclass

import gymnasium as gym
import numpy as np
import qutip as qt
from scipy.linalg import eigh
from scipy.sparse import bmat, csr_matrix
from scipy.sparse.linalg import expm_multiply


LOGICAL = np.array([0, 1, 4, 5])
DIAGONAL_UNITS = np.array([0, 5, 10, 15])


def logical_matrix_units():
    """完整逻辑算符基 |i><j|，按 QuTiP 列堆叠顺序 i+4j 嵌入物理空间。"""
    states = np.zeros((16, 16, 16), dtype=complex)
    for j in range(4):
        for i in range(4):
            states[i + 4*j, LOGICAL[i], LOGICAL[j]] = 1
    return states


def full_gate_scores(states):
    """从传播后的 16 个矩阵单位计算未条件化 Fe 与 Haar 平均。

    Pedersen et al. quant-ph/0701138，式 (3)、(5)：F=(4Fe+p)/5。
    p 是逻辑存活率；不以常数 1 替换，不对泄漏后输出归一化。
    非对角单位提供相对相位信息，四个对角单位仍对应原四基态输入。
    """
    targets = [0, 1, 5, 4]
    process = float(np.real(sum(states[i + 4*j, targets[i], targets[j]]
                                for j in range(4) for i in range(4))) / 16)
    diagonal = states[DIAGONAL_UNITS]
    survival = float(np.diagonal(diagonal, axis1=1, axis2=2)[:, LOGICAL].real.sum() / 4)
    return dict(process_fidelity=process, survival=survival,
                haar_fidelity=(4*process + survival)/5)


@dataclass(frozen=True)
class Parameters:
    """论文 Fig. 1 / Table 1 参数；时间为 μs，频率和衰减率为 rad/μs。"""

    duration: float = 0.4
    intervals: int = 100
    omega_c_max: float = 2 * np.pi * 250
    omega_t_max: float = 2 * np.pi * 230
    omega_global: float = 2 * np.pi * 250
    detuning: float = 2 * np.pi * 7300
    interaction: float = 2 * np.pi * 450
    gamma_e: float = 2 * np.pi * 1
    gamma_r: float = 2 * np.pi * 0.0005
    eta_e: float = 5000
    eta_r: float = 2000
    xi: float = 0.1
    substeps: int = 16

    @property
    def dt(self):
        """每个常量控制段的持续时间。"""
        return self.duration / self.intervals

    @property
    def scale(self):
        """归一化控制量转为两幅度和两相位的比例。"""
        return np.array([self.omega_c_max, self.omega_t_max, np.pi, np.pi])


def vectorize(states):
    """批量密度矩阵转 QuTiP 的列堆叠格式，每列对应一个输入态。"""
    return states.transpose(0, 2, 1).reshape(len(states), 256).T


def unvectorize(vectors):
    """列堆叠格式转回 (输入态, 16, 16)。"""
    return vectors.T.reshape(-1, 16, 16).transpose(0, 2, 1)


def initial_states(include_superpositions=False):
    """四个计算基输入；评估时再加六个两两等权实叠加输入。

    叠加态用于暴露基态布居指标遗漏的相位错误，不称为过程保真度。
    """
    indices = [0, 1, 4, 5]
    kets = np.eye(16, dtype=complex)[indices]
    if include_superpositions:
        kets = np.concatenate([kets, [(kets[i] + kets[j]) / np.sqrt(2)
                                     for i in range(4) for j in range(i + 1, 4)]])
    return np.einsum('bi,bj->bij', kets, kets.conj())


def scores(states):
    """非条件化输出重叠与泄漏；不把投影结果重新归一化。

    CNOT: 00→00, 01→01, 10→11, 11→10。basis_fidelity 是论文 B.1
    指标，只覆盖四个计算基输入，不能替代 Haar 平均门保真度。
    """
    targets = [0, 1, 5, 4]
    individual = states[np.arange(4), targets, targets].real
    leakage = 1 - np.diagonal(states[:4], axis1=1, axis2=2)[:, [0, 1, 4, 5]].real.sum(1)
    result = dict(basis_fidelity=float(individual.mean()),
                  basis_fidelities=individual.tolist(), leakage=float(leakage.mean()))
    if len(states) > 4:
        ideal = initial_states(True)
        # The computational CNOT is a permutation on the embedded 16-level space.
        perm = np.arange(16)
        perm[[4, 5]] = perm[[5, 4]]
        ideal = ideal[:, perm][:, :, perm]
        overlaps = np.einsum('bij,bji->b', ideal[4:], states[4:]).real
        result['superposition_fidelity'] = float(overlaps.mean())
        result['superposition_fidelities'] = overlaps.tolist()
    return result


class Dynamics:
    """同一四能级模型的快速传播与完整 Lindblad 传播。"""

    def __init__(self, parameters=Parameters()):
        """只构造一次固定算符和半步耗散通道；训练回合共享这些对象。"""
        self.p = p = parameters
        b = [qt.basis(4, i) for i in range(4)]
        op = {(i, j): b[i] * b[j].dag() for i in range(4) for j in range(4)}
        identity = qt.qeye(4)
        single = p.omega_global / 2 * (op[2, 3] + op[3, 2]) - p.detuning * op[2, 2]
        self.h0 = qt.tensor(single, identity) + qt.tensor(identity, single)
        self.h0 += p.interaction * qt.tensor(op[3, 3], op[3, 3])
        self.drives = [qt.tensor(op[1, 2], identity),
                       qt.tensor(identity, op[0, 2] + op[1, 2])]
        self.occupations = [qt.tensor(op[k, k], identity) + qt.tensor(identity, op[k, k])
                            for k in (2, 3)]
        self.c_ops = []
        for k, rate in ((2, p.gamma_e), (3, p.gamma_r)):
            for j in (0, 1):
                jump = np.sqrt(rate / 2) * op[j, k]
                self.c_ops.extend([qt.tensor(jump, identity), qt.tensor(identity, jump)])
        dissipator = qt.liouvillian(0 * self.h0, self.c_ops)
        self.dissipator_half = (dissipator * (p.dt / (2 * p.substeps))).expm().to('csr').data.as_scipy()
        self.observables = np.stack([n.full() for n in self.occupations])
        self.observation_rows = np.stack([n.full().T.reshape(256, order='F') for n in self.occupations])

    def hamiltonian(self, controls):
        """式 (2) 的共同相位驱动；controls 是物理幅度、幅度、相位、相位。"""
        h = self.h0.copy()
        for i, drive in enumerate(self.drives):
            term = controls[i] * np.exp(1j * controls[i + 2]) / 2 * drive
            h += term + term.dag()
        return h

    def advance(self, states, controls, exact=False):
        """推进一个常量段，返回密度矩阵和各输入态的 e/r 占据时间积分。

        exact=True 用完整增广 Lindblad 生成元的 expm_multiply，同时积分布居。
        默认 Strang: 半步耗散、完整幺正步、半步耗散，保持完全正性和迹。
        每个子步的幺正布居积分由本征频率解析计算，耗散采用中点分裂近似；
        不用端点梯形积分采样高失谐振荡。最终结果需与 exact 路径比较。
        """
        h = self.hamiltonian(controls)
        if exact:
            generator = qt.liouvillian(h, self.c_ops).to('csr').data.as_scipy()
            augmented = bmat([[generator, csr_matrix((256, 2))],
                              [csr_matrix(self.observation_rows), csr_matrix((2, 2))]], format='csr')
            values = np.vstack([vectorize(states), np.zeros((2, len(states)))])
            evolved = expm_multiply(self.p.dt * augmented, values)
            return unvectorize(evolved[:256]), evolved[256:].real.T

        dt = self.p.dt / self.p.substeps
        energies, vectors = eigh(h.full())
        unitary = (vectors * np.exp(-1j * dt * energies)) @ vectors.conj().T
        frequencies = energies[:, None] - energies[None, :]
        integral = dt * np.exp(0.5j * dt * frequencies) * np.sinc(dt * frequencies / (2 * np.pi))
        observables_eigen = vectors.conj().T @ self.observables @ vectors
        integrated_observables = vectors @ (observables_eigen * integral) @ vectors.conj().T
        exposure = np.zeros((len(states), 2))
        for _ in range(self.p.substeps):
            states = unvectorize(self.dissipator_half @ vectorize(states))
            exposure += np.einsum('kij,bji->bk', integrated_observables, states).real
            states = unitary @ states @ unitary.conj().T
            states = unvectorize(self.dissipator_half @ vectorize(states))
        return states, exposure


class RydbergEnv(gym.Env):
    """IU/TU 共用动力学、24 维观测、终端奖励和布居惩罚，仅动作映射不同。"""

    def __init__(self, mode='iu', dynamics=None, initial_amplitude=0.0, penalty_scale=1.0,
                 objective='basis'):
        """默认保留原目标；haar 仅替换终点保真度，不改变观测和占据惩罚。"""
        if mode not in ('iu', 'tu'):
            raise ValueError('mode must be iu or tu')
        if objective not in ('basis', 'haar'):
            raise ValueError('objective must be basis or haar')
        if not 0 <= initial_amplitude <= 1 or not np.isfinite(penalty_scale) or penalty_scale < 0:
            raise ValueError('initial_amplitude must be in [0,1]; penalty_scale must be finite and nonnegative')
        self.mode = mode
        self.objective = objective
        self.initial_amplitude = initial_amplitude
        self.penalty_scale = penalty_scale
        self.dynamics = dynamics or Dynamics()
        self.p = self.dynamics.p
        self.action_space = gym.spaces.Box(-1, 1, (4,), dtype=np.float32)
        self.observation_space = gym.spaces.Box(-1, 1, (24,), dtype=np.float32)

    def observation(self):
        """|00> 目标原子四布居、|10> 两原子十六布居、上一段四控制量。"""
        pops = np.diagonal(self.states, axis1=1, axis2=2).real
        return np.concatenate([pops[0].reshape(4, 4).sum(0), pops[2], self.controls]).astype(np.float32)

    def reset(self, *, seed=None, options=None):
        """重置四输入、累计惩罚和指定初始幅度；没有随机器件偏差。"""
        super().reset(seed=seed)
        self.states = initial_states()
        if self.objective == 'haar':
            self.channel_states = logical_matrix_units()
        self.controls = np.zeros(4)
        self.controls[:2] = self.initial_amplitude
        self.index = 0
        self.exposure = np.zeros(2)
        self.episode_return = 0.0
        return self.observation(), {}

    def step(self, action):
        """推进一段，100 段后结束；不引入 Stop 动作或按峰值保真度提前结束。"""
        action = np.clip(np.asarray(action, dtype=float), -1, 1)
        if self.mode == 'iu':
            self.controls += self.p.xi * action
            self.controls[:2] = np.clip(self.controls[:2], 0, 1)
            self.controls[2:] = (self.controls[2:] + 1) % 2 - 1
        else:
            self.controls = action.copy()
            self.controls[:2] = (action[:2] + 1) / 2
        physical = self.controls * self.p.scale
        if self.objective == 'haar':
            self.channel_states, channel_integrals = self.dynamics.advance(self.channel_states, physical)
            self.states = self.channel_states[DIAGONAL_UNITS]
            # Only density-matrix inputs have physical occupations. Off-diagonal
            # operator integrals must never enter the original four-input penalty.
            integrals = channel_integrals[DIAGONAL_UNITS]
        else:
            self.states, integrals = self.dynamics.advance(self.states, physical)
        self.index += 1
        exposure = integrals.mean(0)
        self.exposure += exposure
        penalty = float(exposure @ np.array([self.p.eta_e * self.p.gamma_e,
                                            self.p.eta_r * self.p.gamma_r]))
        terminal = self.index == self.p.intervals
        result = scores(self.states)
        if self.objective == 'haar':
            result.update(full_gate_scores(self.channel_states))
        reward = -self.penalty_scale * penalty
        if terminal:
            reward += -np.log10(max(1 - result[f'{self.objective}_fidelity'], 1e-12))
        self.episode_return += reward
        info = dict(**result, controls=physical.tolist())
        if terminal:
            info['episode_metrics'] = dict(**result, exposure_us=self.exposure.tolist(),
                                           return_value=float(self.episode_return))
        return self.observation(), float(reward), terminal, False, info


def replay(dynamics, pulse, exact=False, include_superpositions=True):
    """固定脉冲重放；搜索可只传播四基态，最终默认补六叠加态诊断。

    叠加态不改变控制序列，奖励和占据惩罚始终只使用四个计算基输入。
    """
    states = initial_states(include_superpositions)
    exposure = np.zeros(2)
    history = []
    for controls in pulse:
        states, integrated = dynamics.advance(states, controls, exact=exact)
        exposure += integrated[:4].mean(0)
        history.append(scores(states))
    p = dynamics.p
    result = scores(states)
    penalty = float(exposure @ [p.gamma_e * p.eta_e, p.gamma_r * p.eta_r])
    amplitudes = np.asarray(pulse)[:, :2]
    active = np.flatnonzero(np.any(amplitudes > 1e-9, axis=1))
    result.update(exposure_us=exposure.tolist(), penalty=penalty,
                  return_value=float(-np.log10(max(1 - result['basis_fidelity'], 1e-12)) - penalty),
                  last_active_time_us=float((active[-1] + 1) * p.dt) if len(active) else 0.0)
    return result, history
