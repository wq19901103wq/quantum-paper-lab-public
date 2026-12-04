"""固定预算比较 Haar 门目标与占据代价的权衡，复用已有权重 1 训练。

只改变 RydbergEnv.penalty_scale，保留真实衰减、观测、动作与 TRPO。
旧脉冲重评分解释奖励偏好；0.8 us 修正脉冲不作为 0.4 us 训练基线。
每组独立保存，重启时可向同一 metrics 路径直接运行以复用已完成组。
"""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
import time

import matplotlib.pyplot as plt
import numpy as np
import qutip as qt
from sb3_contrib import TRPO
from stable_baselines3.common.logger import configure
from threadpoolctl import threadpool_limits
import torch

from rydberg_control import Dynamics, RydbergEnv, replay
from run_rydberg_control import TRPO_CONFIG, TrainingHistory, make_model, rollout, write_json
from run_rydberg_gate_objective import logical_channel, gate_metrics
from run_rydberg_objective_training import ROOT, source_record, with_returns


WEIGHTS = [0.0, 0.1, 0.3, 1.0]
SEEDS = [0, 1]
STEPS = 12800
ZERO_RETURN = float(-np.log10(.6))


def weighted_return(fidelity, penalty, weight):
    """仅缩放额外占据正则；fidelity 始终包含同一物理衰减。"""
    return float(-np.log10(max(1-fidelity, 1e-12)) - weight*penalty)


def occupation_penalty(row, parameters):
    """从原始占据积分恢复未缩放的 P，避免把训练回报当作物理代价。"""
    return float(np.dot(row['exposure_us'], [parameters.eta_e*parameters.gamma_e,
                                            parameters.eta_r*parameters.gamma_r]))


def episode_summary(history, parameters):
    """训练含随机动作，只作探索诊断；正式成绩来自最终确定性策略。"""
    rows = history['episodes']
    return dict(mean_haar_fidelity=float(np.mean([r['haar_fidelity'] for r in rows])),
                max_haar_fidelity=float(max(r['haar_fidelity'] for r in rows)),
                mean_penalty=float(np.mean([occupation_penalty(r, parameters) for r in rows])),
                mean_return=float(np.mean([r['return_value'] for r in rows])),
                max_return=float(max(r['return_value'] for r in rows)),
                episodes_above_zero_return=int(sum(r['return_value'] > ZERO_RETURN+1e-10 for r in rows)))


def archived_scores(previous):
    """固定旧脉冲重评分，不再优化或把更长修正脉冲计作训练成果。"""
    rows = []
    for record in previous['records']:
        for stage in ('original', 'corrected'):
            old = record[stage]
            gain = weighted_return(old['haar_fidelity'], 0, 0)
            rows.append(dict(name=record['name'], stage=stage,
                             duration_us=.4 if stage == 'original' else record['total_duration_us'],
                             haar_fidelity=old['haar_fidelity'], penalty=old['penalty'],
                             critical_weight=float((gain-ZERO_RETURN)/old['penalty']),
                             returns=[dict(weight=w, value=weighted_return(old['haar_fidelity'], old['penalty'], w))
                                      for w in WEIGHTS]))
    return rows


def plot_results(folder, histories, parameters, rescored):
    """分别展示学到的门效果与固定旧脉冲的奖励偏好，不混用成绩。"""
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    for name, history in histories.items():
        rows = history['evaluations']
        axes[0].plot([r['steps']/100 for r in rows], [r['haar_fidelity'] for r in rows],
                     'o-', markersize=3, label=name, alpha=.75)
    axes[0].axhline(.4, color='gray', ls=':')
    axes[0].set(xlabel='Training episodes', ylabel='Deterministic Haar gate fidelity')
    for row in rescored:
        axes[1].plot(WEIGHTS, [r['value'] for r in row['returns']], 'o-',
                     label=f"{row['name']} {row['stage']} ({row['duration_us']} us)")
    axes[1].axhline(ZERO_RETURN, color='gray', ls=':', label='Zero drive')
    axes[1].set(xlabel='Occupation penalty weight', ylabel='Archived pulse weighted return')
    for ax in axes:
        ax.grid(alpha=.25)
        ax.legend(fontsize=6)
    fig.tight_layout()
    fig.savefig(folder / 'training-tradeoff.png', dpi=180)
    plt.close(fig)


def main():
    """预先固定四权重、两种子、最终策略标准；只新训练六组。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=lambda value: Path(value).resolve())
    args = parser.parse_args()
    folder = args.output.parent
    folder.mkdir(parents=True, exist_ok=True)
    if args.output.exists():
        raise FileExistsError('Completed metrics already exist; use the archived result')
    started = time.perf_counter()
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    dynamics = Dynamics()
    baseline = ROOT / 'results/rydberg-objective-training-20261029-continued'
    old = json.loads((baseline / 'metrics.json').read_text())
    phase_path = ROOT / 'results/rydberg-phase-correction-20261029/metrics.json'
    phase = json.loads(phase_path.read_text())
    if (old['parameters'] != asdict(dynamics.p) or old['trpo'] != TRPO_CONFIG
            or old['seeds'] != SEEDS or old['training_steps_per_run'] != STEPS
            or old['architecture'] != [156, 48, 16] or old['activation'] != 'tanh'):
        raise ValueError('Archived training settings differ')
    old_run = json.loads((baseline / 'run.json').read_text())
    for name in ('rydberg_control.py', 'run_rydberg_control.py', 'run_rydberg_gate_objective.py'):
        if source_record(ROOT / 'scripts' / name)['sha256'] != old_run['adapter_sha256'][f'scripts/{name}']:
            raise ValueError('Dynamics or learner changed since archived training')
    sources = [source_record(baseline / 'metrics.json'), source_record(baseline / 'run.json'), source_record(phase_path)]
    for seed in SEEDS:
        for name in ('policy.zip', 'history.json', 'pulse.json'):
            sources.append(source_record(baseline / 'artifacts' / f'haar-seed{seed}' / name))
    config = dict(weights=WEIGHTS, seeds=SEEDS, training_steps_per_run=STEPS,
                  parameters=asdict(dynamics.p), trpo=TRPO_CONFIG, architecture=[156, 48, 16],
                  activation='tanh', objective='haar', initial_amplitude=0., initial_std=1.,
                  selection='final deterministic policy only', sources=sources,
                  scripts=[source_record(p) for p in sorted((ROOT/'scripts').glob('*rydberg*.py'))])
    config_path = folder / 'configuration.json'
    rescored = archived_scores(phase)
    if config_path.exists():
        if json.loads(config_path.read_text()) != config:
            raise ValueError('Cannot resume with changed settings, sources or scripts')
    else:
        write_json(config_path, config)
    if not (folder / 'archived-rescoring.json').exists():
        write_json(folder / 'archived-rescoring.json', dict(zero_return=ZERO_RETURN, records=rescored))
    print(json.dumps(dict(configuration=config_path.name, archived_rescoring=rescored)), flush=True)
    records, histories = [], {}
    for weight in WEIGHTS:
        for seed in SEEDS:
            name = f'weight{weight:g}-seed{seed}'
            destination = folder / 'artifacts' / name
            destination.mkdir(parents=True, exist_ok=True)
            record_path = destination / 'record.json'
            if weight == 1:
                archived = next(r for r in old['records'] if r['objective'] == 'haar' and r['seed'] == seed)
                history = json.loads((baseline / 'artifacts' / f'haar-seed{seed}' / 'history.json').read_text())
                record = dict(archived, weight=weight, reused=True,
                              training_episode_summary=episode_summary(history, dynamics.p))
                for method in ('split', 'exact'):
                    record[method] = dict(archived[method], weighted_return_value=archived[method]['haar_return_value'])
                if not record_path.exists():
                    write_json(record_path, record)
            elif record_path.exists():
                record = json.loads(record_path.read_text())
                history = json.loads((destination / 'history.json').read_text())
            else:
                kwargs = dict(objective='haar', penalty_scale=weight)
                if (destination / 'policy.zip').exists():
                    model = TRPO.load(destination / 'policy.zip')
                    history = json.loads((destination / 'history.json').read_text())
                    if model.num_timesteps != STEPS or len(history['episodes']) != STEPS//dynamics.p.intervals:
                        raise ValueError('Only completed policies can be reused')
                else:
                    print(json.dumps(dict(starting=name, steps=STEPS)), flush=True)
                    model = make_model(RydbergEnv('iu', dynamics, **kwargs), seed)
                    model.set_logger(configure(str(destination), ['csv']))
                    callback = TrainingHistory(dynamics, 'iu', 3200, **kwargs)
                    train_started = time.perf_counter()
                    model.learn(total_timesteps=STEPS, callback=callback)
                    callback.evaluate()
                    history = dict(episodes=callback.episodes, evaluations=callback.evaluations,
                                   training_seconds=time.perf_counter()-train_started)
                    write_json(destination / 'history.json', history)
                    model.save(destination / 'policy.zip')
                pulse, terminal = rollout(dynamics, 'iu', lambda obs: model.predict(obs, deterministic=True)[0], **kwargs)
                if not (destination / 'pulse.json').exists():
                    write_json(destination / 'pulse.json', dict(dt_us=dynamics.p.dt,
                               units=['rad/us', 'rad/us', 'rad', 'rad'], controls=pulse.tolist()))
                evaluations, replays = {}, {}
                for method, exact in [('split', False), ('exact', True)]:
                    original, replays[method] = replay(dynamics, pulse, exact=exact)
                    channel = logical_channel(dynamics, pulse, exact=exact)
                    measured, coherence = gate_metrics(channel)
                    evaluations[method] = dict(with_returns(measured, original),
                        weighted_return_value=weighted_return(measured['haar_fidelity'], original['penalty'], weight))
                    np.savez_compressed(destination / f'channel-{method}.npz', superoperator=channel.full(),
                                        choi=qt.to_choi(channel).full(), target_coherence=coherence)
                for key in ('haar_fidelity', 'basis_fidelity', 'process_fidelity'):
                    np.testing.assert_allclose(terminal[key], evaluations['split'][key], atol=1e-9)
                np.testing.assert_allclose(terminal['return_value'], evaluations['split']['weighted_return_value'], atol=1e-9)
                if not (destination / 'replay.json').exists():
                    write_json(destination / 'replay.json', replays)
                record = dict(weight=weight, seed=seed, reused=False, objective='haar',
                              training_steps=int(model.num_timesteps), training_episodes=len(history['episodes']),
                              updates=int(model._n_updates), training_seconds=history['training_seconds'],
                              pulse_path=str((destination / 'pulse.json').relative_to(ROOT)), **evaluations,
                              split_exact_errors={k: abs(evaluations['split'][k]-evaluations['exact'][k])
                                                  for k in ('haar_fidelity', 'basis_fidelity', 'penalty', 'weighted_return_value')},
                              training_episode_summary=episode_summary(history, dynamics.p))
                write_json(record_path, record)
            histories[name] = history
            records.append(record)
            print(json.dumps(dict(completed=name, reused=record['reused'], exact=record['exact'],
                                  episodes=record['training_episode_summary'])), flush=True)
    plot_results(folder, histories, dynamics.p, rescored)
    write_json(args.output, dict(config, paper_reproduced=False,
        scope='Paired IU/TRPO Haar reward occupation-weight comparison; six new runs, two archived runs.',
        definitions=dict(reward='-log10(max(1-F_Haar,1e-12))-weight*P',
                         penalty='P=eta_e*gamma_e*T_e+eta_r*gamma_r*T_r; unscaled occupation cost',
                         return_value='original basis reward with weight 1',
                         haar_return_value='Haar reward with weight 1',
                         weighted_return_value='Haar reward at this training weight', zero_return=ZERO_RETURN),
        references=['https://arxiv.org/html/2605.04628v1', 'https://arxiv.org/html/2501.14372v2',
                    'https://proceedings.mlr.press/v267/ernst25a.html',
                    'https://github.com/jan-o-e/RL4qcWpc/tree/0ead12b89d551eaa5c1455652c76c82685054f4e'],
        reference_use='Read RL4qcWpc reward weighting; no upstream code copied or executed; license unconfirmed.',
        limitations=['Two seeds, 128 episodes each; not paper training budget or reproduction.',
                     'No physical decay, duration, observations, actions, initial exploration or learner changes.',
                     'Weights fixed locally from archived scores, not upstream recommendations.',
                     'Longer corrected pulses explain reward preference only; not equal-duration training baselines.',
                     'Haar fidelity is unconditioned, with leakage; hypothetical phase correction is diagnostic only.'],
        archived_rescoring=rescored, records=records, new_training_steps=6*STEPS,
        elapsed_seconds=time.perf_counter()-started))


if __name__ == '__main__':
    with threadpool_limits(limits=1):
        main()
