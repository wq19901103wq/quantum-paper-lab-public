# Yan MLP 训练后量化（PTQ）与幅值剪枝后处理诊断协议（2026-12-17）

## 目标与边界

- 论文：Yan 等，*Rethink the Role of Neural Decoders in Quantum Error Correction*，arXiv:2605.12046v1 / PMLR v306，`https://raw.githubusercontent.com/mlresearch/v306/main/assets/yan26g/yan26g.pdf`。
- 原论文相关位置（目录索引，不是数值转录）：正文 3.2 Model Compression Pipeline（Quantization scheme、Layer mapping）、4.2 Model Compression and Optimization、附录 D.2 Quantization and Pruning（PTQ implementation、QAT implementation）。原论文若报告的是 QAT/W4A4，不能把在已训 FP32 权重上做的权重量化/剪枝后处理当作原 QAT 训练复现。
- 本次在**本地已训 d=3、10 万训练样本的 MLP（seeds 17/29/43）**上做后处理诊断，不重新训练。原型权重来自 `results/author-neural-d3-100k-20261102/mlp-seed{17,29,43}/best.pt`，最终测试数据为该归档的 `final.npz`（50,000 shots）；MWPM 参照使用同批保存的 `final-predictions.npz`（若缺失则用同 `model.dem` 重算）。只有 `final` 集用于报告，不用 `selection` 选择量化或剪枝参数。

### 出版版 PDF 核对状态

子任务快照最初无法读取 PDF；主工作区已核对[出版版第 7–8 页图 4、第 4.2 节与表 2](https://raw.githubusercontent.com/mlresearch/v306/main/assets/yan26g/yan26g.pdf#page=8)：量化（PTQ W8A8、PTQ W4A4、QAT W4A4）与剪枝只覆盖 **3D-CNN、TCN、Transformer**，**没有 MLP 对应行**。因此 MLP 后处理仅作本地诊断，原文列留空、不计算原文差值；随后已在主工作区用 `.venv` 与本地权重完成全部 3 个种子的评估（见 `metrics.json`）。

## 本次固定比较口径

- 模型：固定作者实现 `aeca633b4c30022193dfe1b18a41e860d3496b87` 的 `MLPDecoder(circuit.num_detectors, ratio=.5)`，与训练归档一致；加载 `best.pt`，不更新参数、不训练、不使用 GPU。脚本先按归档 `run.json` 的 `signature.source_hashes` 校验作者源码。
- 推理环境：CPU，`OMP_NUM_THREADS=1`，`torch.set_num_threads(1)`；每条记录保存实际版本与输入哈希。
- 数据与指标：保存的 `final.npz`（`X`、`Y`，50,000 条，data seed 20261104），每 shot 逻辑错误率 LER = 错例数 / 50,000；同时给出 Wilson 95% 区间、与同批 MWPM 的配对错例和差值（百分点）。三个 seed 逐个报告，均值/样本标准差只描述同一测试集上的初始化波动，不把 150,000 条当作独立重复。
- FP32 复核：重新前向 FP32 模型，与归档 `final-predictions.npz` 的 `neural` 逐 shot 比较；记录是否完全一致及错误计数，若不一致则标记，不把新前向静默当作归档值。

### 量化条件（权重量化 PTQ，不是 W4A4 QAT）

- 位宽：W8、W4；不量化激活，不做 QAT，不做校准集搜索。
- 逐输出通道对称 fake-quant：对每个 Conv/Linear 权重矩阵按输出通道（第 0 轴）取 `peak = max |W|`，`qmax = 2^(bits-1) - 1`，`scale = max(peak, 1e-12) / qmax`，`Wq = clamp(round(W/scale), -qmax, qmax) * scale`。每个输出通道独立缩放；全零通道保持零。
- 偏置与 BN：Linear/Conv 的 bias 保持 FP32 不量化；若模型含 BatchNorm，评估模式下的 running mean/var 与 affine 参数亦保持 FP32 不量化；不把 BN 折叠进权重（避免改变归约/舍入口径）。残差/激活/阈值保持 FP32。
- 组合条件中的顺序固定为“先剪枝置零，再对剩余权重做逐通道对称量化”。

### 剪枝条件（全局非结构化幅值剪枝）

- 作用范围：所有隐藏 Conv/Linear 权重做全局非结构化幅值剪枝，保护最后一层 Linear（输出层），偏置与 BN 参数不剪。与作者 `compression.py`/附录 D.2 的“保护输出层、全局剪枝”思路一致，但本次由本地脚本显式实现并记录实际保留/删除数，不声称复刻作者掩码。
- 比例：默认 **80%**（0.80），对应既有报告转录的表 2 d=3 TCN 压缩比例；因为原文 MLP 行尚未核对，这只是固定用于本地诊断的默认值，不宣称是“原文 MLP 比例”。删除数 `k = round(可剪权重总数 × ratio)`，按 `|w|` 全局升序删除；记录实际删除/保留权重数及剪枝后为零的比例。
- 条件集合：`fp32`、`w8`、`w4`、`prune80`、`prune80_w8`、`prune80_w4`，另附同批 `mwpm`。若原文核对后需要其它比例，脚本提供 `--prune-ratio`，必须改协议后重跑。

### 与原文比较的规则

- 若原文有同模型、同码距、同位宽、同剪枝比例、同校准集的 MLP 行，才填写原文列并计算“本次−原文”差值；若原文只有 QAT 或只覆盖其它网络/其它码距，则明确写“无对应行，不作差值”，本地后处理结果仅作诊断，不视为原论文方法复现。
- 原论文的 QAT 使用训练时伪量化与低比特激活（例如既有报告 D.4 的 W4A4），本次脚本没有激活量化与训练，不能据此判断原文 QAT 或硬件资源结论。

## 命令与产物

在仓库根目录、具备作者源码、已训权重与 `.venv` 的工作区运行：

```sh
OMP_NUM_THREADS=1 research/quantum-paper-lab/directions/qec/.venv/bin/python \
  research/quantum-paper-lab/directions/qec/scripts/yan_mlp_ptq.py \
  --source tmp/research-all/neural-benchmark \
  --archive research/quantum-paper-lab/directions/qec/results/author-neural-d3-100k-20261102 \
  --output research/quantum-paper-lab/directions/qec/results/yan-mlp-ptq-20261217
```

脚本生成 `metrics.json`（逐 seed/条件、方法、输入哈希、汇总）和 `comparison.csv`（每行一个 seed/条件下的 LER、Wilson 区间、MWPM 对照与差值）；`run.json` 记录命令、状态、版本、源码/输入哈希与耗时。可选 `--paper-reference-json` 传入核对后的原文百分比表，仅为避免手抄到 CSV 出错，不改变未核对时原文列留空的规则。

## 快照实测阻塞情况

本次工具在私有 Git 快照中检查到：

- 根 `.gitignore` 忽略 `*.pt`、`*.npz`、`tmp/`、`.venv*/`；快照里 `author-neural-d3-100k-20261102/mlp-seed*/best.pt`、`final.npz`、`final-predictions.npz` 及 `d5` 对应文件均不存在，`.venv` 与作者源码 `tmp/research-all/neural-benchmark` 也不存在。
- 快照 Python 仅有标准库 3.13，未安装 `torch`、`numpy`、`stim`、`pymatching`、`brevitas`；且沙箱禁止联网，无法取得出版版 PDF。

因此本地 PTQ/剪枝数值**未运行**；`metrics.json`、`comparison.csv`、`run.json` 记录为 `status=blocked_missing_artifacts`，只保留可从归档 `metrics.json` 直接核对的 FP32/MWPM 参照，不填造任何 W8/W4/剪枝或原文数字。纯逻辑脚本与单元测试已完成并在标准库环境执行；取得缺失权重/数据、`.venv` 和出版版 PDF 后按上述命令复跑即可补齐。
