"""历史小规模神经解码探索，保留旧网络与单处去极化模型供追溯。

这些网络与 arXiv:2605.12046 的作者网络并不同构，不能代替论文结果。
CNN 使用全局平均聚合；量化仅涉及权重，不涉及激活或 QAT。
2026-11-02 修正后续采样的 seed 和逐输出通道量化轴；旧结果不重写。
作者实现的新入口为 run_author_neural.py。
"""
import numpy as np
import stim
import torch
import torch.nn as nn
from pymatching import Matching


def make_circuit(distance, rounds, error_rate):
    """rotated surface code Z-memory 电路（Stim 生成，SD 去极化噪声）。"""
    return stim.Circuit.generated(
        "surface_code:rotated_memory_z", distance=distance, rounds=rounds,
        after_clifford_depolarization=error_rate)


def detector_grid(circuit):
    """由探测器坐标构建 (轮次, gh, gw) 网格映射；返回 (coords_map, rounds, gh, gw)。

    coords_map: 探测器序号 → (r, y_idx, x_idx)。坐标取自电路的
    get_detector_coordinates()，x/y 去重排序后作为网格轴。
    """
    coords = circuit.get_detector_coordinates()
    xs = sorted({c[0] for c in coords.values()})
    ys = sorted({c[1] for c in coords.values()})
    ts = sorted({c[2] for c in coords.values()})
    x_id = {v: i for i, v in enumerate(xs)}
    y_id = {v: i for i, v in enumerate(ys)}
    t_id = {v: i for i, v in enumerate(ts)}
    mapping = {k: (t_id[c[2]], y_id[c[1]], x_id[c[0]])
               for k, c in coords.items()}
    return mapping, len(ts), len(ys), len(xs)


def sample_dataset(circuit, mapping, rounds, gh, gw, shots, seed=None):
    """采样并组装 (体积, 标签)。体积形状 (shots, 1, rounds, gh, gw)。

    seed 传给 Stim；相同版本、硬件、调用次数和 batch 划分下可重放。
    历史运行曾忽略此参数，旧结果仍记录为 OS 熵采样。
    """
    sampler = circuit.compile_detector_sampler(seed=seed)
    det, obs = sampler.sample(shots, separate_observables=True)
    volume = np.zeros((shots, 1, rounds, gh, gw), dtype=np.float32)
    for det_index, (r, y, x) in mapping.items():
        volume[:, 0, r, y, x] = det[:, det_index]
    return volume, obs[:, 0].astype(np.float32)


def volume_to_detections(volume, mapping, num_detectors):
    """把 (shots,1,rounds,gh,gw) 体积按探测器序号还原为 (shots, num_dets)。"""
    shots = volume.shape[0]
    det = np.zeros((shots, num_detectors), dtype=bool)
    for det_index, (r, y, x) in mapping.items():
        det[:, det_index] = volume[:, 0, r, y, x] > 0.5
    return det


def mwpm_logical_error_rate(circuit, det_test, obs_test):
    """在同一批探测事件上运行 PyMatching MWPM，返回每 shot 预测与 LER。"""
    matcher = Matching.from_detector_error_model(
        circuit.detector_error_model(decompose_errors=True))
    predicted = matcher.decode_batch(det_test)
    errors = np.any(predicted != obs_test, axis=1)
    return predicted, float(errors.mean())


class MLPDecoder(nn.Module):
    """结构无关基线：展平 syndrome volume 过全连接（论文式 3）。"""

    def __init__(self, rounds, gh, gw, hidden=(128, 64)):
        super().__init__()
        dims = [rounds * gh * gw, *hidden, 1]
        layers = []
        for a, b in zip(dims, dims[1:]):
            layers += [nn.Linear(a, b), nn.ReLU()]
        layers.pop()
        self.net = nn.Sequential(*layers)

    def forward(self, x):
        return self.net(x.flatten(1)).squeeze(-1)


class DilatedCNN3DDecoder(nn.Module):
    """本地两层膨胀 3D 卷积，卷积后进行全局平均聚合。"""

    def __init__(self, channels=16):
        super().__init__()
        self.net = nn.Sequential(
            nn.Conv3d(1, channels, 3, padding=1), nn.ReLU(),
            nn.Conv3d(channels, channels, 3, padding=2, dilation=2), nn.ReLU())
        self.head = nn.Linear(channels, 1)

    def forward(self, x):
        features = self.net(x).mean(dim=(2, 3, 4))
        return self.head(features).squeeze(-1)


class TDecoder(nn.Module):
    """TCN：每轮共享 2D 卷积嵌入 + 轮维 1D 卷积（论文式 5）。"""

    def __init__(self, channels=16, embedding=8):
        super().__init__()
        self.spatial = nn.Conv2d(1, embedding, 3, padding=1)
        self.temporal = nn.Sequential(
            nn.Conv1d(embedding, channels, 3, padding=1), nn.ReLU(),
            nn.Conv1d(channels, channels, 3, padding=2, dilation=2), nn.ReLU())
        self.head = nn.Linear(channels, 1)

    def forward(self, x):
        batch, _, rounds, gh, gw = x.shape
        per_round = self.spatial(
            x[:, 0].reshape(batch * rounds, 1, gh, gw)
        ).mean(dim=(2, 3)).reshape(batch, rounds, -1).transpose(1, 2)
        features = self.temporal(per_round).mean(dim=2)
        return self.head(features).squeeze(-1)


class TransformerDecoder(nn.Module):
    """卷积 tokenizer + 位置编码 + 注意力（论文式 6 的固定窗口版本）。"""

    def __init__(self, rounds, gh, gw, d_model=32, heads=2):
        super().__init__()
        self.embedding = nn.Conv2d(1, d_model, 3, padding=1)
        self.positional = nn.Parameter(torch.zeros(1, rounds, d_model))
        encoder_layer = nn.TransformerEncoderLayer(
            d_model, heads, dim_feedforward=2 * d_model, batch_first=True)
        self.attention = nn.TransformerEncoder(encoder_layer, num_layers=1)
        self.head = nn.Linear(d_model, 1)

    def forward(self, x):
        batch, _, rounds, gh, gw = x.shape
        tokens = self.embedding(
            x[:, 0].reshape(batch * rounds, 1, gh, gw)
        ).mean(dim=(2, 3)).reshape(batch, rounds, -1)
        tokens = tokens + self.positional[:, :rounds]
        return self.head(self.attention(tokens).mean(dim=1)).squeeze(-1)


def build_decoder(name, rounds, gh, gw, seed=0):
    """按名构建四类解码器；输出维度统一为 1（BCE logits）。"""
    torch.manual_seed(seed)
    heads = dict(mlp=MLPDecoder, cnn=DilatedCNN3DDecoder, tcn=TDecoder,
                 transformer=TransformerDecoder)
    if name == 'mlp':
        return heads[name](rounds, gh, gw)
    if name in ('cnn', 'tcn'):
        return heads[name]()
    return heads[name](rounds, gh, gw)


def train_decoder(model, volumes, labels, epochs=12, batch=512, lr=1e-3,
                  seed=0):
    """BCE + Adam；返回每轮末损失。数据已在 CPU 上。"""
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
            optimizer.zero_grad()
            logits = model(x_all[idx])
            if logits.ndim > 1:
                logits = logits[:, 0]
            loss = loss_fn(logits, y_all[idx])
            loss.backward()
            optimizer.step()
        model.eval()
        with torch.no_grad():
            logits = model(x_all[: min(n, 4096)])
            losses.append(float(loss_fn(logits if logits.ndim == 1
                                        else logits[:, 0],
                                        y_all[: min(n, 4096)])))
    return losses


def logical_error_rate(model, volumes, labels, batch=2048):
    """每 shot 逻辑错误率：预测概率过 0.5 与标签比较。"""
    model.eval()
    x_all = torch.from_numpy(volumes)
    predictions = []
    with torch.no_grad():
        for start in range(0, len(x_all), batch):
            logits = model(x_all[start:start + batch])
            predictions.append((torch.sigmoid(logits if logits.ndim == 1
                                              else logits[:, 0]) > 0.5)
                               .numpy())
    predicted = np.concatenate(predictions).astype(np.float32)
    return float(np.mean(predicted != labels)), predicted


def fake_quantize(tensor, bits, channel_axis=0):
    """逐输出通道对称权重量化（round-to-nearest），返回 fake-quant 张量。"""
    qmax = 2 ** (bits - 1) - 1
    reduce_dims = tuple(i for i in range(tensor.ndim)
                        if i != channel_axis % tensor.ndim)
    peak = tensor.abs().amax(dim=reduce_dims, keepdim=True) if reduce_dims else tensor.abs()
    scale = peak.clamp(min=1e-12) / qmax
    return torch.clamp((tensor / scale).round(), -qmax - 1, qmax) * scale


def quantize_model_weights(model, bits):
    """对全部 Conv/Linear 权重做逐输出通道（axis 0）INT 对称 fake-quant。"""
    with torch.no_grad():
        for module in model.modules():
            if isinstance(module, (nn.Conv1d, nn.Conv2d, nn.Conv3d, nn.Linear)):
                module.weight.copy_(fake_quantize(module.weight, bits, 0))
    return model
