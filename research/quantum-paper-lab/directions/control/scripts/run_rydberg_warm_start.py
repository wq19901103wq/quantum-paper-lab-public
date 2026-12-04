"""固定旧脉冲加零初始化残差，以配对 TRPO 训练研究能否保持并改善门效果。

参考 Residual Policy Learning 的动作相加、裁剪与末层置零，继续调用 SB3 TRPO。
所有组增加同一个时间输入；原四能级、IU 物理增量限制与 Haar 评分保持不变。
保存初始确定性脉冲、首批随机回合及最终策略，不能用中途最好结果代替终点。
"""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
import time

import gymnasium as gym
import matplotlib.pyplot as plt
import numpy as np
import qutip as qt
from sb3_contrib import TRPO
from stable_baselines3.common.logger import configure
from threadpoolctl import threadpool_limits
import torch

from rydberg_control import Dynamics, RydbergEnv, replay
from run_rydberg_control import TRPO_CONFIG, TrainingHistory, make_model, write_json
from run_rydberg_gate_objective import logical_channel, gate_metrics
from run_rydberg_objective_training import ROOT, source_record, with_returns
from run_rydberg_training_tradeoff import weighted_return, occupation_penalty, episode_summary

SEEDS = [0, 1]
STDS = [.03, 1.]
STEPS = 12800
WEIGHT = .1
REFERENCE = ROOT / 'results/rydberg-pulse-search-20261029-restart1/artifacts/basis_fidelity-seed2/pulse.json'
REFERENCES = [
    'https://arxiv.org/html/2605.04628v1',
    'https://arxiv.org/abs/1812.06298',
    'https://github.com/k-r-allen/residual-policy-learning/tree/ab330ee425463459f1dd7daa4b571104ae449118',
    'https://github.com/cyrus-baker/RlfdQcontrol/tree/e08c5cd2347de0d02d9dfdeda3612631c205ed16',
    'https://imitation.readthedocs.io/en/stable/algorithms/bc.html',
]


def pulse_actions(pulse, parameters):
    """把物理脉冲转为原 IU 动作；相位走最短圆周增量，拒绝不可达输入。"""
    pulse = np.asarray(pulse, dtype=float)
    if pulse.shape != (parameters.intervals, 4) or not np.all(np.isfinite(pulse)):
        raise ValueError('Expected finite 100-segment physical pulse')
    normalized = pulse / parameters.scale
    if np.any(normalized[:, :2] < 0) or np.any(normalized[:, :2] > 1):
        raise ValueError('Reference amplitudes exceed physical limits')
    delta = np.diff(np.vstack([np.zeros(4), normalized]), axis=0)
    delta[:, 2:] = (delta[:, 2:] + 1) % 2 - 1
    actions = delta / parameters.xi
    if np.max(np.abs(actions)) > 1 + 1e-10:
        raise ValueError('Reference exceeds original IU increment limit')
    return np.clip(actions, -1, 1)


class ResidualEnv(RydbergEnv):
    """原 IU 接收 clip(reference[k]+clip(residual,-1,1),-1,1)，时间作为第25维输入。"""

    def __init__(self, dynamics, reference):
        """固定基准序列只读；冷启动也使用相同的残差映射和时间输入。"""
        super().__init__('iu', dynamics, objective='haar', penalty_scale=WEIGHT)
        self.reference_actions = pulse_actions(reference, self.p)
        self.observation_space = gym.spaces.Box(-1, 1, (25,), dtype=np.float32)

    def observation(self):
        """原24维观测后追加已完成段数/总段数；仍未观测完整量子相位。"""
        return np.append(super().observation(), self.index/self.p.intervals).astype(np.float32)

    def reset(self, **kwargs):
        """每回合从原物理零控制起步，不把好脉冲当作非零初始量子态。"""
        self.composed_clips = 0
        return super().reset(**kwargs)

    def step(self, action):
        """叠加动作后仍经过原 IU 的幅度裁剪和相位回绕，记录相加后的越界量。"""
        total = self.reference_actions[self.index] + np.clip(action, -1, 1)
        self.composed_clips += int(np.count_nonzero(np.abs(total) > 1))
        observation, reward, done, truncated, info = super().step(total)
        if done:
            info['episode_metrics']['composed_clip_fraction'] = self.composed_clips/(4*self.p.intervals)
        return observation, reward, done, truncated, info


def residual_rollout(dynamics, reference, policy):
    """执行完整固定时长，返回策略实际施加的物理脉冲。"""
    env = ResidualEnv(dynamics, reference)
    obs, _ = env.reset()
    pulse = []
    for _ in range(dynamics.p.intervals):
        obs, _, _, _, info = env.step(policy(obs))
        pulse.append(info['controls'])
    return np.asarray(pulse), info['episode_metrics']


def zero_actor(model):
    """只将均值输出层置零，隐藏层保持随机初始化，Gaussian 标准差按实验分组。"""
    with torch.no_grad():
        model.policy.action_net.weight.zero_()
        model.policy.action_net.bias.zero_()


class ResidualHistory(TrainingHistory):
    """复用回合记录；补零更新、第一次更新和每32回合的确定性表现。"""

    def __init__(self, dynamics, reference, name):
        super().__init__(dynamics, 'iu', 3200)
        self.reference = reference
        self.name = name

    def evaluate(self):
        """打印当前门效果、真实泄漏、占据代价及加权回报，不选择检查点。"""
        _, metrics = residual_rollout(self.dynamics, self.reference,
                                      lambda obs: self.model.predict(obs, deterministic=True)[0])
        row = dict(steps=self.model.num_timesteps, updates=self.model._n_updates, **metrics,
                   penalty=occupation_penalty(metrics, self.dynamics.p),
                   policy_std=self.model.policy.log_std.detach().exp().numpy().tolist())
        self.evaluations.append(row)
        print(json.dumps(dict(name=self.name, checkpoint=row)), flush=True)

    def _on_rollout_start(self):
        """第一次采样批次含8回合，均发生在首次策略更新之前。"""
        if self.model.num_timesteps == 800 or self.model.num_timesteps % self.interval == 0:
            self.evaluate()
        if self.model.num_timesteps == 800:
            print(json.dumps(dict(name=self.name, first_batch=episode_summary(
                dict(episodes=self.episodes), self.dynamics.p))), flush=True)


def measure(dynamics, pulse, destination):
    """相同脉冲用快速和完整 Lindblad 重放；保存未后选择的通道和原始回报。"""
    values = {}
    for method, exact in [('split', False), ('exact', True)]:
        original, history = replay(dynamics, pulse, exact=exact)
        channel = logical_channel(dynamics, pulse, exact=exact)
        measured, coherence = gate_metrics(channel)
        values[method] = dict(with_returns(measured, original), weighted_return_value=weighted_return(
            measured['haar_fidelity'], original['penalty'], WEIGHT))
        np.savez_compressed(destination / f'channel-{method}.npz', superoperator=channel.full(),
                            choi=qt.to_choi(channel).full(), target_coherence=coherence)
        path = destination / f'replay-{method}.json'
        if not path.exists():
            write_json(path, history)
    return values


def plot_results(folder, histories, initial):
    """显示全部种子的确定性曲线；中间点为快速传播，横线为完整传播起点。"""
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
    for name, history in histories.items():
        rows = history['evaluations']
        axes[0].plot([r['steps']/100 for r in rows], [r['haar_fidelity'] for r in rows],
                     'o-', ms=3, label=name)
        axes[1].plot([r['steps']/100 for r in rows], [r['return_value'] for r in rows], 'o-', ms=3)
    for key in ('warm', 'cold'):
        axes[0].axhline(initial[key]['exact']['haar_fidelity'], color='gray', ls=':')
        axes[1].axhline(initial[key]['exact']['weighted_return_value'], color='gray', ls=':')
    axes[0].set_ylabel('Deterministic Haar gate fidelity')
    axes[1].set_ylabel('Deterministic weighted return (w=0.1)')
    for ax in axes:
        ax.set_xlabel('Training episodes')
        ax.grid(alpha=.25)
    axes[0].legend(fontsize=6)
    fig.tight_layout()
    fig.savefig(folder/'warm-start.png', dpi=180)
    plt.close(fig)


def main():
    """固定2种起点×2种探索尺度×2种子；复用完整组，拒绝覆盖已完成总结果。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=lambda s: Path(s).resolve())
    args = parser.parse_args()
    folder = args.output.parent
    folder.mkdir(parents=True, exist_ok=True)
    if args.output.exists():
        raise FileExistsError('Use the completed result')
    started = time.perf_counter()
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    dynamics = Dynamics()
    pulse_data = json.loads(REFERENCE.read_text())
    if pulse_data['dt_us'] != dynamics.p.dt:
        raise ValueError('Reference duration differs')
    pulses = dict(warm=np.asarray(pulse_data['controls']), cold=np.zeros((dynamics.p.intervals, 4)))
    config = dict(seeds=SEEDS, initial_stds=STDS, weight=WEIGHT, training_steps_per_run=STEPS,
                  parameters=asdict(dynamics.p), trpo=TRPO_CONFIG, architecture=[156, 48, 16],
                  observation='original 24 components + index/intervals', initial_actor='zero output layer',
                  action='IU(clip(reference_increment + clip(residual,-1,1),-1,1))',
                  selection='final deterministic policy only', sources=[source_record(REFERENCE)],
                  references=REFERENCES,
                  scripts=[source_record(p) for p in sorted((ROOT/'scripts').glob('*rydberg*.py'))])
    path = folder/'configuration.json'
    if path.exists():
        if json.loads(path.read_text()) != config:
            raise ValueError('Cannot resume changed inputs, settings or scripts')
    else:
        write_json(path, config)
    initial = {}
    for kind, pulse in pulses.items():
        destination = folder/'artifacts'/f'initial-{kind}'
        destination.mkdir(parents=True, exist_ok=True)
        path = destination/'record.json'
        if path.exists():
            initial[kind] = json.loads(path.read_text())
        else:
            actual, _ = residual_rollout(dynamics, pulse, lambda obs: np.zeros(4))
            np.testing.assert_allclose(actual, pulse, atol=1e-10, rtol=0)
            initial[kind] = dict(measure(dynamics, actual, destination),
                                 max_normalized_pulse_error=float(np.max(np.abs((actual-pulse)/dynamics.p.scale))))
            write_json(path, initial[kind])
        print(json.dumps(dict(initial=kind, **initial[kind])), flush=True)
    records, histories = [], {}
    for std in STDS:
        for kind, reference in pulses.items():
            for seed in SEEDS:
                name = f'{kind}-std{std:g}-seed{seed}'
                destination = folder/'artifacts'/name
                destination.mkdir(parents=True, exist_ok=True)
                record_path = destination/'record.json'
                if record_path.exists():
                    record = json.loads(record_path.read_text())
                    history = json.loads((destination/'history.json').read_text())
                else:
                    if (destination/'policy.zip').exists():
                        model = TRPO.load(destination/'policy.zip')
                        history = json.loads((destination/'history.json').read_text())
                        if model.num_timesteps != STEPS or len(history['episodes']) != STEPS//100:
                            raise ValueError('Only complete training may be reused')
                    else:
                        model = make_model(ResidualEnv(dynamics, reference), seed, np.log(std))
                        zero_actor(model)
                        model.save(destination/'initial-policy.zip')
                        model.set_logger(configure(str(destination), ['csv']))
                        callback = ResidualHistory(dynamics, reference, name)
                        train_started = time.perf_counter()
                        model.learn(total_timesteps=STEPS, callback=callback)
                        callback.evaluate()
                        history = dict(episodes=callback.episodes, evaluations=callback.evaluations,
                                       training_seconds=time.perf_counter()-train_started)
                        write_json(destination/'history.json', history)
                        model.save(destination/'policy.zip')
                    pulse, terminal = residual_rollout(dynamics, reference,
                        lambda obs: model.predict(obs, deterministic=True)[0])
                    path = destination/'pulse.json'
                    if not path.exists():
                        write_json(path, dict(dt_us=dynamics.p.dt, units=pulse_data['units'], controls=pulse.tolist()))
                    values = measure(dynamics, pulse, destination)
                    for key in ('haar_fidelity', 'basis_fidelity', 'process_fidelity'):
                        np.testing.assert_allclose(terminal[key], values['split'][key], atol=1e-9)
                    np.testing.assert_allclose(terminal['return_value'], values['split']['weighted_return_value'], atol=1e-9)
                    record = dict(name=name, reference=kind, initial_std=std, seed=seed, **values,
                                  training_steps=model.num_timesteps, updates=model._n_updates,
                                  training_seconds=history['training_seconds'],
                                  first_batch=episode_summary(dict(episodes=history['episodes'][:8]), dynamics.p),
                                  training_episodes=episode_summary(history, dynamics.p),
                                  delta_from_initial={key: values['exact'][key]-initial[kind]['exact'][key]
                                      for key in ('haar_fidelity', 'leakage', 'penalty', 'weighted_return_value')},
                                  split_exact_errors={key: abs(values['exact'][key]-values['split'][key])
                                      for key in ('haar_fidelity', 'penalty', 'weighted_return_value')})
                    write_json(record_path, record)
                records.append(record)
                histories[name] = history
                print(json.dumps(dict(completed=name, exact=record['exact'], delta=record['delta_from_initial'])), flush=True)
    plot_results(folder, histories, initial)
    write_json(args.output, dict(config, initial=initial, records=records, paper_reproduced=False,
        scope='Local residual-policy warm start; not imitation learning or original IU/TRPO reproduction.',
        limitations=['One archived pulse, two learner seeds, 128 episodes each; no robustness or hardware claim.',
                     'Reference pulse was obtained by prior CMA-ES search; its historical cost is not free.',
                     'All groups change observation to 25D and zero-initialize actor output; old runs are context only.',
                     'Local exploration scales and weight; no upstream recommendation or exhaustive tuning.',
                     'Only residual structure is adapted from RPL; not its DDPG/HER or critic warmup.',
                     'Public source read only, no code copied or installed; repository-wide licenses unconfirmed.'],
        elapsed_seconds=time.perf_counter()-started))


if __name__ == '__main__':
    with threadpool_limits(limits=1):
        main()
