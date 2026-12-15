# CNN 分配：参考实现、口径与原文对照

[方向入口](README.md) · [逐篇状态](PAPERS.md) · [代码目录](CODE_INDEX.md) · [结果索引](RESULTS.md)

按 Applied Sciences 14, 7877 (2024) §2–§4 实现 CNN 分配参考流程并完成一次训练评估：SciPy Hungarian 生成最优标签、按论文做数位拆分编码、小型 CNN 以 MSE 回归训练，在测试集上按论文口径统计单位置准确率与整阵列比例，并计时对比求解器。作者 CNN 与数据集未公开（正文称数据依请求提供），本文实现完全依据论文文字描述。

## 方法来源与复用范围

![怎样教 CNN 给原子安排目标位置？ 占据图和目标阵列，构造分配问题 → Hungarian 标签，求最优分配并拆分数位编码 → CNN 回归，用均方误差拟合标签 → 两种粒度评分，单位置正确与整阵列全对分别统计。](figures/cnn-comparison.svg)

论文：Rattanamongkhonkun, Pongvuthithum & Likasiri, *Rearrangement of Single Atoms by Solving Assignment Problems via Convolutional Neural Network*, Appl. Sci. **14**, 7877 (2024)，[DOI](https://doi.org/10.3390/app14177877)，[inspirehep 存档 PDF](https://inspirehep.net/files/27f467c317b229764f23aa7a84dcbae1)。

| 层次 | 代码 | 职责 |
| --- | --- | --- |
| 代价模型 | [cnn_assignment.py](scripts/cnn_assignment.py) `target_block`/`optimal_labels` | 居中 m×m 目标；欧氏距离平方（α=2）；SciPy `linear_sum_assignment` 求最优分配（等价替代论文带 M 罚的全矩阵） |
| 标签编码 | `encode_digits`/`decode_digits` | 输出按数位拆分：10×10 拆 2 位，更大网格拆 3 位（百/十/个各占 n² 维，'0' 记 000），按论文 Step 1 |
| 网络 | `AssignmentCNN` | 3×3 卷积（pad 1）+ ReLU + Dropout(0.005) + 线性层，MSE + Adam，按论文 §3；通道数 [16,32,16] 是本地默认（论文未公布） |
| 训练评估 | [run_cnn_assignment.py](scripts/run_cnn_assignment.py) | 80:20 划分、训练、单位置/整阵列口径统计、SciPy 与 CNN 前向计时 |

复用 SciPy（匹配求解与距离）与 PyTorch 2.5.1（.venv-rl 已有），不新增依赖；不模拟碰撞调度或硬件，CNN 只预测分配。

## 实验条件与口径

| 项目 | 论文 | 本次运行 |
| --- | --- | --- |
| 网格（目标边长，原子数） | 10×10（7，49）、13×13（9，81）、21×21（13，169） | 相同三组 |
| 数据集规模 | 200,000 / 600,000 / 1,000,000 | 4,000 / 3,000 / 2,000（远小于论文） |
| 划分 | 80:20 | 相同 |
| 训练 | PyTorch 2.4.0，RTX 4090，轮数未公布 | PyTorch 2.5.1（CPU），60 轮，batch 64，Adam 1e-3 |
| 标签 | MATLAB R2019a Hungarian | SciPy Jonker–Volgenant（子矩阵，等价） |
| 计时口径 | MATLAB `cputime` vs Python `time`，5,000 组平均 | SciPy 求解与 CNN 前向各测数百组取中位 |

旧训练按以下定义计分。后续[核对图 6–8 和表 1](CNN_CONSISTENCY_COMPARISON.md)发现，只计原子时两个规模无法满足原表各项。下列指标保留原有定义。`position_accuracy` = 预测目标与最优目标一致的原子占比（只计初态为原子的格子）；`ge98`/`ge99` = 单个测试样本内原子正确比例 ≥98%/≥99% 的样本占比；`defect_free` = 100% 正确的样本占比。

## 实际结果（本地小数据集，2026-10-28）

| 网格 | 数据集 | 单位置准确率 | ≥98% 样本 | ≥99% 样本 | 无缺陷样本 | SciPy 求解 | CNN 前向 | 加速比 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 10×10 | 4,000 | 57.62% | 0% | 0% | 0% | 0.183 ms | 0.057 ms | 3.2× |
| 13×13 | 3,000 | 14.36% | 0% | 0% | 0% | 0.413 ms | 0.115 ms | 3.6× |
| 21×21 | 2,000 | 7.95% | 0% | 0% | 0% | 1.543 ms | 0.417 ms | 3.7× |

与论文 Table 1 对照：原文单位置准确率为 99.63%/98.93%/97.24%，无缺陷样本占 87.85%/68.54%/4.45%。**本次交付是可运行的参考实现，尚未复现论文效果**：本地准确率显著更低，差距原因未确认——数据集规模（小 50–500 倍）、训练预算（CPU 60 轮）、网络宽度（论文未公布通道数与轮数）都是候选差异，无法定位主因。趋势与原文一致——准确率随规模下降（10×10 最高、21×21 最低），数位回归下无缺陷整阵列要求所有位全对，本地为 0 并不意外（论文 21×21 无缺陷也仅 4.45%）。

计时与论文 Table 2 对照：原文称 10×10 加速 ≥5×、21×21 ≥200×（MATLAB R2019a Hungarian）。本地 SciPy 子矩阵求解已远快于 MATLAB 全矩阵实现，故本地加速比只有 3–4×；但"前向快于求解、且差距随规模扩大"的方向一致（CNN 前向 0.06→0.42 ms 增长远慢于 SciPy 0.18→1.54 ms）。最初的存档文本未含绝对时间。现已[补录原表计时](CNN_CONSISTENCY_COMPARISON.md)并重算。

## 归档与运行

- [汇总指标](results/local-cnn-assignment/metrics.json)：每组配置、损失曲线、准确率口径统计、计时中位数与环境哈希见同目录 `run.json`。
- 复跑（约 10 分钟，CPU）：

```sh
python3 scripts/run_experiment.py rearrangement-cnn-assignment \
  --output directions/rearrangement/results/local-cnn-assignment-rerun
directions/rearrangement/.venv-rl/bin/python -m unittest discover \
  -s directions/rearrangement/tests -p test_cnn_assignment.py -v
```

数据集由 `--seed` 完全可复现，不归档原始样本；`--dataset-size`、`--epochs` 可调。

## 与原文的差距（如实记录）

1. **尚未复现论文效果**：差距原因未确认。候选差异包括数据集规模（论文 20 万–100 万组，本地 2 千–4 千组）、训练预算（CPU 60 轮）与网络宽度（论文未公布通道数、轮数、batch），均无法逐项对齐定位。
2. **网络与训练细节**：通道数、轮数等论文未公布，本地为明确记录的小默认值。
3. **求解器基线**：原文用 MATLAB 全矩阵 Hungarian（慢），本地用 SciPy 子矩阵（快），加速比口径因此不同。
4. **未覆盖**：碰撞自由的路径调度、真实原子装置；CNN 只输出分配。
5. 补齐条件：作者 CNN/数据集（依请求提供）或等规模本地数据与 GPU 训练预算；差距定位需要对齐网络与训练配置。
