"""冷原子优化器的独立合成对照：带噪目标与事后无噪声评分。

arXiv:2312.13397v1 §4 使用真实 Rb molasses。本模块只提供本地三高斯峰
景观，不模拟原子动力学或附录 A 的物理参数。六类算法均复用 optimization。
"""
import numpy as np

from optimization import BudgetExhausted


class AtomNumberObjective:
    """在 [-3,3]^d 最小化负观测值；noise 是相对 scale 的加性噪声标准差。

    N(x)/scale = 0.15 + Σ strength[k] exp(-Σ ((x-c[k])/width[k])²)。
    该参数化、峰数、宽度与噪声档均为本地选择，非实验拟合。景观与噪声
    使用独立随机流；同 seed 在不同方法、噪声档共享景观和标准噪声序列。
    """

    def __init__(self, seed, dimension=10, budget=400, noise=0.02, scale=6e8):
        if dimension < 1 or budget < 1 or noise < 0 or scale <= 0:
            raise ValueError('Require dimension/budget/scale > 0 and noise >= 0')
        self.dimension, self.budget, self.noise, self.scale = dimension, budget, noise, scale
        landscape_seed, noise_seed = np.random.SeedSequence(seed).spawn(2)
        landscape = np.random.default_rng(landscape_seed)
        self.rng = np.random.default_rng(noise_seed)
        self.trace = []
        self._peaks = landscape.uniform(-0.5, 0.5, (3, dimension))
        self._width = landscape.uniform(0.8, 2.0, (3, dimension))
        self._strength = landscape.uniform(0.4, 1.0, 3)

    def value(self, x):
        """返回无噪声 N(x)，仅用于事后评分，不计入搜索预算。"""
        x = np.asarray(x)
        peaks = np.exp(-np.sum(((x[None, :] - self._peaks) / self._width) ** 2, axis=1))
        return self.scale * (0.15 + float(self._strength @ peaks))

    def upper_bound(self):
        """各峰分别达到峰顶时的严格包络上界，并非可同时达到的最优值。"""
        return self.scale * (0.15 + float(self._strength.sum()))

    def __call__(self, x):
        """计一次带噪观测并保存向量、损失与真值；算法仅收到负观测值。"""
        if len(self.trace) >= self.budget:
            raise BudgetExhausted
        x = np.asarray(x, dtype=float)
        if x.shape != (self.dimension,) or not np.isfinite(x).all():
            raise ValueError('Optimizer supplied an invalid vector')
        if (np.abs(x) > 3 + 1e-10).any():
            raise ValueError('Optimizer violated bounds')
        noiseless = self.value(x)
        observed_loss = -(noiseless + self.rng.normal(0, self.noise * self.scale))
        best = min(observed_loss, self.trace[-1]['best']) if self.trace else observed_loss
        self.trace.append(dict(call=len(self.trace) + 1, x=x.tolist(),
            value=float(observed_loss), best=float(best), noiseless_atoms=noiseless))
        return float(observed_loss)


def score_trace(objective):
    """事后评分：推荐点是截至当前的最佳观测点；真值不影响点的选择。

    返回推荐点、两条逐调用曲线和最终得分；除以 scale 后为无量纲。
    真值曲线可以下降，不能把它处理成 oracle 的 best-so-far 曲线。
    """
    trace = objective.trace
    incumbent = 0
    observed, noiseless = [], []
    for index, row in enumerate(trace):
        if row['value'] < trace[incumbent]['value']:
            incumbent = index
        observed.append(-trace[incumbent]['value'] / objective.scale)
        noiseless.append(trace[incumbent]['noiseless_atoms'] / objective.scale)
    return dict(recommendation_call=incumbent + 1, recommendation=trace[incumbent]['x'],
        observed_score=observed[-1], recommendation_score=noiseless[-1],
        observed_curve=observed, recommendation_curve=noiseless)
