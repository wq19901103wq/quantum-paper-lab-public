"""成像占据检测的共同数据与校准协议，仅依赖 NumPy。

合成 40×40 像素、4×4 位点；长度单位为像素，强度为模拟光子计数。
默认校准 seed=110、16 帧，留出测试 seed=220、32 帧；不是作者 EMCCD 数据。
"""
import numpy as np


def fixtures(seed, frames):
    """生成指定 seed 和帧数的合成图像、二值标签、PSF 模板、ROI、位点及卷积核。

    返回六元组；图像 shape=(frames,40,40)，标签 shape=(frames,16)。
    PSF sigma=1.4 像素，单原子 100 光子、背景 1.5、读噪声 sigma=0.7；不模拟 EMCCD。"""
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[:40, :40]
    positions = [(y, x) for y in (8, 16, 24, 32) for x in (8, 16, 24, 32)]
    templates = np.array([np.exp(-((yy-y)**2+(xx-x)**2)/(2*1.4**2)) for y,x in positions])
    templates /= templates.sum(axis=(1, 2), keepdims=True)
    labels = rng.random((frames, len(positions))) < .5
    expected = 1.5 + 100*np.einsum("fn,nyx->fyx", labels, templates)
    images = np.maximum(rng.poisson(expected) + rng.normal(0, .7, expected.shape), 0)
    masks = np.array([(yy-y)**2+(xx-x)**2 <= 5**2 for y,x in positions])
    kernel_y, kernel_x = np.mgrid[-5:6, -5:6]
    psf = np.exp(-(kernel_y**2+kernel_x**2)/(2*1.4**2)); psf /= psf.sum()
    return images, labels, templates, masks, positions, psf


def choose_threshold(values, labels):
    """仅用校准帧寻找最小分类错误的全局阈值；相同损失取最小候选。

    values、labels 均为 (frames, sites)，判据为 value > threshold。
    此函数不接收测试集，调用方须先拆分校准与测试。分数要求有限且非空。
    """
    values, labels = np.asarray(values), np.asarray(labels)
    if values.ndim != 2 or values.shape != labels.shape or not values.size:
        raise ValueError('calibration scores and labels must have matching nonempty 2D shapes')
    if not np.isfinite(values).all() or not np.isin(labels, [0, 1]).all():
        raise ValueError('calibration scores must be finite and labels binary')
    # Sorting once avoids a full rescan for every candidate (O(N²)).  All
    # equal scores switch class together; argmin retains the smallest tie.
    flat, inverse = np.unique(values, return_inverse=True)
    positive = np.bincount(inverse.ravel(), weights=labels.ravel(), minlength=len(flat))
    counts = np.bincount(inverse.ravel(), minlength=len(flat))
    candidates = np.r_[np.nextafter(flat[0], -np.inf),
                       flat[:-1] / 2 + flat[1:] / 2, flat[-1]]
    cumulative = np.r_[0, np.cumsum(2 * positive - counts)]
    # searchsorted also handles adjacent floats whose midpoint rounds upward.
    losses = np.sum(labels == 0) + cumulative[np.searchsorted(flat, candidates, side='right')]
    return float(candidates[np.argmin(losses)])


def classification_errors(predicted, labels):
    """统计留出帧的逐位点错误，返回 FP/FN、两类分母和总体错误率。

    输入为同形状 (frames, sites) 二值数组。FP 表示空位误报占据，FN 表示
    占据漏报；error_rate=(FP+FN)/全部位点数，不是后选择保真度。
    拒绝空数组和 NumPy 隐式广播，避免漏帧或维度错误造成虚假的好结果。
    """
    predicted, labels = np.asarray(predicted), np.asarray(labels)
    if predicted.ndim != 2 or predicted.shape != labels.shape or not labels.size:
        raise ValueError('predictions and labels must have matching nonempty 2D shapes')
    if not np.isin(predicted, [0, 1]).all() or not np.isin(labels, [0, 1]).all():
        raise ValueError('predictions and labels must be binary')
    predicted, labels = predicted.astype(bool), labels.astype(bool)
    return dict(false_positive=int(np.sum(predicted & ~labels)),
                false_negative=int(np.sum(~predicted & labels)),
                empty_sites=int((~labels).sum()), occupied_sites=int(labels.sum()),
                error_rate=float(np.mean(predicted != labels)))

