"""用真实 TRPO 更新检查拒绝恢复、critic保留和模型保存；分数强制控制分支。"""
from pathlib import Path
import sys

import numpy as np
from sb3_contrib import TRPO
from threadpoolctl import threadpool_limits
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
from rydberg_control import Dynamics, Parameters
from run_rydberg_leakage import LeakageEnv
from rydberg_fidelity_guard import FidelityGuardTRPO


def test_actor_restore_including_std_critic_retained_and_save(tmp_path):
    """首批拒绝时 actor逐位恢复且critic已更新；次批接受并能用标准TRPO加载。"""
    with threadpool_limits(limits=1):
        env = LeakageEnv(Dynamics(Parameters(duration=.016, intervals=4)), np.zeros((4, 4)), 10)
        model = FidelityGuardTRPO('MlpPolicy', env, n_steps=8, batch_size=4, seed=5,
            n_critic_updates=1, cg_max_steps=3, policy_kwargs=dict(net_arch=dict(pi=[8], vf=[8])), device='cpu')
        scores = iter([.9, .8, .95])
        candidates = []

        def evaluate():
            candidates.append({k: v.detach().clone() for k, v in model.policy.named_parameters()})
            return dict(haar_fidelity=next(scores), leakage=.01)

        model.attach_guard(evaluate, 'test')
        model.learn(total_timesteps=8)
        assert not model.guard_updates[0]['accepted']
        for name, value in model.actor_parameters().items():
            assert torch.equal(value, candidates[0][name])
        assert any(not torch.equal(candidates[1][k], candidates[0][k]) for k in model.actor_parameters())
        assert not torch.equal(candidates[1]['log_std'], candidates[0]['log_std'])
        assert any(not torch.equal(v, candidates[0][k]) for k, v in model.policy.named_parameters() if 'value' in k)
        model.learn(total_timesteps=8, reset_num_timesteps=False)
        assert model.guard_updates[1]['accepted']
        for name, value in model.policy.named_parameters():
            assert torch.equal(value, candidates[2][name])
        model.save(tmp_path/'policy.zip')
        restored = TRPO.load(tmp_path/'policy.zip')
        obs, _ = env.reset()
        np.testing.assert_array_equal(model.predict(obs, deterministic=True)[0], restored.predict(obs, deterministic=True)[0])
