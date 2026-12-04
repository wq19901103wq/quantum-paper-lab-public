"""给现有 TRPO 增加确定性门效果接受条件，不重写策略梯度或价值学习。

参考 CPO 作者实现的约束检查与失败恢复思路；这里没有实现 CPO 的约束梯度、
二次规划或理论保证。只适用于本项目独立 actor/critic、无状态特征提取的 MLP。
"""
import json
import time

import numpy as np
from sb3_contrib import TRPO
import torch


class FidelityGuardTRPO(TRPO):
    """每次标准 TRPO 更新后，若确定性 Haar F 下降，则仅恢复 actor（含 σ）。"""

    def actor_parameters(self):
        """与当前 MLP 的策略分支一致；拒绝有共享可训练特征的其他网络。"""
        actors = {}
        for name, parameter in self.policy.named_parameters():
            if name == 'log_std' or name.startswith(('mlp_extractor.policy_net.', 'action_net.')):
                actors[name] = parameter
            elif not name.startswith(('mlp_extractor.value_net.', 'value_net.')):
                raise ValueError(f'Unsupported shared/custom parameter: {name}')
        return actors

    def attach_guard(self, evaluator, name):
        """训练前计算零更新起点；评估函数必须独立传播且不抽取随机动作。"""
        self.actor_parameters()
        self.guard_evaluator = evaluator
        self.guard_name = name
        self.guard_updates = []
        started = time.perf_counter()
        self.guard_current = evaluator()
        self.guard_seconds = time.perf_counter()-started
        self.guard_initial = dict(self.guard_current)

    def _excluded_save_params(self):
        """模型保留记录，但不把含仿真器的闭包写入 zip。加载后续训需重新绑定。"""
        return super()._excluded_save_params()+['guard_evaluator']

    def train(self):
        """候选更新仅一次，无额外重试；critic 保留本批训练，下一批来自接受的策略。"""
        if not hasattr(self, 'guard_evaluator'):
            raise RuntimeError('attach_guard is required before training')
        actors = self.actor_parameters()
        previous = {name: value.detach().clone() for name, value in actors.items()}
        before = self.guard_current
        super().train()
        started = time.perf_counter()
        candidate = self.guard_evaluator()
        elapsed = time.perf_counter()-started
        if not np.isfinite(candidate['haar_fidelity']):
            raise FloatingPointError('Nonfinite candidate fidelity')
        accepted = bool(candidate['haar_fidelity'] >= before['haar_fidelity'])
        if accepted:
            self.guard_current = candidate
        else:
            with torch.no_grad():
                for name, parameter in actors.items():
                    parameter.copy_(previous[name])
        self.guard_seconds += elapsed
        row = dict(steps=self.num_timesteps, updates=self._n_updates, accepted=accepted,
                   before=before, candidate=candidate, retained=self.guard_current,
                   evaluation_seconds=elapsed)
        self.guard_updates.append(row)
        self.logger.record('guard/accepted', int(accepted))
        self.logger.record('guard/retained_fidelity', self.guard_current['haar_fidelity'])
        self.logger.record('guard/retained_leakage', self.guard_current['leakage'])
        print(json.dumps(dict(name=self.guard_name, guard_update=row)), flush=True)
