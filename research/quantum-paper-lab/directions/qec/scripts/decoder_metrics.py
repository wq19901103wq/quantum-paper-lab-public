"""解码器共用的逻辑错误统计；只合并指标定义，不合并码族或噪声模型。

Stim/PyMatching 与 GraphQEC/BP+OSD 均输出每个 shot 的逻辑 observable。
一个 shot 的任意逻辑位预测错误记为一次块错误，不能与逐位错误率混用。
"""
import math
import numpy as np


def logical_error_counts(predicted, observables):
    """比较 (shots, logical_observables) 二值数组，返回错误数及分母。

    errors 为应用解码器后任一逻辑位错误的 shot 数；uncorrected 为未做
    纠正时任一 observable 翻转的 shot 数。拒绝空数组和隐式广播。
    """
    predicted, observables = np.asarray(predicted), np.asarray(observables)
    if predicted.ndim != 2 or predicted.shape != observables.shape or not observables.size:
        raise ValueError('predictions and observables must have matching nonempty 2D shapes')
    if not np.isin(predicted, [0, 1]).all() or not np.isin(observables, [0, 1]).all():
        raise ValueError('logical predictions and observables must be binary')
    return dict(shots=len(observables),
                errors=int(np.count_nonzero(np.any(predicted != observables, axis=1))),
                uncorrected=int(np.count_nonzero(np.any(observables, axis=1))))


def wilson(errors, shots):
    """返回二项错误率的双侧 Wilson 95% 区间 [lower, upper]。

    errors、shots 是整数计数且 0 <= errors <= shots、shots > 0。
    适用于独立 shot；零错误也有非零上界，不能据此宣称真实错误率为零。
    """
    if not isinstance(errors, (int, np.integer)) or not isinstance(shots, (int, np.integer)):
        raise ValueError('errors and shots must be integer counts')
    if shots <= 0 or not 0 <= errors <= shots:
        raise ValueError('require shots > 0 and 0 <= errors <= shots')
    z = 1.959963984540054
    p = errors / shots
    scale = 1 + z*z/shots
    center = (p + z*z/(2*shots))/scale
    radius = z*math.sqrt(p*(1-p)/shots + z*z/(4*shots*shots))/scale
    return [max(0., center-radius), min(1., center+radius)]
