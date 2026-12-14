"""PRA 64 022321：零热噪声、对称纯损耗的高斯传态，无训练。"""

import math


def _validate(r: float, eta: float, lam: float = 1.0) -> None:
    if not math.isfinite(r) or not 0.0 <= r <= 5.0:
        raise ValueError("r 必须在 [0, 5] 内")
    if not math.isfinite(eta) or not 0.0 <= eta <= 1.0:
        raise ValueError("eta 必须在 [0, 1] 内")
    if not math.isfinite(lam) or lam <= 0.0:
        raise ValueError("lam 必须为有限正数")


def _q(r: float, eta: float, g: float) -> float:
    # 真空方差为 1。两束反向压缩真空经损耗、平衡分束器成为 EPR 对。
    # x_out = g*x_in + x_B - g*x_A；p 通道交换两束，方差相同。
    # 以下分别传播输入、压缩、反压缩和两项独立损耗真空的系数。
    c = math.sqrt(eta / 2.0)
    loss = math.sqrt((1.0 - eta) / 2.0)
    coefficients = (g, c*(1+g)*math.exp(-r), c*(1-g)*math.exp(r),
                    loss*(1+g), loss*(1-g))
    # 与目标相干态重叠再加一个真空单位。
    return 1.0 + math.fsum(v*v for v in coefficients)


def fidelity(r: float, eta: float) -> float:
    """单位增益保真度（式 45），与输入振幅无关。"""
    _validate(r, eta)
    return 2.0 / _q(r, eta, 1.0)


def mean_fidelity(r: float, eta: float, lam: float, g: float) -> float:
    """对 lam/pi * exp(-lam*|beta|²) 先验精确平均。"""
    _validate(r, eta, lam)
    if not math.isfinite(g):
        raise ValueError("g 必须有限")
    # 单输入重叠为 2/q * exp(-2*(1-g)²*|beta|²/q)。
    # 极坐标高斯积分给出下式，不引入抽样或积分截断误差。
    return 2.0 / (_q(r, eta, g) + 2.0*(1-g)**2/lam)


def optimize(r: float, eta: float, lam: float) -> tuple[float, float]:
    """数值搜索严格凸二次分母的极小点，返回 (g, Fbar)。"""
    _validate(r, eta, lam)

    def denominator(g: float) -> float:
        return _q(r, eta, g) + 2.0*(1-g)**2/lam

    # 对二次函数，宽步长中心差分没有截断误差，并减小相消。
    # 非负压缩、对称纯损耗时，全实轴唯一最优点位于 [0, 1]。
    lo, hi = 0.0, 1.0
    for _ in range(60):
        mid = (lo+hi)/2.0
        slope = denominator(mid+0.5) - denominator(mid-0.5)
        if slope > 0.0:
            hi = mid
        else:
            lo = mid
    g = (lo+hi)/2.0
    return g, mean_fidelity(r, eta, lam, g)
