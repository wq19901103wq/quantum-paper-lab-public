"""历史高斯图像参照；不是 arXiv:2409.16856 的原条件复现。

默认 17×17 PSF 小于 20px 位点间距，不含相邻原子的光学串扰。
分块非负拟合、读出常数和旧闭式曲线均为本地实现；原作者模拟器与
Wei 重建库的比较入口为 run_author_detection.py。
"""
import numpy as np
from scipy.signal import fftconvolve
from skimage.restoration import richardson_lucy, wiener

IMAGE_SIZE = 1024
GRID = 40
SPACING = 20
PHOTOELECTRON_RATE = 2881.  # 论文 V.E 对模拟图像拟合得到的计数率（counts/s）


def site_positions(image_size=IMAGE_SIZE, grid=GRID, spacing=SPACING):
    """返回 (ys, xs) 整数坐标数组与 (grid*grid, 2) 位置列表。"""
    start = (image_size - (grid - 1) * spacing) // 2
    axis = start + spacing * np.arange(grid)
    ys, xs = np.meshgrid(axis, axis, indexing='ij')
    return ys.ravel(), xs.ravel()


def gaussian_psf(sigma=2.5):
    """归一化高斯 PSF 模板，支撑 ±3σ（论文 PSF 为高斯近似的本地替代）。"""
    radius = int(np.ceil(3 * sigma))
    yy, xx = np.mgrid[-radius:radius + 1, -radius:radius + 1]
    psf = np.exp(-(yy ** 2 + xx ** 2) / (2 * sigma ** 2))
    return psf / psf.sum()


def simulate_images(labels, exposure_ms, rng, psf, rate=PHOTOELECTRON_RATE,
                    offset=100., read_sigma=5., gain=1.0):
    """按论文式 (1)-(5) 的噪声链模拟图像。

    labels (frames, sites) 二值；λ = Σ PSF_i·γ_i（γ = rate·t）；像素值
    q = offset + Poisson(λ)/gain + N(0, read_sigma)。gain 为 e⁻/ADU。
    返回 float32 图像栈；本函数只保留旧高斯模型作为本地参照。
    """
    if gain <= 0:
        raise ValueError('gain must be positive (electrons per ADU)')
    ys, xs = site_positions()
    frames = np.zeros((len(labels), IMAGE_SIZE, IMAGE_SIZE), dtype=np.float32)
    photons = labels * rate * exposure_ms / 1e3
    for f in range(len(labels)):
        site_map = np.zeros((IMAGE_SIZE, IMAGE_SIZE))
        site_map[ys, xs] = photons[f]
        expected = np.clip(fftconvolve(site_map, psf, mode='same'), 0, None)
        electrons = rng.poisson(expected)
        frames[f] = offset + electrons / gain \
            + rng.normal(0, read_sigma, expected.shape)
    return frames


def disk_kernel(radius=5):
    """ROI 圆盘核（距离 ≤ radius 的像素为 1）。"""
    yy, xx = np.mgrid[-radius:radius + 1, -radius:radius + 1]
    return ((yy ** 2 + xx ** 2) <= radius ** 2).astype(np.float32)


def roi_scores(images, radius=5):
    """论文 IV.A：位点附近 ≤5 px 像素求和（扣全局偏移后）。"""
    ys, xs = site_positions()
    disk = disk_kernel(radius)
    scores = np.zeros((len(images), len(ys)))
    for f, image in enumerate(images):
        summed = fftconvolve(image, disk, mode='same')
        scores[f] = summed[ys, xs]
    return scores


def deconvolution_scores(images, psf, method='wiener', balance=10, iterations=4):
    """论文 IV.B/IV.C：Wiener（balance 可调的 skimage）或 RL（指定迭代数）。

    在复原图像的位点像素处取样作为光电子代理；运行时间随图像与 PSF 增大。
    """
    ys, xs = site_positions()
    scores = np.zeros((len(images), len(ys)))
    for f, image in enumerate(images):
        if method == 'wiener':
            restored = wiener(image, psf, balance=balance, clip=False)
        else:
            restored = richardson_lucy(image, psf, num_iter=iterations,
                                       clip=False)
        scores[f] = restored[ys, xs]
    return scores


def gauss_newton_scores(image, psf, offset=100., read_sigma=5., gain=1.,
                        tile=8, inner_iters=8, weight_every=3):
    """受论文 IV.E 启发的历史分块拟合，不是原作者 GN 实现。

    参数 β = (γ_i, o)；模型 m = Σ PSF_i γ_i + o；权重 w = 1/(σ²+m)；
    每 weight_every 轮重建权重；具体间隔和 γ 非负截断是本地选择。
    每块独立估计偏移，与整张图共享单一偏移的原模型不同。
    返回 (sites,) 的 γ 估计（光电子数）。
    """
    if gain != 1.:
        raise ValueError('legacy GN supports gain=1 only; use author_detection.WeightedPSFFit for nonunit gain')
    ys, xs = site_positions()
    halo = psf.shape[0] // 2
    scores = np.zeros(len(ys))
    grid = GRID
    for ty in range(0, grid, tile):
        for tx in range(0, grid, tile):
            rows = [r * grid + c for r in range(ty, min(ty + tile, grid))
                    for c in range(tx, min(tx + tile, grid))]
            py, px = ys[rows], xs[rows]
            y0, y1 = py.min() - halo, py.max() + halo + 1
            x0, x1 = px.min() - halo, px.max() + halo + 1
            patch = image[y0:y1, x0:x1]
            # J: (pixels, n_sites + 1)，末列为全局偏移。
            hh, ww = patch.shape
            jacobian = np.zeros((hh * ww, len(rows) + 1))
            for j, (cy, cx) in enumerate(zip(py - y0, px - x0)):
                ry, rx = cy - halo, cx - halo
                y_lo, y_hi = max(0, ry), min(hh, ry + 2 * halo + 1)
                x_lo, x_hi = max(0, rx), min(ww, rx + 2 * halo + 1)
                sy, sx = y_lo - ry, x_lo - rx
                sub = psf[sy:sy + (y_hi - y_lo), sx:sx + (x_hi - x_lo)]
                pix_rows = (np.arange(y_lo, y_hi)[:, None] * ww
                            + np.arange(x_lo, x_hi)[None, :]).ravel()
                jacobian[pix_rows, j] = sub.ravel()
            jacobian[:, -1] = 1.0
            # 初值：ROI 圆盘和（扣偏移）按 PSF 在圆盘内的份额换算。
            disk = disk_kernel(5)
            roi_map = fftconvolve(image - offset, disk, mode='same')
            center = psf.shape[0] // 2
            gy, gx = np.ogrid[:psf.shape[0], :psf.shape[1]]
            share = psf[((gy - center) ** 2 + (gx - center) ** 2) <= 25].sum()
            gamma = np.maximum(roi_map[py, px] / max(share * gain, 1e-9), 0.0)
            bias = np.array([offset])
            for it in range(inner_iters):
                beta = np.concatenate([gamma, bias])
                model = jacobian @ beta
                if it % weight_every == 0:
                    weights = 1.0 / (read_sigma ** 2 + np.clip(model, 0, None))
                    jw = jacobian * weights[:, None]
                    normal = jw.T @ jacobian
                residual = patch.ravel() - model
                step = np.linalg.solve(normal, jw.T @ residual)
                gamma = np.maximum(gamma + step[:-1], 0.0)
                bias = bias + step[-1:]
            scores[rows] = gamma
    return scores


def cr_bound_fn(k_range):
    """保留历史 SN-FN 参照曲线；不作为已确认的论文 CR 界。

    FN(k) = ½(1 + erf((0.391 k^0.951 + 2.160 − k) / (2√(4.183 k^0.896 + 31.618))))
    此历史表达式的减 k 项和分母与原文 HTML 式 (10) 不一致；保留数值
    以便读旧结果，不应用它判断算法达到或违反 CR 界。
    """
    from scipy.special import erf
    k = np.asarray(k_range, dtype=float)
    threshold = 0.391 * k ** 0.951 + 2.160
    variance = 4.183 * k ** 0.896 + 31.618
    return 0.5 * (1 + erf((threshold - k) / (2 * np.sqrt(variance))))
