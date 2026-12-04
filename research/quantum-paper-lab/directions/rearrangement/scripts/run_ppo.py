"""Train a bounded SB3 reference implementation, then evaluate held-out seeds."""
import argparse
import hashlib
import json
from pathlib import Path
import time
import numpy as np
import torch
from stable_baselines3 import PPO
from stable_baselines3.common.env_checker import check_env
from ppo_environment import PaperCNN, Rearrangement1D
from paper_1d import evaluate_episode, seeded_inputs


def checks():
    """验证 Gymnasium 接口、相邻移动、守恒、奖励、终止/超时及可重复初态。"""
    env = Rearrangement1D(sites=20, max_steps=2)
    check_env(env, warn=True)
    state = np.zeros(20, dtype=np.int8); state[5] = 1
    env.reset(options={'occupancy': state})
    obs, reward, end, limit, info = env.step(5)
    assert obs[0, 6] == 1 and obs[0, 5] == 0 and info['atoms'] == 1
    assert info['moved'] and abs(reward-.09) < 1e-8 and not end
    obs, reward, end, limit, info = env.step(5)
    assert not info['moved'] and limit and abs(reward+.01) < 1e-8
    state[:] = 0; state[6:14] = 1; state[6] = 0; state[5] = 1
    env.reset(options={'occupancy': state})
    _, reward, end, limit, info = env.step(5)
    assert end and not limit and abs(reward-1.79) < 1e-8
    a = env.reset(seed=712)[0]; b = env.reset(seed=712)[0]
    np.testing.assert_array_equal(a, b)
    return ['gymnasium/SB3 API', 'adjacent move and conservation', 'invalid move penalty',
            'time limit', 'full ROI termination and additive reward', 'seed reproducibility']


def main():
    """用 SB3 短训练后保存重载，并用 8 个留出初态评估随机与确定性策略。

    默认 8192 环境步、CPU 单线程；输出权重和逐回合指标，不声称已达论文收敛。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--timesteps', type=int, default=8192)
    args = parser.parse_args()
    if args.timesteps <= 0:
        parser.error('timesteps must be positive')
    passed = checks()
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    env = Rearrangement1D()
    model = PPO('MlpPolicy', env, seed=1701, device='cpu', n_steps=32, batch_size=32,
                n_epochs=8, learning_rate=2e-4, gamma=.98, gae_lambda=.95,
                policy_kwargs=dict(features_extractor_class=PaperCNN,
                    share_features_extractor=False, net_arch=dict(pi=[128], vf=[128]),
                    activation_fn=torch.nn.ReLU), verbose=0)
    started = time.perf_counter()
    model.learn(total_timesteps=args.timesteps)
    train_seconds = time.perf_counter()-started
    checkpoint = args.output.parent / 'ppo_reference.zip'
    model.save(checkpoint)
    # Exercise saved-model loading, not just the in-memory policy.
    loaded = PPO.load(checkpoint, device='cpu')
    rows = []
    for seed, state in seeded_inputs(50, 8, first_seed=9100):
        for method in ('uniform_random', 'ppo_deterministic'):
            rng = np.random.default_rng(seed+100000)
            action_fn = (lambda obs: rng.integers(50)) if method == 'uniform_random' else (
                lambda obs: loaded.predict(obs, deterministic=True)[0])
            # Keep the original non-fast-forward execution and result fields.
            result = evaluate_episode(state, action_fn)
            rows.append(dict(seed=seed, method=method, initial=state.astype(int).tolist(),
                initial_atoms=int(state.sum()), **{key: result[key] for key in
                    ('final', 'success', 'truncated', 'steps', 'valid_moves', 'reward')}))
    args.output.write_text(json.dumps(dict(
        scope='1D paper-informed SB3 reference, short CPU training; no author weights or paper-level convergence claim',
        paper='https://arxiv.org/html/2401.04893v1', implementation_checks=passed,
        sites=50, loading_probability=.6, roi_fraction=.4, max_episode_steps=10000,
        reward_convention='additive occupancy + terminal - invalid - step terms; paper precedence unspecified',
        train_seed=1701, requested_timesteps=args.timesteps, actual_timesteps=model.num_timesteps,
        train_seconds=train_seconds, optimizer='Stable-Baselines3 PPO 2.7.1',
        differences=[f'{model.num_timesteps}-step integration run versus paper up to 10000 episodes',
                     'SB3 on-policy stochastic training; deterministic held-out evaluation',
                     'SB3 default clip/value/entropy/Adam settings where paper is unspecified',
                     '1D only; no 2D hierarchical policy or hardware waveform'],
        checkpoint_sha256=hashlib.sha256(checkpoint.read_bytes()).hexdigest(), records=rows), indent=2)+'\n')
    print('SB3 training, checkpoint reload, task checks and held-out evaluation completed.')


if __name__ == '__main__':
    main()
