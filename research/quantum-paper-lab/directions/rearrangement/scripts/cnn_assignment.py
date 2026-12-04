"""CNN 分配参考实现：数据生成、按论文编码、小型 CNN 与评估。

按 Applied Sciences 14, 7877 (2024) §2–§4 实现：n×n 网格上恰好 m² 个原子，
目标为居中 m×m 方块；代价为欧氏距离平方（α=2，越界用大罚 M），用 SciPy
Hungarian 求最优分配作为监督标签。标签按论文做数位拆分（10×10 拆 2 位，
更大网格拆 3 位），CNN 以 MSE 回归训练，统计单位置准确率与整阵列
（98%/99%/100% 正确）比例，并计时对比 SciPy 求解。

论文未给出网络各层通道数与训练轮数，本地采用明确记录的小模型默认值；
数据集规模也小于论文（200k–1M），只作口径明确的有限对照。
"""
import numpy as np
import torch
import torch.nn as nn
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import cdist

PAPER_PENALTY_M = 1e6  # 论文的 M 罚（禁止非法源/终点）；实现用子矩阵等价替代


def target_block(n, m):
    """返回居中 m×m 目标的布尔矩阵；n、m 同奇偶时完全居中。"""
    start = (n - m) // 2
    block = np.zeros((n, n), dtype=bool)
    block[start:start + m, start:start + m] = True
    return block


def make_sample(n, m, rng):
    """生成一个样本：恰好 m² 个原子的随机初态（行优先坐标列表）。"""
    cells = rng.choice(n * n, size=m * m, replace=False)
    return np.sort(cells)


def optimal_labels(n, m, atoms):
    """返回长度 n² 的标签数组：空格为 0，原子格为其分配的目标格序号。

    代价为欧氏距离平方（论文 α=2）。只在原子行 × 目标列的子矩阵上求
    Hungarian（与论文带 M 罚的全矩阵 formulation 等价：M 只是禁止非法
    源/终点）；原子数多于目标数时抛 ValueError。
    """
    coords = np.array([(i // n, i % n) for i in range(n * n)], dtype=float)
    block = target_block(n, m).ravel()
    atom_idx = np.asarray(atoms, dtype=int)
    target_idx = np.argwhere(block).ravel()
    if len(atom_idx) > len(target_idx):
        raise ValueError('more atoms than targets')
    cost = cdist(coords[atom_idx], coords[target_idx], 'sqeuclidean')
    rows, cols = linear_sum_assignment(cost)
    labels = np.zeros(n * n, dtype=int)
    labels[atom_idx[rows]] = target_idx[cols]
    return labels


def digit_count(n):
    """输出编码位数：10×10 用 2 位，更大网格用 3 位（按论文）。"""
    return 2 if n * n <= 100 else 3


def encode_digits(labels, n):
    """标签 (n²,) → (digits, n²)：百/十/个位各占 n² 维，'0' 记作 000。"""
    digits = digit_count(n)
    width = digits - 1
    encoded = np.zeros((digits, n * n), dtype=np.float32)
    for plane in range(digits):
        encoded[plane] = (labels // 10 ** (width - plane)) % 10
    return encoded


def decode_digits(pred, n):
    """(digits, n²) 预测 → (n²,) 格序号；按位四舍五入后加权求和。"""
    digits = digit_count(n)
    width = digits - 1
    pred = np.asarray(pred).reshape(digits, n * n)
    out = np.zeros(n * n, dtype=int)
    for plane in range(digits):
        out += np.rint(np.clip(pred[plane], 0, 9)).astype(int) * 10 ** (width - plane)
    return np.clip(out, 0, n * n - 1)


def input_grid(atoms, n):
    """原子序号列表 → (1, n, n) 初态图。"""
    grid = np.zeros((1, n, n), dtype=np.float32)
    grid[0, np.asarray(atoms) // n, np.asarray(atoms) % n] = 1.0
    return grid


class AssignmentCNN(nn.Module):
    """论文 §3 的小型参考网络：3×3 卷积（pad 1）+ ReLU + Dropout + 线性。

    通道数 [16, 32, 16] 与训练轮数是本地默认（论文只说明随规模增减、
    dropout 概率 0.005，未给具体数）；输出 digits×n²，与 encode_digits 对齐。
    """

    def __init__(self, n, channels=(16, 32, 16), dropout=0.005):
        super().__init__()
        self.n = n
        c1, c2, c3 = channels
        self.features = nn.Sequential(
            nn.Conv2d(1, c1, 3, padding=1), nn.ReLU(),
            nn.Conv2d(c1, c2, 3, padding=1), nn.ReLU(),
            nn.Conv2d(c2, c3, 3, padding=1), nn.ReLU())
        self.head = nn.Sequential(
            nn.Flatten(),
            nn.Linear(c3 * n * n, 4 * n * n), nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(4 * n * n, digit_count(n) * n * n))

    def forward(self, x):
        return self.head(self.features(x))


def train(model, inputs, targets, epochs=60, batch=64, lr=1e-3, seed=0):
    """MSE + Adam 训练；返回每轮末损失列表。数据已在 CPU 上。"""
    torch.manual_seed(seed)
    generator = torch.Generator().manual_seed(seed)
    optimizer = torch.optim.Adam(model.parameters(), lr=lr)
    loss_fn = nn.MSELoss()
    losses = []
    n = len(inputs)
    for _ in range(epochs):
        order = torch.randperm(n, generator=generator)
        model.train()
        for start in range(0, n, batch):
            idx = order[start:start + batch]
            optimizer.zero_grad()
            loss = loss_fn(model(inputs[idx]), targets[idx])
            loss.backward()
            optimizer.step()
        model.eval()
        with torch.no_grad():
            losses.append(float(loss_fn(model(inputs), targets)))
    return losses


def position_stats(pred_labels, true_labels, atoms_mask):
    """返回 (单位置准确率, 每个样本的原子正确比例数组)。

    只统计初态为原子的格子（空格标签恒为 0，不计入分母）。
    """
    correct = (pred_labels == true_labels) & atoms_mask
    per_sample = correct.sum(axis=1) / np.maximum(atoms_mask.sum(axis=1), 1)
    overall = correct.sum() / max(atoms_mask.sum(), 1)
    return float(overall), per_sample


def summarize(per_sample):
    """论文 Table 1 口径：≥98%、≥99%、100% 正确各自占的样本比例（%）。"""
    return dict(
        ge98=100. * float(np.mean(per_sample >= 0.98 - 1e-9)),
        ge99=100. * float(np.mean(per_sample >= 0.99 - 1e-9)),
        defect_free=100. * float(np.mean(per_sample >= 1.0 - 1e-9)))
