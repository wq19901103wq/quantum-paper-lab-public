"""BFKvL PRA 64 022321 (2001) 图 2-4 原协议 CHSH 数值复现（仅 Python 3.11 标准库）。

模型：两模压缩真空 |r>，经对称损耗后（两路透射率同为 eta，热噪声为零）。
在 x,p 协方差下的位移宇称为式 47：
    s± = sigma²± = 1 - eta + eta*exp(±2r)
    Π(x1,p1,x2,p2) = exp(-[(x1+x2)^2+(p1-p2)^2]/s+
                          -[(x1-x2)^2+(p1+p2)^2]/s-) / (s+ * s-)
式 48（J>=0，均取 p1=p2=0）：
    B(J) = Π(0,0,0,0) + Π(√J,0,0,0) + Π(0,0,-√J,0) - Π(√J,0,-√J,0)
闭式（对照用）：
    B(J) = (1 + 2*e^{-A J} - e^{-4J/s-}) / (s+ * s-)，A = 1/s+ + 1/s-
驻点 B'(J)=0 唯一解 J* = ln(2/(A*s-)) / (4/s- - A)；r=0 时驻点落在边界 J=0。
"""

import math

__all__ = ["parity", "chsh", "optimize"]


def _s(r, eta):
    """式 47 的 s± = 1 - eta + eta*exp(±2r)，返回 (s+, s-)。"""
    e2 = math.exp(2.0 * r)
    return 1.0 - eta + eta * e2, 1.0 - eta + eta / e2


def parity(r, eta, x1, p1, x2, p2):
    """式 47：经对称损耗两模压缩真空的位移宇称 Π（标量 float）。"""
    sp, sm = _s(r, eta)
    exponent = -(
        ((x1 + x2) * (x1 + x2) + (p1 - p2) * (p1 - p2)) / sp
        + ((x1 - x2) * (x1 - x2) + (p1 + p2) * (p1 + p2)) / sm
    )
    return math.exp(exponent) / (sp * sm)


def chsh(r, eta, j):
    """式 48：原协议 CHSH 关联 B(J)，要求 J>=0。"""
    if j < 0.0:
        raise ValueError("j must be >= 0")
    sq = math.sqrt(j)
    return (
        parity(r, eta, 0.0, 0.0, 0.0, 0.0)
        + parity(r, eta, sq, 0.0, 0.0, 0.0)
        + parity(r, eta, 0.0, 0.0, -sq, 0.0)
        - parity(r, eta, sq, 0.0, -sq, 0.0)
    )


def optimize(r, eta):
    """二分求 B'(J)=0，返回原文四个位移设置下的 (J_max, B_max)。"""
    sp, sm = _s(r, eta)
    a, b = 1/sp + 1/sm, 4/sm
    if b <= 2*a:
        return 0.0, chsh(r, eta, 0.0)
    # 两项之比从至多 2 以速率 b-a >= 2 指数衰减，唯一交点在 [0,1]。
    lo, hi = 0.0, 1.0
    for _ in range(55):
        mid = (lo+hi)/2
        if b*math.exp(-b*mid) > 2*a*math.exp(-a*mid):
            lo = mid
        else:
            hi = mid
    jmax = (lo+hi)/2
    return jmax, chsh(r, eta, jmax)
