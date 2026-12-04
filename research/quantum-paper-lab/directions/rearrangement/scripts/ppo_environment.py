"""Gymnasium adapter for the 1D task in arXiv:2401.04893v1, Algorithm 1.

Only the task and CNN feature adapter are implemented here; PPO comes from SB3.
The paper does not specify reward precedence: this adapter adds all reward terms.
"""
import gymnasium as gym
from gymnasium import spaces
import numpy as np
from torch import nn
from stable_baselines3.common.torch_layers import BaseFeaturesExtractor


class Rearrangement1D(gym.Env):
    """一维占据重排 Gymnasium 环境，共用于 PPO、随机策略和相邻调度评估。

    观测 shape=(2, sites)，动作为源位点索引；中央 40% 是目标区。奖励采用
    占据、完成、无效动作、步成本相加的本地解释，原文优先级尚未明确。"""
    metadata = {'render_modes': []}

    def __init__(self, sites=50, max_steps=10000):
        """设置位点数与每回合最大尝试动作数；sites 至少 20 且为 10 的倍数。"""
        if sites < 20 or sites % 10:
            raise ValueError('sites must be a multiple of 10 and at least 20')
        self.sites, self.max_steps = sites, max_steps
        self.target = slice(3*sites//10, 7*sites//10)
        self.observation_space = spaces.Box(0., 1., shape=(2, sites), dtype=np.float32)
        self.action_space = spaces.Discrete(sites)

    def observation(self):
        """返回 float32 的完整占据和目标区占据两通道；目标区外第二通道为零。"""
        roi = np.zeros(self.sites, dtype=np.float32)
        roi[self.target] = self.state[self.target]
        return np.stack([self.state, roi]).astype(np.float32)

    def info(self):
        """返回目标占据数、目标大小、原子数及是否填满；不改变环境。"""
        return dict(filled=int(self.state[self.target].sum()),
                    target_sites=4*self.sites//10, atoms=int(self.state.sum()),
                    success=bool(np.all(self.state[self.target])))

    def reset(self, *, seed=None, options=None):
        """按 seed 以 0.6 概率生成初态，或复制 options[occupancy] 二值向量。

        返回 (observation, info)，计步清零；初态已满由 info.success 标记。"""
        super().reset(seed=seed)
        occupancy = (options or {}).get('occupancy')
        if occupancy is None:
            self.state = (self.np_random.random(self.sites) < .6).astype(np.int8)
        else:
            self.state = np.asarray(occupancy).copy()
            if self.state.shape != (self.sites,) or not np.isin(self.state, [0, 1]).all():
                raise ValueError('occupancy must be a binary array of length sites')
            self.state = self.state.astype(np.int8)
        self.steps = 0
        self.ended = False
        return self.observation(), self.info()

    def step(self, action):
        """执行一次向中心的相邻尝试，返回 Gymnasium 五元组。

        空源或被占目标不移动但仍计步；填满优先于超时终止。奖励无物理单位，
        原子总数守恒；已结束后需 reset，非法动作索引会报错。"""
        if self.ended:
            raise RuntimeError('reset is required after termination')
        if not self.action_space.contains(action):
            raise ValueError('invalid action index')
        destination = action + (1 if action < self.sites//2 else -1)
        moved = bool(self.state[action] and not self.state[destination])
        if moved:
            self.state[action], self.state[destination] = 0, 1
        self.steps += 1
        info = self.info()
        terminated = info['success']
        truncated = self.steps >= self.max_steps and not terminated
        self.ended = terminated or truncated
        reward = .1*info['filled'] + float(terminated) - .1*(not moved) - .01
        return self.observation(), reward, terminated, truncated, dict(info, moved=moved)


class PaperCNN(BaseFeaturesExtractor):
    """Paper's 2→4→8→12 channels, kernels 7/5/3, BN/ReLU; separate actor/critic."""
    def __init__(self, observation_space):
        """按正文卷积尺寸建立 SB3 特征提取器，输出维数为 12*(sites-12)。"""
        super().__init__(observation_space, 12*(observation_space.shape[1]-12))
        self.network = nn.Sequential(
            nn.Conv1d(2, 4, 7), nn.BatchNorm1d(4), nn.ReLU(),
            nn.Conv1d(4, 8, 5), nn.BatchNorm1d(8), nn.ReLU(),
            nn.Conv1d(8, 12, 3), nn.BatchNorm1d(12), nn.ReLU(), nn.Flatten())

    def forward(self, observations):
        """将 (batch, 2, sites) 张量编码为展平特征，训练/推理模式由 SB3 控制。"""
        return self.network(observations)
