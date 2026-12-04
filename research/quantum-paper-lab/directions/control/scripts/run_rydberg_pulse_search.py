"""用现成 CMA-ES 搜索受 IU 增量约束的平滑脉冲，比较两种优化目标。

复用相同四能级耗散模型；只改变搜索目标，不关闭物理衰减。20 维节点
参数化不是论文策略，也不覆盖全部 IU 控制。终点固定，不挑中途峰值。
"""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
import time

import cma
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from threadpoolctl import threadpool_limits

from optimization import run
from rydberg_control import Dynamics, Parameters, replay


KNOT_STEPS = np.arange(0, 101, 20)


def smooth_pulse(x, parameters=Parameters()):
    """20 维 [-3,3] 节点映射到 100 段物理控制，从零线性插值。

    五个自由节点各含两幅度和两相位；起点固定为零。每 20 段最大
    幅度变化为 1、相位变化为 2（单位 π），故每段分别不超过 .05/.1。
    此处不用相位最短弧插值；直接插值也满足本地 IU 的可达限制。
    """
    x = np.asarray(x, dtype=float)
    if x.shape != (20,) or not np.isfinite(x).all() or np.any(np.abs(x) > 3):
        raise ValueError('Expected 20 finite node parameters in [-3,3]')
    if parameters.intervals != 100 or parameters.xi < .1:
        raise ValueError('This pulse family requires 100 intervals and xi >= .1')
    nodes = np.vstack([np.zeros(4), x.reshape(5, 4) / 3])
    nodes[1:, :2] = (nodes[1:, :2] + 1) / 2
    controls = np.column_stack([np.interp(np.arange(1, 101), KNOT_STEPS, nodes[:, i])
                                for i in range(4)])
    return controls * parameters.scale


class PulseObjective:
    """适配共用优化器接口；保存全部实际评价，不以零驱动替换搜索结果。"""

    dimension = 20

    def __init__(self, dynamics, target, budget):
        """target 为原始 return_value 或 basis_fidelity，两者均最大化。"""
        self.dynamics, self.target, self.budget = dynamics, target, budget
        self.trace = []

    def __call__(self, x):
        """每次调用传播四基态并记下原始惩罚、泄漏和控制节点。"""
        result, _ = replay(self.dynamics, smooth_pulse(x, self.dynamics.p),
                           include_superpositions=False)
        value = -result[self.target]
        self.trace.append(dict(call=len(self.trace) + 1, x=np.asarray(x).tolist(),
                               value=value, **result))
        if len(self.trace) % 128 == 0:
            best = min(self.trace, key=lambda row: row['value'])
            print(json.dumps(dict(target=self.target, calls=len(self.trace),
                                  best_target=-best['value'],
                                  best_fidelity=best['basis_fidelity'])), flush=True)
        return value


def write_json(path, value):
    """新建可独立阅读的结果文件；拒绝覆盖旧结果及非有限数值。"""
    with path.open('x') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write('\n')


def plot_results(output, records, traces, pulses):
    """分别展示各自目标的搜索轨迹，以及按该目标选出的最终控制。"""
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    for record, trace in zip(records, traces):
        target = record['target']
        ax = axes[0 if target == 'return_value' else 1]
        ax.plot(np.maximum.accumulate([row[target] for row in trace]),
                label=f"seed {record['seed']}")
        ax.set(xlabel='Pulse evaluations (index from 0)', ylabel=target)
        ax.axhline(np.log10(2) if target == 'return_value' else .5,
                   color='gray', linestyle=':')
        ax.legend()
    fig.tight_layout()
    fig.savefig(output / 'search-curves.png', dpi=160)
    plt.close(fig)
    fig, axes = plt.subplots(2, 2, figsize=(11, 6), sharex=True)
    for ax, record, pulse in zip(axes.flat, records, pulses):
        normalized = pulse / Parameters().scale
        for i, label in enumerate(['Omega_c / max', 'Omega_t / max', 'phi_c / pi', 'phi_t / pi']):
            ax.step(np.arange(1, 101) * .004, normalized[:, i], where='pre', label=label)
        ax.set(title=f"{record['target']}, seed {record['seed']}", xlabel='Time (us)', ylim=(-1.05, 1.05))
    axes[0, 0].legend(fontsize=8, ncol=2)
    fig.tight_layout()
    fig.savefig(output / 'selected-pulses.png', dpi=160)
    plt.close(fig)


def main():
    """四组等预算搜索；每组最优已评价候选按完整 Lindblad 重新计算。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--budget', type=int, default=1024)
    args = parser.parse_args()
    if args.budget <= 0 or args.budget % 8:
        parser.error('--budget must be a positive multiple of population size 8')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    artifact_dir = args.output.parent / 'artifacts'
    artifact_dir.mkdir(exist_ok=False)
    started = time.perf_counter()
    dynamics = Dynamics()
    zero, _ = replay(dynamics, np.zeros((100, 4)), exact=True)
    records, traces, pulses = [], [], []
    for target in ('return_value', 'basis_fidelity'):
        # pycma treats seed=0 as a time seed; positive seeds give repeatable runs.
        for seed in (1, 2):
            name = f'{target}-seed{seed}'
            destination = artifact_dir / name
            destination.mkdir()
            objective = PulseObjective(dynamics, target, args.budget)
            search_start = time.perf_counter()
            run('cma_es', objective, seed)
            search_seconds = time.perf_counter() - search_start
            best = min(objective.trace, key=lambda row: row['value'])
            pulse = smooth_pulse(best['x'], dynamics.p)
            split, split_history = replay(dynamics, pulse)
            exact, exact_history = replay(dynamics, pulse, exact=True)
            write_json(destination / 'trace.json', objective.trace)
            write_json(destination / 'pulse.json', dict(units=['rad/us', 'rad/us', 'rad', 'rad'],
                       dt_us=dynamics.p.dt, controls=pulse.tolist()))
            write_json(destination / 'replay.json', dict(split=split_history, exact=exact_history))
            record = dict(name=name, target=target, seed=seed, calls=len(objective.trace),
                          selected_call=best['call'], selected_x=best['x'],
                          search_seconds=search_seconds, split=split, exact=exact,
                          basis_fidelity_error=abs(split['basis_fidelity'] - exact['basis_fidelity']),
                          penalty_error=abs(split['penalty'] - exact['penalty']))
            records.append(record)
            traces.append(objective.trace)
            pulses.append(pulse)
            print(json.dumps(dict(completed=name, **record)), flush=True)
    plot_results(args.output.parent, records, traces, pulses)
    write_json(args.output, dict(
        scope='Constrained smooth-pulse CMA-ES diagnostic; not IU training or a paper reproduction.',
        paper='https://arxiv.org/html/2605.04628v1', paper_reproduced=False,
        parameters=asdict(dynamics.p), optimizer=dict(name='pycma', version=cma.__version__,
        seeds=[1, 2], population_size=8, sigma0=1, initial_mean='default_rng(seed).uniform(-2,2,20)',
        bounds=[-3, 3], budget_per_run=args.budget, stop='fixed budget, no restarts'),
        parameterization=dict(dimension=20, knot_steps=KNOT_STEPS.tolist(), initial_controls=[0]*4,
                              interpolation='linear in normalized amplitude/phase, fixed endpoint'),
        notes=['Two objectives use paired initialization and equal budgets; physical decay always retained.',
               'Best evaluated candidate selected by its own objective; zero drive is a separate reference.',
               'All candidates use four-state split propagation; selected pulses use ten-state full Lindblad.',
               'Restricted pulse family and two seeds do not establish controllability or algorithm ranking.',
               'Four basis states and six real superpositions do not give complete process fidelity.'],
        zero_drive=zero, records=records, elapsed_seconds=time.perf_counter() - started))


if __name__ == '__main__':
    with threadpool_limits(limits=1):
        main()
