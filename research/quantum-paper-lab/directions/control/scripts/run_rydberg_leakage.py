"""从两个归档好脉冲起步，配对比较原目标与显式末端泄漏惩罚。

复用残差环境、TRPO、完整门评分与 Lindblad 重放。协议见
RYDBERG_LEAKAGE_PROTOCOL.md；最终策略是唯一成绩，保存全部种子。
"""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
import time

import matplotlib.pyplot as plt
import numpy as np
from sb3_contrib import TRPO
from stable_baselines3.common.logger import configure
from threadpoolctl import threadpool_limits
import torch

from rydberg_control import Dynamics, initial_states, LOGICAL
from run_rydberg_control import TRPO_CONFIG, make_model, write_json
from run_rydberg_objective_training import ROOT, source_record
from run_rydberg_training_tradeoff import occupation_penalty
from run_rydberg_warm_start import ResidualEnv, ResidualHistory, zero_actor, measure
from rydberg_fidelity_guard import FidelityGuardTRPO

STEPS = 12800
SEEDS = [0, 1]
LAMBDAS = [0., 10.]
STD = .03
ARCHIVE = ROOT/'results/rydberg-warm-start-20261030/artifacts'
REFERENCES = {f'origin{i}': ARCHIVE/f'warm-std0.03-seed{i}' for i in (0, 1)}


class LeakageEnv(ResidualEnv):
    """仅追加末端计算空间外概率惩罚，物理传播及原占据惩罚不变。"""

    def __init__(self, dynamics, reference, leakage_weight):
        super().__init__(dynamics, reference)
        self.leakage_weight = leakage_weight

    def step(self, action):
        """每回合只扣一次 λL；同时保留基础回报，避免跨目标混用。"""
        observation, reward, done, truncated, info = super().step(action)
        if done:
            metrics = info['episode_metrics']
            metrics['weighted_return_value'] = metrics['return_value']
            terminal_cost = self.leakage_weight * metrics['leakage']
            reward -= terminal_cost
            self.episode_return -= terminal_cost
            metrics['return_value'] = self.episode_return
            metrics['leakage_cost'] = terminal_cost
        return observation, reward, done, truncated, info


def leakage_rollout(dynamics, reference, weight, policy):
    """展开策略的全部受限控制段，不截断或重新归一化输出态。"""
    env = LeakageEnv(dynamics, reference, weight)
    obs, _ = env.reset()
    pulse = []
    for _ in range(dynamics.p.intervals):
        obs, _, _, _, info = env.step(policy(obs))
        pulse.append(info['controls'])
    return np.asarray(pulse), info['episode_metrics']


class LeakageHistory(ResidualHistory):
    """沿用原固定打印时点，记录新增目标和不含末端扣分的基础回报。"""

    def __init__(self, dynamics, reference, name, weight):
        super().__init__(dynamics, reference, name)
        self.weight = weight

    def evaluate(self):
        """打印 F、L、P 和标准差；中间结果不参与最终策略选择。"""
        _, metrics = leakage_rollout(self.dynamics, self.reference, self.weight,
            lambda obs: self.model.predict(obs, deterministic=True)[0])
        row = dict(steps=self.model.num_timesteps, updates=self.model._n_updates, **metrics,
                   penalty=occupation_penalty(metrics, self.dynamics.p),
                   policy_std=self.model.policy.log_std.detach().exp().numpy().tolist())
        self.evaluations.append(row)
        print(json.dumps(dict(name=self.name, checkpoint=row)), flush=True)


def population_summary(states):
    """互斥分解末端泄漏：含 e 不含 r、含 r 不含 e、同时含 e/r。

    rr 计入 r_only 一次；不能把双原子激发数直接当作泄漏概率。
    保存每个逻辑输入的全部16个布居，不对计算空间重新归一化。
    """
    diagonal = np.diagonal(states, axis1=1, axis2=2).real
    a, b = np.divmod(np.arange(16), 4)
    e, r = (a == 2) | (b == 2), (a == 3) | (b == 3)
    masks = dict(e_only=e & ~r, r_only=r & ~e, e_and_r=e & r)
    per_input = {key: diagonal[:, mask].sum(1).tolist() for key, mask in masks.items()}
    per_input['leakage'] = (1-diagonal[:, LOGICAL].sum(1)).tolist()
    return dict(mean={key: float(np.mean(value)) for key, value in per_input.items()},
                per_input=per_input, populations=diagonal.tolist())


def population_replay(dynamics, pulse, destination):
    """完整 Lindblad 逐段传播四个基态，保存泄漏成分与原始布居。"""
    path = destination/'populations-exact.json'
    if path.exists():
        return json.loads(path.read_text())[-1]
    states = initial_states()
    history = []
    for index, control in enumerate(pulse, 1):
        states, _ = dynamics.advance(states, control, exact=True)
        history.append(dict(time_us=index*dynamics.p.dt, **population_summary(states)))
    write_json(path, history)
    return history[-1]


def success(final, initial):
    """训练前固定：F 下降至多0.002且末端泄漏至少减半。"""
    return bool(final['haar_fidelity'] >= initial['haar_fidelity']-.002
                and final['leakage'] <= .5*initial['leakage'])


def plot_results(folder, histories, initial):
    """按两条起点分行画出所有组的 F、泄漏和 P，含完整传播起点横线。"""
    fig, axes = plt.subplots(2, 3, figsize=(13, 7), squeeze=False)
    for row, origin in enumerate(REFERENCES):
        for col, (key, label) in enumerate([('haar_fidelity', 'Haar gate fidelity'),
                                           ('leakage', 'Terminal leakage'), ('penalty', 'Occupation cost P')]):
            ax = axes[row, col]
            for name, history in histories.items():
                if name.startswith(origin):
                    points = history['evaluations']
                    ax.plot([p['steps']/100 for p in points], [p[key] for p in points], 'o-',
                            ms=3, label=name.replace(origin+'-', ''))
            ax.axhline(initial[origin]['exact'][key], color='gray', ls=':')
            ax.set(xlabel='Training episodes', ylabel=label, title=origin)
            ax.grid(alpha=.25)
        axes[row, 0].legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(folder/'leakage-training.png', dpi=180)
    plt.close(fig)


def run(output, seeds=SEEDS, protocol=ROOT/'RYDBERG_LEAKAGE_PROTOCOL.md',
        weights=LAMBDAS, fidelity_guard=False):
    """固定预算运行指定学习种子；起点始终是归档的两条脉冲。"""
    folder = output.parent
    folder.mkdir(parents=True, exist_ok=True)
    if output.exists():
        raise FileExistsError('Use the completed result')
    started = time.perf_counter()
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    dynamics = Dynamics()
    config = dict(seeds=list(seeds), leakage_weights=list(weights), initial_std=STD, steps_per_run=STEPS,
                  fidelity_guard=fidelity_guard,
                  parameters=asdict(dynamics.p), trpo=TRPO_CONFIG, occupation_weight=.1,
                  architecture=[156, 48, 16], observation='24 original + time',
                  initial_actor='fresh hidden layers, zero mean output; no optimizer resume',
                  selection='final deterministic policy only',
                  success='F >= initial F - 0.002 and L <= 0.5 initial L; exact Lindblad',
                  protocol=source_record(protocol),
                  sources=[source_record(p/f) for p in REFERENCES.values() for f in ('pulse.json', 'record.json')],
                  scripts=[source_record(p) for p in sorted((ROOT/'scripts').glob('*rydberg*.py'))])
    path = folder/'configuration.json'
    if path.exists():
        if json.loads(path.read_text()) != config:
            raise ValueError('Cannot resume changed settings, inputs or scripts')
    else:
        write_json(path, config)
    initial, pulses = {}, {}
    for origin, source in REFERENCES.items():
        data = json.loads((source/'pulse.json').read_text())
        if data['dt_us'] != dynamics.p.dt:
            raise ValueError('Reference duration differs')
        pulses[origin] = np.asarray(data['controls'])
        previous = json.loads((source/'record.json').read_text())
        destination = folder/'artifacts'/f'initial-{origin}'
        destination.mkdir(parents=True, exist_ok=True)
        actual, metrics = leakage_rollout(dynamics, pulses[origin], 0, lambda obs: np.zeros(4))
        np.testing.assert_allclose(actual, pulses[origin], atol=1e-10, rtol=0)
        np.testing.assert_allclose(metrics['haar_fidelity'], previous['split']['haar_fidelity'], atol=1e-10)
        population = population_replay(dynamics, actual, destination)
        np.testing.assert_allclose(population['mean']['leakage'], previous['exact']['leakage'], atol=1e-9)
        initial[origin] = dict(exact=previous['exact'], split=previous['split'], population=population)
        print(json.dumps(dict(initial=origin, **initial[origin])), flush=True)
    records, histories = [], {}
    for origin, reference in pulses.items():
        for weight in weights:
            for seed in seeds:
                name = f'{origin}-lambda{weight:g}-seed{seed}'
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
                        model = make_model(LeakageEnv(dynamics, reference, weight), seed, np.log(STD),
                            model_class=FidelityGuardTRPO if fidelity_guard else TRPO)
                        zero_actor(model)
                        model.save(destination/'initial-policy.zip')
                        model.set_logger(configure(str(destination), ['csv']))
                        callback = LeakageHistory(dynamics, reference, name, weight)
                        train_started = time.perf_counter()
                        if fidelity_guard:
                            model.attach_guard(lambda: leakage_rollout(dynamics, reference, weight,
                                lambda obs: model.predict(obs, deterministic=True)[0])[1], name)
                        model.learn(total_timesteps=STEPS, callback=callback)
                        callback.evaluate()
                        history = dict(episodes=callback.episodes, evaluations=callback.evaluations,
                                       training_seconds=time.perf_counter()-train_started)
                        if fidelity_guard:
                            history['guard'] = dict(initial=model.guard_initial, updates=model.guard_updates,
                                evaluation_seconds=model.guard_seconds,
                                evaluation_rollouts=1+len(model.guard_updates))
                        write_json(destination/'history.json', history)
                        model.save(destination/'policy.zip')
                    pulse, terminal = leakage_rollout(dynamics, reference, weight,
                        lambda obs: model.predict(obs, deterministic=True)[0])
                    if not (destination/'pulse.json').exists():
                        write_json(destination/'pulse.json', dict(dt_us=dynamics.p.dt,
                            units=data['units'], controls=pulse.tolist()))
                    values = measure(dynamics, pulse, destination)
                    for value in values.values():
                        value['leakage_return_value'] = value['weighted_return_value']-weight*value['leakage']
                    np.testing.assert_allclose(terminal['return_value'], values['split']['leakage_return_value'], atol=1e-9)
                    population = population_replay(dynamics, pulse, destination)
                    np.testing.assert_allclose(population['mean']['leakage'], values['exact']['leakage'], atol=1e-9)
                    record = dict(name=name, origin=origin, leakage_weight=weight, seed=seed, **values,
                                  population=population, success=success(values['exact'], initial[origin]['exact']),
                                  training_steps=model.num_timesteps, updates=model._n_updates,
                                  training_seconds=history['training_seconds'],
                                  delta_from_initial={key: values['exact'][key]-initial[origin]['exact'][key]
                                      for key in ('haar_fidelity', 'leakage', 'penalty')},
                                  split_exact_errors={key: abs(values['exact'][key]-values['split'][key])
                                      for key in ('haar_fidelity', 'leakage', 'penalty', 'leakage_return_value')})
                    if fidelity_guard:
                        guard = history['guard']
                        record['guard'] = dict(accepted=sum(r['accepted'] for r in guard['updates']),
                            rejected=sum(not r['accepted'] for r in guard['updates']),
                            evaluation_rollouts=guard['evaluation_rollouts'],
                            evaluation_seconds=guard['evaluation_seconds'])
                    write_json(record_path, record)
                records.append(record)
                histories[name] = history
                print(json.dumps(dict(completed=name, exact=record['exact'], success=record['success'])), flush=True)
    plot_results(folder, histories, initial)
    write_json(output, dict(config, initial=initial, records=records, paper_reproduced=False,
        scope='Local terminal-leakage training; optional deterministic fidelity guard, not original IU/TRPO reproduction.',
        limitations=[f'Two related archived pulses, {len(seeds)} learner seeds, 128 episodes each; no robustness or hardware claim.',
                     'Historical CMA search and warm-start training are additional costs, not free priors.',
                     'Lambda 10 and success tolerance are local fixed choices, not an upstream prescription.',
                     'Haar fidelity already includes leakage; the additional term changes its weight.',
                     'No end-to-end guarantee from the soft penalty; final failures must remain reported.'],
        elapsed_seconds=time.perf_counter()-started))


def main():
    """保留原两学习种子的命令行入口。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=lambda s: Path(s).resolve())
    run(parser.parse_args().output)


if __name__ == '__main__':
    with threadpool_limits(limits=1):
        main()
