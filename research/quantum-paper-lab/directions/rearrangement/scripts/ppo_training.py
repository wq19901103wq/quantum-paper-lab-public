"""PPO 训练记录与诊断，共用于续训和论文方法对照。

复用 SB3 的 callback、策略分布与权重接口。奖励反例只解释本地相加约定；
不把这个约定标作作者实现。所有诊断量均保留失败样本。
"""
from collections import Counter
import json
import numpy as np
import torch
from stable_baselines3.common.callbacks import BaseCallback
from ppo_environment import Rearrangement1D
from paper_1d import valid_actions


class TrainingRecord(BaseCallback):
    """SB3 callback：记录 Monitor 回合与每 4096 次采集调用的进度，不更新策略。"""
    def __init__(self, output):
        """指定已存在的输出目录并初始化本次续训回合列表；旧训练历史不混入。"""
        super().__init__()
        self.output = output
        self.episodes = []

    def _on_step(self):
        """读取 infos 中已完成的回合并定期写进度；返回 True 让 SB3 继续训练。"""
        for info in self.locals['infos']:
            if 'episode' in info:
                self.episodes.append(dict(info['episode'], success=info['success'],
                                          total_timesteps=self.num_timesteps))
        if self.n_calls % 4096 == 0:
            progress = dict(total_timesteps=self.num_timesteps, episodes=self.episodes)
            (self.output/'training-progress.json').write_text(json.dumps(progress, indent=2)+'\n')
            print(f'Training: {self.num_timesteps} total steps, {len(self.episodes)} new episodes', flush=True)
        return True


def diagnose(model, inputs):
    """对 (seed, occupancy) 初态列表测量 argmax 合法性与合法动作总概率。

    固定 BatchNorm 推理模式且不求梯度；返回动作分布和逐例记录，不掩码或重选动作。"""
    rows = []
    model.policy.set_training_mode(False)
    with torch.no_grad():
        for seed, state in inputs:
            env = Rearrangement1D(sites=len(state))
            obs, _ = env.reset(options={'occupancy': state})
            probs = model.policy.get_distribution(torch.tensor(obs[None])).distribution.probs[0].numpy()
            action = int(probs.argmax())
            valid = valid_actions(state)
            rows.append(dict(seed=seed, action=action, valid=bool(action in valid),
                             max_probability=float(probs[action]),
                             valid_probability=float(probs[valid].sum())))
    return dict(argmax_counts=dict(Counter(str(r['action']) for r in rows)),
                valid_argmax=sum(r['valid'] for r in rows), episodes=len(rows), records=rows)


def reward_check():
    # A state with 19/20 occupied target sites can finish in one valid move.
    # Compare finishing now with one known invalid action followed by finishing.
    """构造 19/20 已满的固定初态，比较立即完成与等待一步再完成的折扣回报。

    只核对本地相加奖励在 gamma=0.98 下的激励，不能据此断定所有学习失败的原因。"""
    state = np.zeros(50, dtype=np.int8); state[15:35] = 1
    state[15], state[14] = 0, 1
    env = Rearrangement1D(); env.reset(options={'occupancy': state})
    _, finish, end, _, _ = env.step(14)
    assert end
    env.reset(options={'occupancy': state})
    _, wait, end, _, _ = env.step(0)
    assert not end
    _, finish_later, end, _, _ = env.step(14)
    assert end
    return dict(convention='existing additive interpretation, not established author code',
                gamma=.98, finish_now_return=finish, wait_one_step_reward=wait,
                wait_then_finish_return=wait+.98*finish_later,
                interpretation='Under this interpretation delaying completion is rewarded; this alone does not identify the cause of every learned-policy failure.')

