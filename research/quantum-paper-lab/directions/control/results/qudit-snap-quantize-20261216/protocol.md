# SNAP qudit 1–8 bit QKeras 量化运行协议

**旧运行更正。** 归档指标的 scope 误写为 ReLU。旧版隐藏层实际是 `QActivation(quantized_bits(k, 0))`，按下方命令加 `--legacy-signed` 重现。原始结果保留。[新版对照](../../SNAP_STUDENT_COMPARISON.md)使用量化 ReLU 和蒸馏标签。

- 论文目标：arXiv:2506.03323v1 §2.3.1、图 15–17；对蒸馏 MLP 的权重、偏置和 ReLU 激活使用 QKeras 量化（整数位 0），比较 1–8 位量化后的 trace infidelity。原文报告 1–3 位平均不保真度 > 0.01，4–8 位 < 0.01 且随位数增加而下降。
- 输入：归档 10,000 条标签 `../qudit-snap-learning-10000-20261102/dataset.npz`（80/10/10 划分不变）；微调后的 48-12-24 Pareto MLP（1,796 参数，来自 `../qudit-snap-search100-20261216/finetune-11/config-000-model.msgpack`）。
- 两种模式：PTQ（直接量化微调后权重）与 QAT（在量化约束下继续训练 50 epochs，patience=8，按开发集 MSE 选最佳轮次）。
- 评估：QKeras 推理输出映射回 32 个 B-spline 系数后，用精确的 15 维闭系统传播子（512 个中点段）计算平方迹不保真度，保留辅助比特泄漏；另在 1,000 个固定种子（20261216）新角度上复测，不参与选模。
- 环境：独立 venv `directions/control/.deps/qkeras-venv`（Python 3.11.15、TensorFlow 2.22.0、tf-keras 2.22.0、QKeras 0.9.0、NumPy 2.4.6），线程数 2。
- 复跑命令（从 research/quantum-paper-lab 执行）。先用 JAX 环境把 Flax 权重导出为 Keras 顺序数组：

```sh
directions/compilation/.venv/bin/python - <<'PY'
import numpy as np, jax, jax.numpy as jnp, sys
from flax import serialization
from pathlib import Path
sys.path.insert(0, 'directions/control/scripts')
from qudit_snap_learning import PulseNetwork
base = Path('directions/control/results/qudit-snap-search100-20261216/finetune-11')
model = PulseNetwork((48, 12, 24), kind='mlp')
params = serialization.from_bytes(
    model.init(jax.random.PRNGKey(0), jnp.zeros((1, 1))),
    (base / 'config-000-model.msgpack').read_bytes())['params']['regressor']
norm = np.load(base / 'config-000-normalization.npz')
leaves = [x for i in range(4) for x in (params[f'Dense_{i}']['kernel'], params[f'Dense_{i}']['bias'])]
np.savez('exported-config-000.npz', **{f'w{i}': np.asarray(v) for i, v in enumerate(leaves)},
         center=np.asarray(norm['center']), scale=np.asarray(norm['scale']))
PY
directions/control/.deps/qkeras-venv/bin/python directions/control/scripts/qudit_snap_quantize.py \
  --data directions/control/results/qudit-snap-learning-10000-20261102/dataset.npz \
  --weights exported-config-000.npz \
  --legacy-signed --output "$(mktemp -d)/signed"
```
