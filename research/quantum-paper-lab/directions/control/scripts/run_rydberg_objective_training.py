"""只替换里德堡 IU 的末端目标，以相同预算比较完整门效果。

原 Fbasis 训练及完整通道结果直接读归档；新训练使用保留泄漏的 Haar
平均门保真度。观测、动作、惩罚、TRPO、种子和最终策略选择均保持原设置。
不同目标的训练回报不可直接比较，最终脉冲同时报告两种回报和完整门指标。
"""
import argparse
from dataclasses import asdict
import hashlib
import json
import shutil
from pathlib import Path
import time

import matplotlib.pyplot as plt
import numpy as np
import qutip as qt
from sb3_contrib import TRPO
from stable_baselines3.common.logger import configure
from threadpoolctl import threadpool_limits
import torch

from rydberg_control import Dynamics, Parameters, RydbergEnv, replay
from run_rydberg_control import TRPO_CONFIG, TrainingHistory, make_model, rollout, write_json
from run_rydberg_gate_objective import logical_channel, gate_metrics


ROOT = Path(__file__).resolve().parents[1]


def source_record(path):
    """保存所复用输入的路径和内容摘要，不复制或覆盖原归档。"""
    return dict(path=str(path.relative_to(ROOT)),
                sha256=hashlib.sha256(path.read_bytes()).hexdigest())


def with_returns(measured, original):
    """同一条脉冲、同一占据惩罚下并列两种回报；return_value 仍指原目标。"""
    return dict(original, **measured,
                haar_return_value=float(-np.log10(max(1-measured['haar_fidelity'], 1e-12))
                                        - original['penalty']))


def plot_results(folder, histories, baselines):
    """新目标完整门学习曲线与两组原四态分数；旧完整门分数只画最终参照。"""
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    for seed, history in histories.items():
        rows = history['evaluations']
        x = [row['steps']/100 for row in rows]
        axes[0].plot(x, [r['haar_fidelity'] for r in rows], 'o-', label=f'Haar seed {seed}')
        axes[1].plot(x, [r['basis_fidelity'] for r in rows], 'o-', label=f'Haar seed {seed}')
        old = baselines[seed]['evaluations']
        axes[1].plot([r['steps']/100 for r in old], [r['basis_fidelity'] for r in old],
                     '--', label=f'Basis seed {seed} (archive)')
    axes[0].axhline(.4, color='gray', ls=':', label='Basis final / zero drive')
    for ax, label in zip(axes, ['Haar average gate fidelity', 'Computational-basis fidelity']):
        ax.set(xlabel='Training episodes (100 steps each)', ylabel=label)
        ax.grid(alpha=.25)
        ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(folder / 'training-curves.png', dpi=160)
    plt.close(fig)


def main():
    """固定两种子、128 回合，避免结果出来后增加预算或挑最好策略。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=lambda value: Path(value).resolve())
    parser.add_argument('--reuse-completed', type=lambda value: Path(value).resolve(),
                        help='Reuse completed seed policies/history from an interrupted run; train missing seeds only')
    args = parser.parse_args()
    folder = args.output.parent
    artifacts = folder / 'artifacts'
    artifacts.mkdir(parents=True, exist_ok=False)
    started = time.perf_counter()
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    dynamics = Dynamics()
    steps, seeds = 12800, [0, 1]
    old_folder = ROOT / 'results/rydberg-iu-20261028'
    old_path = old_folder / 'metrics.json'
    gate_path = ROOT / 'results/rydberg-gate-objective-20261029/metrics.json'
    previous = json.loads(old_path.read_text())
    gates = json.loads(gate_path.read_text())
    if (previous['parameters'] != asdict(dynamics.p) or previous['trpo'] != TRPO_CONFIG
            or previous['training_steps_per_run'] != steps or previous['seeds'] != seeds):
        raise ValueError('Archived baseline settings differ from the intended paired comparison')
    sources = [source_record(old_path), source_record(gate_path)]
    baselines, histories, records = {}, {}, []
    for seed in seeds:
        name = f'iu-seed{seed}'
        old = next(r for r in previous['records'] if r['mode'] == 'iu' and r['seed'] == seed)
        gate = next(r for r in gates['records'] if r['name'] == name)
        pulse_path = old_folder / old['pulse_path']
        if source_record(pulse_path)['sha256'] != gate['source']['pulse_sha256']:
            raise ValueError('Archived complete channel belongs to a different pulse')
        history_path = old_folder / 'artifacts' / name / 'history.json'
        sources.extend([source_record(pulse_path), source_record(history_path)])
        baselines[seed] = json.loads(history_path.read_text())
        measured = {k: gate[k] for k in ('process_fidelity', 'survival', 'haar_fidelity')}
        records.append(dict(objective='basis', seed=seed, reused=True,
                            training_steps=old['training_steps'], training_episodes=old['training_episodes'],
                            updates=old['updates'], exact=with_returns(measured, old['exact']),
                            pulse_path=str(pulse_path.relative_to(ROOT))))
        destination = artifacts / f'haar-seed{seed}'
        destination.mkdir()
        recovered = args.reuse_completed / 'artifacts' / f'haar-seed{seed}' if args.reuse_completed else None
        if recovered and (recovered / 'policy.zip').exists():
            # A finished policy and history survive a later reporting failure.
            # Never resume partial learning or silently retrain a completed seed.
            origin = json.loads((args.reuse_completed / 'run.json').read_text())
            for name in ('rydberg_control.py', 'run_rydberg_control.py', 'run_rydberg_gate_objective.py'):
                key = f'scripts/{name}'
                if source_record(ROOT / key)['sha256'] != origin['adapter_sha256'][key]:
                    raise ValueError('Recovered training used different dynamics or learner code')
            history = json.loads((recovered / 'history.json').read_text())
            model = TRPO.load(recovered / 'policy.zip')
            if model.num_timesteps != steps or len(history['episodes']) != steps // dynamics.p.intervals:
                raise ValueError('Only completed, equal-budget seeds can be reused')
            training_seconds = None  # Original per-seed timer was not saved before interruption.
            for name in ('policy.zip', 'history.json', 'progress.csv'):
                sources.append(source_record(recovered / name))
                shutil.copy2(recovered / name, destination / name)
            sources.append(source_record(args.reuse_completed / 'run.json'))
        else:
            model = make_model(RydbergEnv('iu', dynamics, objective='haar'), seed)
            model.set_logger(configure(str(destination), ['csv']))
            callback = TrainingHistory(dynamics, 'iu', 3200, objective='haar')
            train_started = time.perf_counter()
            model.learn(total_timesteps=steps, callback=callback)
            training_seconds = time.perf_counter()-train_started
            callback.evaluate()
            model.save(destination / 'policy.zip')
            history = dict(episodes=callback.episodes, evaluations=callback.evaluations)
            write_json(destination / 'history.json', history)
        pulse, terminal = rollout(dynamics, 'iu', lambda obs: model.predict(obs, deterministic=True)[0],
                                  objective='haar')
        write_json(destination / 'pulse.json', dict(units=['rad/us', 'rad/us', 'rad', 'rad'],
                                                   dt_us=dynamics.p.dt, controls=pulse.tolist()))
        histories[seed] = history
        evaluations, replays = {}, {}
        for method, exact in [('split', False), ('exact', True)]:
            original, replays[method] = replay(dynamics, pulse, exact=exact)
            channel = logical_channel(dynamics, pulse, exact=exact)
            measured, coherence = gate_metrics(channel)
            evaluations[method] = with_returns(measured, original)
            np.savez_compressed(destination / f'channel-{method}.npz',
                                superoperator=channel.full(), choi=qt.to_choi(channel).full(),
                                target_coherence=coherence)
        write_json(destination / 'replay.json', replays)
        # The deployed deterministic rollout and independently replayed pulse must agree.
        for key in ('basis_fidelity', 'haar_fidelity', 'process_fidelity'):
            np.testing.assert_allclose(terminal[key], evaluations['split'][key], atol=1e-9)
        np.testing.assert_allclose(terminal['return_value'],
                                   evaluations['split']['haar_return_value'], atol=1e-9)
        errors = {k: abs(evaluations['split'][k]-evaluations['exact'][k])
                  for k in ('basis_fidelity', 'haar_fidelity', 'penalty', 'return_value', 'haar_return_value')}
        record = dict(objective='haar', seed=seed, reused=False, training_steps=model.num_timesteps,
                      training_episodes=len(history['episodes']), updates=model._n_updates,
                      recovered_from=str(recovered.relative_to(ROOT)) if recovered and recovered.exists() else None,
                      training_seconds=training_seconds, **evaluations, split_exact_errors=errors,
                      pulse_path=str((destination / 'pulse.json').relative_to(ROOT)),
                      training_episode_summary=dict(
                          mean_haar_fidelity=float(np.mean([r['haar_fidelity'] for r in history['episodes']])),
                          max_haar_fidelity=float(max(r['haar_fidelity'] for r in history['episodes'])),
                          mean_return=float(np.mean([r['return_value'] for r in history['episodes']])),
                          max_return=float(max(r['return_value'] for r in history['episodes'])),
                          episodes_above_zero_return=int(sum(r['return_value'] > -np.log10(.6)+1e-10
                                                         for r in history['episodes']))))
        records.append(record)
        print(json.dumps(dict(completed=f'haar-seed{seed}', **record)), flush=True)
    comparison = []
    for seed in seeds:
        old, new = [next(r for r in records if r['seed'] == seed and r['objective'] == obj)
                    for obj in ('basis', 'haar')]
        comparison.append(dict(seed=seed, **{f'delta_{key}':new['exact'][key]-old['exact'][key]
                               for key in ('haar_fidelity', 'process_fidelity', 'basis_fidelity',
                                           'leakage', 'return_value')}))
    plot_results(folder, histories, baselines)
    write_json(args.output, dict(
        scope='IU paired terminal-objective comparison; archived basis vs new Haar training.',
        paper_reproduced=False, parameters=asdict(dynamics.p), trpo=TRPO_CONFIG,
        seeds=seeds, training_steps_per_run=steps, architecture=[156, 48, 16], activation='tanh',
        change='Only terminal fidelity: Fbasis -> unconditioned F_Haar=(4*Fe+survival)/5',
        unchanged=['zero initial controls', '24 population/control observations', 'IU action mapping',
                   'four-basis occupation penalties', 'initial Gaussian std=1', 'TRPO settings',
                   'final deterministic policy only', '100 segments, fixed 0.4 us duration'],
        solver=dict(training='16 logical matrix units, 16-substep Strang propagation',
                    penalty='four diagonal matrix units only',
                    final='complete Lindblad propagation, no leakage renormalization'),
        definitions=dict(return_value='original -log10(1-Fbasis) minus original penalty',
                         haar_return_value='-log10(1-F_Haar) minus the same penalty',
                         zero_drive_original_return=float(-np.log10(.5)),
                         zero_drive_haar_return=float(-np.log10(.6))),
        sources=sources,
        references=['https://arxiv.org/html/2605.04628v1#A2.SS1',
                    'https://arxiv.org/html/quant-ph/0701138v1',
                    'https://qucontrol.github.io/krotov/v1.3.0/API/krotov.functionals.html',
                    'https://raw.githubusercontent.com/qucontrol/krotov/v1.3.0/src/krotov/functionals.py'],
        limitations=['Two seeds and short budget, not a full paper reproduction.',
                     'Changing the fidelity also changes terminal reward scale/distribution.',
                     'No new coherent observations, pulse compensation, penalty tuning or checkpoint selection.',
                     'Haar fidelity is an average, not a worst-case or hardware guarantee.'],
        records=records, comparison=comparison, elapsed_seconds=time.perf_counter()-started))
    print(json.dumps(dict(comparison=comparison, elapsed_seconds=time.perf_counter()-started)), flush=True)


if __name__ == '__main__':
    with threadpool_limits(limits=1):
        main()
