"""Historical local attention/GRU draft; NOT the AlphaQubit architecture.

Unrun draft retained for compatibility. The 2024 paper uses per-stabilizer
recurrent state, additive recurrence, spatial convolutions and line readout.
See alphaqubit_model.py for the reconstruction from its public pseudocode.
Random input zeroing below is a local augmentation, not a paper method.
"""
import numpy as np
import torch
import torch.nn as nn


class AlphaQubitRefDecoder(nn.Module):
    """轮内 Transformer + 跨轮 GRU 的 syndrome 解码器。

    输入体积 (batch, 1, rounds, gh, gw) 的二值探测激活；每个 (轮, 探测器
    槽位) 是一个 token：token = 空间嵌入[y*gw+x] + 取值嵌入[激活位] +
    轮次嵌入[r]。轮内注意力后按槽位求平均得到轮表示，GRU 沿轮轴递推，
    末态经 MLP 输出逻辑 observable 翻转的 logit。
    """

    def __init__(self, rounds, gh, gw, d_model=64, heads=4, seed=0):
        super().__init__()
        torch.manual_seed(seed)
        self.gh, self.gw = gh, gw
        self.spatial = nn.Embedding(gh * gw, d_model)
        self.value = nn.Embedding(2, d_model)
        self.round = nn.Embedding(rounds, d_model)
        layer = nn.TransformerEncoderLayer(
            d_model, heads, dim_feedforward=2 * d_model, batch_first=True)
        self.attention = nn.TransformerEncoder(layer, num_layers=1)
        self.recurrence = nn.GRU(d_model, d_model, batch_first=True)
        self.head = nn.Sequential(nn.Linear(d_model, d_model), nn.ReLU(),
                                  nn.Linear(d_model, 1))

    def forward(self, x):
        """把体积映射为 (batch,) 的逻辑翻转 logit。"""
        batch, _, rounds, gh, gw = x.shape
        slots = gh * gw
        # 激活位作为离散取值查嵌入表；.long() 避免 Embedding 要求整数输入。
        act = x[:, 0].reshape(batch, rounds, slots).long()
        # 坐标网格与 batch 无关，只在首次前向构建缓存。
        if not hasattr(self, '_coord_cache') or self._coord_cache.shape[0] != batch:
            coord = torch.arange(slots, device=x.device).reshape(1, 1, slots)
            step = torch.arange(rounds, device=x.device).reshape(1, rounds, 1)
            self._coord_cache = coord.expand(batch, rounds, slots)
            self._step_cache = step.expand(batch, rounds, slots)
        tokens = (self.spatial(self._coord_cache)
                  + self.value(act)
                  + self.round(self._step_cache))
        # 轮内注意力：(batch*rounds, slots, d)。
        attended = self.attention(tokens.reshape(batch * rounds, slots, -1))
        round_repr = attended.mean(dim=1).reshape(batch, rounds, -1)
        # 跨轮循环：只取最后一个隐状态给读出网络。
        _, hidden = self.recurrence(round_repr)
        return self.head(hidden[-1]).squeeze(-1)


def apply_input_masking(volume, generator, mask_probability=0.5,
                        sample_probability=0.8):
    """本地随机清零扩增；没有对应原论文方法依据。

    对每个训练样本，以 sample_probability 的概率随机把 mask_probability
    比例的激活位清零（视为未观察到事件）；其余样本保持原样。返回新张量，
    不修改输入。
    """
    batch = volume.shape[0]
    selected = (torch.rand(batch, generator=generator) < sample_probability)
    drop = torch.rand(volume.shape, generator=generator) < mask_probability
    drop &= selected.reshape(batch, *([1] * (volume.ndim - 1)))
    return volume * (~drop)


def train_ref_decoder(model, volumes, labels, epochs=12, batch=512, lr=1e-3,
                      seed=0, masking=True):
    """BCE + Adam，支持 input masking；返回每轮末在训练子集上的损失。

    数据已在 CPU 上；遮蔽只发生在训练前向，评估与 MWPM 对照用原始数据。
    """
    torch.manual_seed(seed)
    generator = torch.Generator().manual_seed(seed)
    optimizer = torch.optim.Adam(model.parameters(), lr=lr)
    loss_fn = nn.BCEWithLogitsLoss()
    x_all = torch.from_numpy(volumes)
    y_all = torch.from_numpy(labels)
    losses = []
    n = len(x_all)
    for _ in range(epochs):
        order = torch.randperm(n, generator=generator)
        model.train()
        for start in range(0, n, batch):
            idx = order[start:start + batch]
            xb = x_all[idx]
            if masking:
                xb = apply_input_masking(xb, generator)
            optimizer.zero_grad()
            loss = loss_fn(model(xb), y_all[idx])
            loss.backward()
            optimizer.step()
        model.eval()
        with torch.no_grad():
            logits = model(x_all[: min(n, 4096)])
            losses.append(float(loss_fn(logits, y_all[: min(n, 4096)])))
    return losses


def ref_logical_error_rate(model, volumes, labels, batch=2048):
    """每 shot 逻辑错误率：预测概率过 0.5 与标签比较。"""
    model.eval()
    x_all = torch.from_numpy(volumes)
    predictions = []
    with torch.no_grad():
        for start in range(0, len(x_all), batch):
            logits = model(x_all[start:start + batch])
            predictions.append((torch.sigmoid(logits) > 0.5).numpy())
    predicted = np.concatenate(predictions).astype(np.float32)
    return float(np.mean(predicted != labels)), predicted
