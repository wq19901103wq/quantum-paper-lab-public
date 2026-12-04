"""给已保存的里德堡脉冲追加受限控制段，计算实际相位修正的收益与代价。

复用 pycma 和原四能级 Lindblad 传播器；原脉冲保持不变。补偿段只调
控制原子的幅度/相位，目标原子在前十段降至零，全局场始终保留。
不使用理想 Z 矩阵、虚拟坐标变换、额外失谐或中间逻辑投影。
"""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
import time

import cma
import numpy as np
import qutip as qt
from threadpoolctl import threadpool_limits

from optimization import run
from rydberg_control import (Dynamics, Parameters, LOGICAL, DIAGONAL_UNITS,
                             logical_matrix_units, full_gate_scores, scores)
from run_rydberg_gate_objective import archived_pulses, gate_metrics


KNOT_STEPS = np.arange(0, 101, 20)


def correction_pulse(x, previous, parameters=Parameters()):
    """九个 [-3,3] 参数定义四个幅度节点、五个相位节点；追加 0.4 μs。

    首节点继承原脉冲末值，末幅度固定为零。20 段线性插值使幅度/相位
    变化分别不超过 .05/.1；目标幅度十段归零，变化不超过 .1。
    相位直接在 [-π,π] 内插值，不隐含瞬时相位跳跃。
    """
    x = np.asarray(x, float)
    if x.shape != (9,) or not np.isfinite(x).all() or np.max(np.abs(x)) > 3:
        raise ValueError('Expected nine finite parameters in [-3,3]')
    if parameters.intervals != 100 or parameters.xi < .1:
        raise ValueError('This family requires 100 intervals and xi >= .1')
    start = np.asarray(previous) / parameters.scale
    steps = np.arange(1, 101)
    amplitude = np.r_[start[0], (x[:4] / 3 + 1) / 2, 0.]
    phase = np.r_[start[2], x[4:] / 3]
    pulse = np.column_stack([
        np.interp(steps, KNOT_STEPS, amplitude),
        start[1] * np.maximum(1 - steps / 10, 0),
        np.interp(steps, KNOT_STEPS, phase),
        np.full(100, start[3])])
    return pulse * parameters.scale


def ramp_off(previous, parameters=Parameters()):
    """同等额外时长的对照：两幅度十段降至零，随后等待，全局场不关闭。"""
    pulse = np.tile(previous, (100, 1))
    pulse[:, :2] *= np.maximum(1 - np.arange(1, 101) / 10, 0)[:, None]
    return pulse


def propagate(dynamics, pulse, states=None, exact=False, history=False):
    """连续传播完整物理算符基；占据积分只取原四个对角输入的平均。"""
    states = logical_matrix_units() if states is None else states.copy()
    exposure = np.zeros(2)
    trajectory = []
    for step, control in enumerate(pulse, 1):
        states, integrated = dynamics.advance(states, control, exact=exact)
        exposure += integrated[DIAGONAL_UNITS].mean(0)
        if history:
            trajectory.append(dict(step=step, **full_gate_scores(states),
                                   **scores(states[DIAGONAL_UNITS]), exposure_us=exposure.tolist()))
    return states, exposure, trajectory


def channel_from_states(states):
    """只在输出端投影逻辑空间，沿用列堆叠 i+4j。"""
    projected = states[:, LOGICAL][:, :, LOGICAL]
    return qt.Qobj(projected.transpose(0, 2, 1).reshape(16, 16).T,
                   dims=[[[4], [4]], [[4], [4]]], superrep='super')


def measured(states, exposure, parameters):
    """保留原始分数、原惩罚及两种回报，同时报告完整门指标。"""
    result, _ = gate_metrics(channel_from_states(states))
    rates = np.array([parameters.gamma_e, parameters.gamma_r])
    penalty = float(exposure @ (rates * [parameters.eta_e, parameters.eta_r]))
    result.update(exposure_us=exposure.tolist(), penalty=penalty,
                  expected_emissions=float(exposure @ rates),
                  return_value=float(-np.log10(max(1-result['basis_fidelity'], 1e-12))-penalty),
                  haar_return=float(-np.log10(max(1-result['haar_fidelity'], 1e-12))-penalty))
    return result


class CorrectionObjective:
    """只优化追加段的完整门 Haar 分数，逐次保存候选与指标，不重新训练。"""
    dimension = 9

    def __init__(self, dynamics, states, previous, budget, stream, name):
        self.dynamics, self.states, self.previous = dynamics, states, previous
        self.budget, self.stream, self.name = budget, stream, name
        self.trace = []

    def __call__(self, x):
        tail = correction_pulse(x, self.previous, self.dynamics.p)
        states, exposure, _ = propagate(self.dynamics, tail, self.states)
        result = full_gate_scores(states)
        row = dict(call=len(self.trace)+1, x=np.asarray(x).tolist(), **result,
                   extra_exposure_us=exposure.tolist())
        self.trace.append(row)
        self.stream.write(json.dumps(row, allow_nan=False)+'\n')
        self.stream.flush()
        if len(self.trace) % 32 == 0:
            best = max(self.trace, key=lambda r: r['haar_fidelity'])
            print(json.dumps(dict(name=self.name, calls=len(self.trace),
                                  best_haar=best['haar_fidelity'],
                                  best_survival=best['survival'])), flush=True)
        return -result['haar_fidelity']


def write_json(path, value):
    """不覆盖已存在结果；NumPy 数值在构建记录时转为 Python 类型。"""
    with path.open('x') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write('\n')


def main():
    """两条旧脉冲各追加同预算补偿，保存连续末态、全部候选和完整主方程结果。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--budget', type=int, default=512)
    args = parser.parse_args()
    if args.budget <= 0 or args.budget % 8:
        parser.error('--budget must be a positive multiple of 8')
    output = args.output.resolve()
    artifacts = output.parent / 'artifacts'
    artifacts.mkdir(parents=True, exist_ok=False)
    dynamics = Dynamics()
    p = dynamics.p
    started = time.perf_counter()
    records = []
    # Start with the lower-leakage pulse; use the same optimizer seed and budget
    # on both inputs. These are two fixed cases, not a statistical seed study.
    inputs = {name: (pulse, source) for name, pulse, _, source in archived_pulses()
              if name in ('basis_fidelity-seed1', 'basis_fidelity-seed2')}
    for name in ('basis_fidelity-seed2', 'basis_fidelity-seed1'):
        pulse, source = inputs[name]
        dest = artifacts / name
        dest.mkdir()
        base_states, base_exposure, _ = propagate(dynamics, pulse, exact=True)
        base = measured(base_states, base_exposure, p)
        np.savez_compressed(dest / 'base-states.npz', states=base_states)
        off = ramp_off(pulse[-1], p)
        off_states, off_exposure, _ = propagate(dynamics, off, base_states, exact=True)
        ramp = measured(off_states, base_exposure + off_exposure, p)
        print(json.dumps(dict(name=name, stage='before-search', original_haar=base['haar_fidelity'],
                              ramp_and_wait_haar=ramp['haar_fidelity'], total_duration_us=.8)), flush=True)
        search_started = time.perf_counter()
        with (dest / 'trace.jsonl').open('x') as stream:
            objective = CorrectionObjective(dynamics, base_states, pulse[-1], args.budget, stream, name)
            run('cma_es', objective, 1)
        best = max(objective.trace, key=lambda r: r['haar_fidelity'])
        tail = correction_pulse(best['x'], pulse[-1], p)
        states, extra_exposure, trajectory = propagate(dynamics, tail, base_states, exact=True, history=True)
        actual = measured(states, base_exposure + extra_exposure, p)
        full = np.vstack([pulse, tail])
        normalized = full / p.scale
        delta = np.diff(np.vstack([np.zeros(4), normalized]), axis=0)
        record = dict(name=name, source=source, original=base, ramp_and_wait=ramp,
                      corrected=actual, extra_duration_us=len(tail)*p.dt,
                      total_duration_us=len(full)*p.dt, extra_exposure_us=extra_exposure.tolist(),
                      extra_penalty=actual['penalty']-base['penalty'],
                      extra_expected_emissions=actual['expected_emissions']-base['expected_emissions'],
                      controls=dict(max_amplitude_fraction=normalized[:, :2].max(0).tolist(),
                                    max_step_fraction=np.abs(delta).max(0).tolist(),
                                    final_amplitudes=tail[-1, :2].tolist()),
                      optimizer_seed=1, calls=len(objective.trace), selected_call=best['call'],
                      selected_x=best['x'], selected_split_haar=best['haar_fidelity'],
                      split_exact_haar_error=abs(best['haar_fidelity']-actual['haar_fidelity']),
                      search_and_final_seconds=time.perf_counter()-search_started)
        write_json(dest/'pulse.json', dict(dt_us=p.dt, units=['rad/us','rad/us','rad','rad'],
                   prefix_segments=len(pulse), controls=full.tolist(), correction_controls=tail.tolist()))
        write_json(dest/'trajectory.json', trajectory)
        write_json(dest/'result.json', record)
        np.savez_compressed(dest/'corrected-channel.npz', states=states,
                            superoperator=channel_from_states(states).full())
        records.append(record)
        print(json.dumps(dict(name=name, stage='complete', **actual,
                              extra_penalty=record['extra_penalty'])), flush=True)
    write_json(output, dict(paper_reproduced=False, parameters=asdict(p),
        scope='Fixed archived prefixes plus a physical control-atom correction tail; no RL training.',
        optimizer=dict(library='pycma', version=cma.__version__, seed=1, calls_per_pulse=args.budget,
                       dimension=9, population_size=8, bounds=[-3,3], sigma0=1,
                       initial_mean='default_rng(1).uniform(-2,2,9)', objective='full-channel Haar fidelity'),
        parameterization=dict(extra_segments=100, knot_steps=KNOT_STEPS.tolist(),
                              target_ramp_segments=10, final_amplitudes=[0,0]),
        sources=['https://arxiv.org/html/2605.04628v1',
                 'https://arxiv.org/html/2601.01521v1',
                 'https://pulser.readthedocs.io/en/v1.6.1/tutorials/phase_shifts_vz_gates.html',
                 'https://cma-es.github.io/apidocs-pycma/cma.options_parameters.html'],
        notes=['Both atoms retain the four-level physical space throughout the concatenated sequence.',
               'Global e-r field, detuning, interaction and all decay rates remain unchanged.',
               'Only the suffix is optimized; the target drive ramps off and then stays zero.',
               'Extra duration is 0.4 us; comparison is not at equal duration to the original gate.',
               'The original occupation penalty is reported but is not the optimization objective.',
               'Ideal D(theta) fields remain diagnostic only, never included in corrected scores.',
               'Piecewise controls satisfy the model and IU increments; no hardware bandwidth/noise claim.',
               'One optimizer seed on each of two archived pulses is not a robustness study.'],
        records=records, elapsed_seconds=time.perf_counter()-started))


if __name__ == '__main__':
    with threadpool_limits(limits=1):
        main()
