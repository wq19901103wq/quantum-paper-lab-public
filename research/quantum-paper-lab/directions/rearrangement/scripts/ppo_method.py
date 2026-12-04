"""Small SB3 extensions for explicit statements in arXiv:2401.04893v1.

These isolate two interpretations, not a claim of the unavailable author code.
Argmax collection is literal Section 3 behavior; it is not standard on-policy
categorical PPO sampling. PPO losses, optimizer and collection remain SB3 code.
"""
import copy
import hashlib
import json
import numpy as np
import torch
from stable_baselines3 import PPO
from stable_baselines3.common.buffers import RolloutBuffer
from stable_baselines3.common.policies import ActorCriticPolicy


class OneStepCriticBuffer(RolloutBuffer):
    """Keep actor GAE (Eq. 5); use a detached, rollout-time TD target (Eq. 7).

    True termination has zero bootstrap. SB3 already adds timeout bootstrap
    to rewards, so a reset boundary must not bootstrap a second time. The paper
    does not specify detachment, per-epoch recomputation or terminal handling.
    """
    def compute_returns_and_advantage(self, last_values, dones):
        """先复用 SB3 计算 actor GAE，再将 critic returns 替为 rollout 时固定的一步 TD。

        真终态不 bootstrap；TimeLimit 的补值已在 SB3 reward 内，reset 边界不再补一次。"""
        super().compute_returns_and_advantage(last_values, dones)
        next_values = np.concatenate((self.values[1:], last_values.detach().cpu().numpy().reshape(1, -1)))
        next_nonterminal = np.concatenate((1. - self.episode_starts[1:],
                                          1. - np.asarray(dones, dtype=np.float32).reshape(1, -1)))
        self.returns = self.rewards + self.gamma * next_values * next_nonterminal


class CollectionPolicy(ActorCriticPolicy):
    """只控制采集 forward 的 argmax 开关；predict 的随机/确定性评估接口保持 SB3 行为。"""
    def __init__(self, *args, argmax_collection=False, **kwargs):
        """保存 argmax_collection，再将其余参数原样交给 SB3 ActorCriticPolicy。"""
        self.argmax_collection = argmax_collection
        super().__init__(*args, **kwargs)

    def forward(self, obs, deterministic=False):
        # SB3 collect_rollouts calls forward. predict() uses _predict instead,
        # preserving both deterministic and stochastic evaluation modes.
        """返回采集动作、value、log_prob；开关为真时按原文字面选概率最大的动作。"""
        return super().forward(obs, deterministic=deterministic or self.argmax_collection)


def load_branch(checkpoint, env, *, argmax_collection=False, one_step_critic=False):
    """从 checkpoint 恢复 SB3 权重与 Adam，注入采集和 critic 两个可选差异。

    env 为新训练环境，固定 CPU；加载会重置随机数与轨迹，不能称为逐位无缝续训。"""
    saved = PPO.load(checkpoint, device='cpu')
    policy_kwargs = dict(saved.policy_kwargs, argmax_collection=argmax_collection)
    return PPO.load(checkpoint, env=env, device='cpu', custom_objects=dict(
        policy_class=CollectionPolicy, policy_kwargs=policy_kwargs,
        rollout_buffer_class=OneStepCriticBuffer if one_step_critic else RolloutBuffer))


def state_digest(value):
    """Stable digest of weights AND Adam tensors, independent of zip timestamps."""
    digest = hashlib.sha256()

    def visit(item):
        """递归按稳定顺序写入张量 dtype/shape/字节、字典键与标量，忽略压缩包时间戳。"""
        if isinstance(item, torch.Tensor):
            array = item.detach().cpu().contiguous().numpy()
            digest.update(str((array.dtype, array.shape)).encode())
            digest.update(array.tobytes())
        elif isinstance(item, dict):
            for key in sorted(item, key=lambda k: (type(k).__name__, str(k))):
                visit(key)
                visit(item[key])
        elif isinstance(item, (list, tuple)):
            digest.update(str(type(item).__name__).encode())
            for child in item:
                visit(child)
        else:
            digest.update(json.dumps(item, sort_keys=True).encode() + b'\0')

    visit(value)
    return digest.hexdigest()


def mode_diagnostic(model):
    """Compare a real rollout batch before any optimizer step; restore BN state."""
    policy = model.policy
    before = copy.deepcopy(policy.state_dict())
    was_training = policy.training
    buffer = model.rollout_buffer
    obs = torch.as_tensor(buffer.observations.reshape((-1, *model.observation_space.shape)), device=model.device)
    actions = torch.as_tensor(buffer.actions.reshape(-1), device=model.device).long()
    old_logs = torch.as_tensor(buffer.log_probs.reshape(-1), device=model.device)
    try:
        with torch.no_grad():
            policy.set_training_mode(False)
            eval_values, eval_logs, _ = policy.evaluate_actions(obs, actions)
            policy.set_training_mode(True)
            train_values, train_logs, _ = policy.evaluate_actions(obs, actions)
            ratios = (train_logs - eval_logs).exp()
            clip = float(model.clip_range(model._current_progress_remaining))
            result = dict(batch_size=len(actions), optimizer_steps_during_probe=0,
                eval_vs_collection_logprob_max_abs=float((eval_logs-old_logs).abs().max()),
                train_vs_eval_ratio_min=float(ratios.min()),
                train_vs_eval_ratio_max=float(ratios.max()),
                train_vs_eval_ratio_mean_abs_error=float((ratios-1).abs().mean()),
                outside_clip_fraction=float(((ratios < 1-clip) | (ratios > 1+clip)).float().mean()),
                value_mean_abs_change=float((train_values-eval_values).abs().mean()))
    finally:
        policy.load_state_dict(before)
        policy.set_training_mode(was_training)
    result['policy_state_restored'] = state_digest(before) == state_digest(policy.state_dict())
    return result
