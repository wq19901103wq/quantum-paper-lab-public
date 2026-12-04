"""Fig. 3 reference pipeline: slmsuite WGS, full-grid phases, central crop, CNN.

The paper's CNN widths, optimizer and dataset budget are unpublished. Those settings
remain local choices. Fourier transforms use centered, orthonormal conventions.
"""
import numpy as np
import torch
import torch.nn as nn


# ---------------------------------------------------------------- 采样与编码

def splat_bilinear(grid, rows, cols, values):
    """把 values 以双线性权重累加到连续坐标 (rows, cols) 处；原地修改。"""
    for r, c, v in zip(np.atleast_1d(rows), np.atleast_1d(cols),
                       np.atleast_1d(values)):
        r0, c0 = int(np.floor(r)), int(np.floor(c))
        fr, fc = r - r0, c - c0
        for dr, dc, w in ((0, 0, (1 - fr) * (1 - fc)), (0, 1, (1 - fr) * fc),
                          (1, 0, fr * (1 - fc)), (1, 1, fr * fc)):
            rr, cc = (r0 + dr) % grid.shape[0], (c0 + dc) % grid.shape[1]
            grid[rr, cc] += w * v


def sample_bilinear(grid, rows, cols):
    """在连续坐标 (rows, cols) 处双线性采样，返回与输入同形的数组。"""
    rows = np.asarray(rows, dtype=float)
    cols = np.asarray(cols, dtype=float)
    r0, c0 = np.floor(rows).astype(int), np.floor(cols).astype(int)
    fr, fc = rows - r0, cols - c0
    out = np.zeros_like(rows, dtype=complex)
    for dr, dc, w in ((0, 0, (1 - fr) * (1 - fc)), (0, 1, (1 - fr) * fc),
                      (1, 0, fr * (1 - fc)), (1, 1, fr * fc)):
        out += w * grid[(r0 + dr) % grid.shape[0], (c0 + dc) % grid.shape[1]]
    return out


def make_targets(n_spots, rng, image, off_probability=0.15,
                 min_spacing=4.0):
    """随机光镸阵列：位置均匀分布于 80% 中心区且两两间距不小于
    min_spacing（模拟像素，与光镸阵列晶格间距同阶），相位均匀 [0,2π)，
    权重 [0.3,1] 且以 off_probability 置 0（关闭的光镸，对应重排中未匹配
    陷阱）。返回 (ys, xs, weights, phases)。"""
    span = 0.8 * image
    offset = (image - span) / 2.
    ys, xs = [], []
    attempts = 0
    while len(ys) < n_spots and attempts < 100 * n_spots + 1000:
        attempts += 1
        y = offset + rng.uniform(0, span)
        x = offset + rng.uniform(0, span)
        if all((y - a) ** 2 + (x - b) ** 2 >= min_spacing ** 2
               for a, b in zip(ys, xs)):
            ys.append(y)
            xs.append(x)
    ys, xs = np.array(ys), np.array(xs)
    phases = rng.uniform(0, 2 * np.pi, len(ys))
    weights = rng.uniform(0.3, 1.0, len(ys))
    weights[rng.random(len(ys)) < off_probability] = 0.
    return ys, xs, weights, phases


def encode_input(weights, phases, ys, xs, image):
    """论文输入编码：A_input 为权重双线性插值图，φ_input 为相位按最近格
    映射（权重为 0 处相位无定义，置 0）。返回 (2, image, image) float32。"""
    amp = np.zeros((image, image))
    splat_bilinear(amp, ys, xs, weights)
    phase_img = np.zeros((image, image), dtype=complex)
    nearest = np.zeros((image, image))
    splat_bilinear(nearest, np.rint(ys), np.rint(xs), np.ones(len(ys)))
    phase_img[np.rint(ys).astype(int) % image,
              np.rint(xs).astype(int) % image] = np.where(weights > 0, np.exp(1j * phases), 1)
    encoded_phase = np.angle(phase_img)
    encoded_phase[nearest == 0] = 0.
    return np.stack([amp, encoded_phase]).astype(np.float32)


# ---------------------------------------------------------------- WGS 监督

def fft_field(hologram):
    """Centered unitary Fourier propagation, matching slmsuite for even sizes."""
    return np.fft.fftshift(np.fft.fft2(np.fft.ifftshift(hologram), norm='ortho'))


def ifft_field(field):
    return np.fft.fftshift(np.fft.ifft2(np.fft.ifftshift(field), norm='ortho'))


def wgs_field(weights, ys, xs, slm, iterations=100, seed=0, expand=8):
    """Run public WGS-Leonardo on the *full* expanded nearfield, then crop.

    Fig. 3a specifies an expanded hologram, not a small SLM zero-padded during
    optimization. Extract input phases from its full-grid farfield; the FFT of
    its central SLM-sized crop is the supervised target. Positions are rounded
    to the expanded frequency grid (maximum 0.5/expand SLM-image pixel error).
    Weights denote target intensity; slmsuite takes its square root as amplitude.
    The exponent 0.8 and uniform illumination are explicit local defaults.
    """
    from slmsuite.holography.algorithms import Hologram
    if slm < 2 or slm % 2 or expand < 1 or int(expand) != expand:
        raise ValueError('Use a positive integer expansion and even SLM size')
    weights, ys, xs = map(np.asarray, (weights, ys, xs))
    if not len(weights) or np.any(weights < 0) or not np.any(weights > 0):
        raise ValueError('At least one nonzero, nonnegative target is required')
    n = slm * expand
    rows = np.rint((ys - slm / 2) * expand + n / 2).astype(int)
    cols = np.rint((xs - slm / 2) * expand + n / 2).astype(int)
    if np.any((rows < 0) | (rows >= n) | (cols < 0) | (cols >= n)):
        raise ValueError('Target outside computational grid')
    if len(set(zip(rows, cols))) != len(rows):
        raise ValueError('Overlapping grid targets')
    target = np.zeros((n, n), dtype=np.float32)
    target[rows, cols] = np.sqrt(weights)
    init = np.random.default_rng(seed).uniform(-np.pi, np.pi, (n, n)).astype(np.float32)
    solver = Hologram(target, phase=init)
    solver.optimize(method='WGS-Leonardo', maxiter=iterations,
                    feedback_exponent=0.8, verbose=False)
    full_hologram = np.exp(1j * solver.get_phase())
    full_field = fft_field(full_hologram)
    phases = np.angle(full_field[rows, cols])
    phases[weights == 0] = 0
    start = (n - slm) // 2
    hologram = full_hologram[start:start + slm, start:start + slm].copy()
    cropped_field = fft_field(hologram)
    active = weights > 0
    achieved = np.abs(full_field[rows[active], cols[active]]) ** 2
    relative = achieved / weights[active]
    diagnostics = dict(full_grid=n, crop_shape=slm,
                       phase_source='full_expanded_farfield_at_quantized_coordinates',
                       full_target_power_fraction=float(achieved.sum() / np.sum(np.abs(full_field)**2)),
                       full_relative_intensity_cv=float(relative.std() / relative.mean()),
                       coordinate_quantization_max_px=float(max(
                           np.max(np.abs((rows-n/2)/expand+slm/2-ys)),
                           np.max(np.abs((cols-n/2)/expand+slm/2-xs)))))
    return (np.abs(cropped_field).astype(np.float32),
            np.angle(cropped_field).astype(np.float32), hologram, phases, diagnostics)


# ---------------------------------------------------------------- CNN

class ResidualBlock(nn.Module):
    """两个 3×3 卷积 + BatchNorm + ReLU，带跳跃连接（论文 Fig.3 残差块）。"""

    def __init__(self, channels):
        super().__init__()
        self.block = nn.Sequential(
            nn.Conv2d(channels, channels, 3, padding=1, bias=False),
            nn.BatchNorm2d(channels), nn.ReLU(),
            nn.Conv2d(channels, channels, 3, padding=1, bias=False),
            nn.BatchNorm2d(channels))

    def forward(self, x):
        return torch.relu(self.block(x) + x)


class HologramCNN(nn.Module):
    """论文结构：3 个输入卷积 + 3 个残差块 + 1 个输出卷积。

    输入 2 通道（A_input, φ_input），输出 2 通道（A_pred, φ_pred），
    均为位置域 image×image 图。宽度 16/32 为本地默认（论文未公布），
    按 CPU 预算选取。
    """

    def __init__(self, image, width=(16, 32)):
        super().__init__()
        w1, w2 = width
        self.stem = nn.Sequential(
            nn.Conv2d(2, w1, 3, padding=1), nn.ReLU(),
            nn.Conv2d(w1, w2, 3, padding=1), nn.ReLU(),
            nn.Conv2d(w2, w2, 3, padding=1), nn.ReLU())
        self.residuals = nn.Sequential(*[ResidualBlock(w2) for _ in range(3)])
        self.head = nn.Conv2d(w2, 2, 3, padding=1)

    def forward(self, x):
        return self.head(self.residuals(self.stem(x)))


def hologram_loss(pred, target):
    """振幅 L1 + 相位 L2（按论文损失约定）。"""
    amp = nn.functional.l1_loss(pred[:, 0], target[:, 0])
    phase = nn.functional.mse_loss(pred[:, 1], target[:, 1])
    return amp + phase


def train(model, inputs, targets, epochs=40, batch=16, lr=1e-3, seed=0):
    """Adam 训练，返回每轮末损失列表。"""
    torch.manual_seed(seed)
    generator = torch.Generator().manual_seed(seed)
    optimizer = torch.optim.Adam(model.parameters(), lr=lr)
    losses = []
    n = len(inputs)
    for epoch in range(epochs):
        order = torch.randperm(n, generator=generator)
        model.train()
        for start in range(0, n, batch):
            idx = order[start:start + batch]
            optimizer.zero_grad()
            loss = hologram_loss(model(inputs[idx]), targets[idx])
            loss.backward()
            optimizer.step()
        model.eval()
        with torch.no_grad():
            total = sum(float(hologram_loss(model(inputs[i:i+batch]), targets[i:i+batch]))
                        * len(inputs[i:i+batch]) for i in range(0, n, batch))
            losses.append(total / n)
        if (epoch + 1) % 5 == 0 or epoch == 0:
            print({'epoch': epoch + 1, 'train_loss': losses[-1]}, flush=True)
    return losses


# ---------------------------------------------------------------- 评估

def phase_error(pred, target):
    """包裹相位差（-π, π]，弧度）。"""
    return np.angle(np.exp(1j * (np.asarray(pred) - np.asarray(target))))


def sample_farfield(hologram, ys, xs):
    """Evaluate the same centered DFT at real-valued tweezer coordinates."""
    n = hologram.shape[0]
    axis = np.arange(n) - n / 2
    rows = np.exp(-2j * np.pi * np.outer(np.asarray(ys)-n/2, axis) / n)
    cols = np.exp(-2j * np.pi * np.outer(np.asarray(xs)-n/2, axis) / n)
    return np.einsum('ki,ij,kj->k', rows, hologram, cols, optimize=True) / n


def evaluate_prediction(a_pred, phi_pred, weights, phases, ys, xs, project_phase_only=True):
    """Physical phase-only SLM metrics, or explicitly unprojected diagnostics.

    The global centroid distance is relative to the image centre, not a local
    tweezer position error. Off-grid fields use the continuous DFT. Phase std is a reduced-grid
    comparison; the image centroid is not calibrated in nm.
    """
    field = a_pred * np.exp(1j * phi_pred)
    hologram = ifft_field(field)
    ripple = float(np.abs(hologram).std() / max(np.abs(hologram).mean(), 1e-12))
    if project_phase_only:
        hologram = np.exp(1j * np.angle(hologram))
        field = fft_field(hologram)
    achieved = sample_farfield(hologram, ys, xs)
    desired = np.sqrt(weights) * np.exp(1j * phases)
    on = weights > 1e-6
    amp_raw = np.abs(achieved[on])
    desired_amp = np.abs(desired[on])
    scale = amp_raw.mean() / max(desired_amp.mean(), 1e-12)
    amp_rel = np.abs(amp_raw / max(scale, 1e-12) - desired_amp) \
        / np.maximum(desired_amp, 1e-9)
    amp_rel_raw = np.abs(amp_raw - desired_amp) / np.maximum(desired_amp, 1e-9)
    p_err = phase_error(np.angle(achieved[on]), np.angle(desired[on]))
    intensity = np.abs(achieved[on]) ** 2
    uniformity = float(intensity.std() / max(intensity.mean(), 1e-12))
    # 全图强度质心相对图像中心的偏移；不代表单个光镊的位置误差。
    total = np.abs(field) ** 2
    rr, cc = np.meshgrid(np.arange(field.shape[0]), np.arange(field.shape[1]),
                         indexing='ij')
    norm = max(total.sum(), 1e-12)
    cy, cx = (total * rr).sum() / norm, (total * cc).sum() / norm
    pos_err = float(np.hypot(cy - field.shape[0] / 2., cx - field.shape[1] / 2.))
    return dict(amplitude_relative_error=float(amp_rel.mean()),
                amplitude_relative_error_raw=float(amp_rel_raw.mean()),
                amplitude_global_scale=float(scale),
                phase_error_std_rad=float(p_err.std()),
                intensity_uniformity=uniformity,
                relative_intensity_cv=float((intensity / weights[on]).std() /
                                             max((intensity / weights[on]).mean(), 1e-12)),
                hologram_amplitude_ripple=ripple,
                global_position_bias_px=pos_err)
