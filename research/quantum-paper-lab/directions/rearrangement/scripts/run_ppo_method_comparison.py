"""Same-checkpoint, equal-budget 2x2 comparison of two paper-method statements."""
import argparse
import json
from pathlib import Path
import time
import numpy as np
import torch
from stable_baselines3 import PPO
from stable_baselines3.common.monitor import Monitor
from paper_1d import evaluate_episode, sha256, summarize, seeded_inputs
from ppo_environment import Rearrangement1D
from ppo_method import load_branch, mode_diagnostic, state_digest
from ppo_training import TrainingRecord, diagnose, reward_check

ROOT = Path(__file__).resolve().parents[1]
BRANCHES = {
    'sb3_default': (False, False),
    'one_step_critic': (False, True),
    'argmax_collection': (True, False),
    'argmax_one_step': (True, True),
}


class MethodRecord(TrainingRecord):
    """在共同训练记录之外，对首个与每 4096 步 rollout 做无优化器更新的模式诊断。"""
    def __init__(self, output):
        """初始化本分支输出目录与 BatchNorm 模式探针记录。"""
        super().__init__(output)
        self.mode_probes = []

    def _on_rollout_end(self):
        """采集结束、更新之前调用模式探针；探针会恢复网络状态。"""
        if not self.mode_probes or self.n_calls % 4096 == 0:
            self.mode_probes.append(dict(total_timesteps=self.num_timesteps,
                                        **mode_diagnostic(self.model)))


def main():
    """从同一 checkpoint 运行 2×2 方法对照，校验初始权重/Adam及保存重载一致性。

    预算为环境步数；确定性与随机评估共用初态，后者只是小样本诊断。
    结果、权重和进度分别写各分支目录，拒绝覆盖已存在的分支。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--checkpoint', type=Path, default=ROOT/'results/ppo-comparison-20261027/ppo_continued.zip')
    parser.add_argument('--additional-timesteps', type=int, default=16384)
    parser.add_argument('--episodes', type=int, default=1000)
    parser.add_argument('--stochastic-episodes', type=int, default=32)
    args = parser.parse_args()
    if args.additional_timesteps < 32 or args.additional_timesteps % 32:
        parser.error('additional timesteps must be positive and a multiple of 32')
    if args.episodes < 1 or not 0 <= args.stochastic_episodes <= args.episodes:
        parser.error('require episodes > 0 and 0 <= stochastic episodes <= episodes')
    output = args.output.parent
    output.mkdir(parents=True, exist_ok=True)
    if args.output.exists() or any((output/name).exists() for name in BRANCHES):
        parser.error('refusing to overwrite a result or branch directory')
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    config_path = ROOT/'configs/ppo-method-v1.json'
    config = json.loads(config_path.read_text())
    source = PPO.load(args.checkpoint, device='cpu')
    if source.observation_space.shape != (2, 50):
        parser.error('this comparison requires a 50-site checkpoint')
    source_state = state_digest(source.get_parameters())
    inputs = seeded_inputs(50, args.episodes)
    data = dict(scope='Two paper-method interpretations; partial reference implementation',
        config=config, config_sha256=sha256(config_path),
        source_checkpoint=str(args.checkpoint.relative_to(ROOT)) if args.checkpoint.is_relative_to(ROOT) else args.checkpoint.name,
        source_checkpoint_sha256=sha256(args.checkpoint), source_parameters_sha256=source_state,
        previous_timesteps=source.num_timesteps, additional_timesteps_per_branch=args.additional_timesteps,
        protocol=dict(sites=50, seed=source.seed, evaluation_seeds=[19100, 19100+args.episodes-1],
                      stochastic_episodes=args.stochastic_episodes, max_steps=10000,
                      loading_probability=.6, roi_fraction=.4, evaluation_mode='frozen BatchNorm',
                      shared_initial_weights_and_adam=True, shared_environment_seed=True,
                      note='RNG reset on load; trajectories diverge with branch actions. Not uninterrupted continuation.'),
        reward_check=reward_check(), paper_reproduced=False, branches={})
    for name, (argmax, one_step) in BRANCHES.items():
        branch = output/name
        branch.mkdir()
        env = Monitor(Rearrangement1D(), filename=str(branch/'training.monitor.csv'))
        model = load_branch(args.checkpoint, env, argmax_collection=argmax, one_step_critic=one_step)
        initial_digest = state_digest(model.get_parameters())
        if initial_digest != source_state:
            raise RuntimeError('Branch did not restore identical weights and optimizer')
        callback = MethodRecord(branch)
        start = time.perf_counter()
        print(f'{name}: training from {model.num_timesteps} for {args.additional_timesteps} steps', flush=True)
        model.learn(total_timesteps=args.additional_timesteps, reset_num_timesteps=False, callback=callback)
        seconds = time.perf_counter()-start
        checkpoint = branch/'model.zip'
        model.save(checkpoint)
        trained_digest = state_digest(model.get_parameters())
        env.close()
        model = PPO.load(checkpoint, device='cpu')
        if state_digest(model.get_parameters()) != trained_digest:
            raise RuntimeError('Save/reload changed weights or optimizer')
        comparisons = {}
        for deterministic, count in ((True, args.episodes), (False, args.stochastic_episodes)):
            rows = []
            for seed, state in inputs[:count]:
                torch.manual_seed(seed+200000)
                result = evaluate_episode(state, lambda obs: model.predict(obs, deterministic=deterministic)[0],
                                          deterministic=deterministic)
                rows.append(dict(result, seed=seed))
            mode = 'deterministic' if deterministic else 'stochastic'
            comparisons[mode] = dict(summary=summarize(rows), records=rows)
            print(f'{name} {mode}: {comparisons[mode]["summary"]["successes"]}/{count}', flush=True)
        result = dict(argmax_collection=argmax, one_step_critic=one_step,
            initial_parameters_sha256=initial_digest, final_parameters_sha256=trained_digest,
            checkpoint_sha256=sha256(checkpoint), actual_timesteps=model.num_timesteps,
            training_seconds=seconds, completed_training_episodes=callback.episodes,
            batchnorm_probes=callback.mode_probes, comparisons=comparisons,
            initial_action_diagnostic=diagnose(model, inputs))
        (branch/'metrics.json').write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n')
        data['branches'][name] = result
        (output/'progress.json').write_text(json.dumps(dict(completed_branches=list(data['branches'])), indent=2)+'\n')
    args.output.write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n')
    print('Method comparison saved.', flush=True)


if __name__ == '__main__':
    main()
