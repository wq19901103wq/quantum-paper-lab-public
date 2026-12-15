# AlphaQubit 扩展数据图 2a 的三态读出

**上图三条密度曲线的 183 个折点全部吻合。** 下图按图注的泄漏先验 0.5% 计算时，1,035 个后验读数中 833 个吻合。把先验改为 0.1% 可解释偏差，但没有作者作图配置确认。只计读出模型的部分复现。解码器训练与逻辑错误率仍见[原实验](ALPHAQUBIT_COMPARISON.md)。

![左图为密度的对数，右图放大后验过渡区。空心点为论文读数，实线为图注条件，虚线为另算的先验。](results/alpha-readout-20261215/comparison.png)

## 原文和可复用材料

Bausch 等，[Learning high-accuracy error decoding for quantum processors](https://doi.org/10.1038/s41586-024-08148-8)，Nature 635 (2024)，[正式版 PDF 第 20 页](https://pmc-oa-opendata.s3.amazonaws.com/PMC11602728.1/PMC11602728.1.pdf#page=20)与[公开全文](https://pmc.ncbi.nlm.nih.gov/articles/PMC11602728/)的 Measurement noise。按 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 从原图提取折点并在此重绘，图形与标注已改。

从[作者数据清单](https://storage.googleapis.com/gdm-qec/README)查到稳定子读出与泄漏是分开的字段。再搜软读出实现，发现 [Hanisch 等的项目](https://github.com/quantumjim/soft_information_decoding)用超导实验 IQ 点云的核密度估计，适用重复码。[同名第三方网络](ALPHA_TRAJECTORY_COMPARISON.md)也使用了简化噪声。这里采用论文给定的单轴分布，未引入这些替代模型或假设已获得作者网络权重。

## 从跃迁时刻算密度

测量时长按寿命归一化，t = 0.01，SNR = 10。状态 0 的噪声为方差 1/20 的高斯。对状态 i = 1、2，抽指数跃迁时刻 u，速率 it，读出中心为 i − 1 + min(u, 1)，再加同一高斯噪声。与原文一致，只允许衰减一级。

对周期内的所有跳变时刻用 512 等分 Simpson 积分，并加上存活到读出结束的概率质量。所得密度和 Methods 误差函数闭式最大差 3.58×10⁻¹³ 以内。另用固定种子每态仿真 20 万次，样本均值相对理论值依次差 −0.000289、−0.000499、−0.000696。原图的直方图没有逐桶计数，主比较使用黑色密度线。没有训练或挑选样本。

上图用 log₁₀ 密度，下图用三态后验概率。下表逐行列出绝对误差最大的折点，差值为仿真减原图。按 PDF 半线宽判断，分别允许约 0.02330 和 0.003125，绿色宽度由两条边界相减，允许约 0.006249。

| 量 | 通过 | z | 原图 | 仿真 | 差值 |
|---|---:|---:|---:|---:|---:|
| 密度对数 0 | 60/60 | −0.885453 | −3.152963 | −3.153561 | −0.000597 |
| 密度对数 1 | 61/61 | 1.864020 | −2.995376 | −2.994818 | +0.000558 |
| 密度对数 2 | 62/62 | 2.956603 | −3.730287 | −3.731008 | −0.000720 |
| 后验 0 | 345/345 | 0.493868 | 0.515558 | 0.515971 | +0.000413 |
| 后验 1 | 248/345 | 1.772046 | 0.682778 | 0.300261 | −0.382518 |
| 后验 2 | 240/345 | 1.772046 | 0.317218 | 0.699739 | +0.382522 |

## 为什么只在泄漏一侧偏移

图中三态用 wᵢPᵢ 除以三者之和。网络另用的 post1 要在未泄漏条件下归一化，已在表格文件单列。原图为堆叠面积，读取蓝色下边界和紫色上边界折点的并集，在另一条边界上线性插值。三态占比相加为 1，每个横坐标只有两个独立量。

保持前两态等权，设原图紫色占比为 p，反解先验得到 w₂ = p(P₀ + P₁) / [p(P₀ + P₁) + 2(1 − p)P₂]。为避免两端舍入误差，只看 0.1 < p < 0.9 的 38 个点。推得范围为 0.09985%–0.10014%，中位数为 0.10002%。正文微调段与扩展数据图 6a 提到约 0.1% 的泄漏发生率，这不一定是画图时所用的先验。

以 0.1% 另算，1,035 项最大差 0.000419 以内，其中未参与反推的 921 项全部在容差内。这是对同一幅图做的事后诊断。仍以图注 0.5% 为主比较，不能据此断定作者笔误。

## 复跑

在本方向目录运行，仿真和测试只用 Python 3.11 标准库。出图另需 Matplotlib 3.11.2。

```sh
python3 -B scripts/alpha_readout.py --output replay/alpha-readout/metrics.json
python3 -B -m unittest discover -s tests -p test_alpha_readout.py
python3 -B scripts/alpha_readout_plot.py replay/alpha-readout
```

可选用 Poppler 26.06.0 和上面的正式版 PDF 重新提取。程序检查 PDF 的 SHA-256。

```sh
python3 -B scripts/alpha_readout_inputs.py PMC11602728.1.pdf replay/alpha-readout/reference.csv
cmp results/alpha-readout-20261215/reference.csv replay/alpha-readout/reference.csv
```

[协议](results/alpha-readout-20261215/protocol.md) · [图中读数](results/alpha-readout-20261215/reference.csv) · [逐点比较](results/alpha-readout-20261215/comparison.csv) · [统计与直方图](results/alpha-readout-20261215/metrics.json) · [环境和依赖](results/alpha-readout-20261215/run.json) · [测试](tests/test_alpha_readout.py)

## 公开 Pauli+ 数据使用同一个先验吗

另查 [Google DeepMind 公开数据](https://storage.googleapis.com/gdm-qec/README)。用旧实验已保存的距离 3、25 轮、每轮 8 个稳定子的三个前缀，避开由末测量派生的第 26 行。在 1,433,600 个观测中，按[事先约定](results/alpha-readout-20261215/protocol.md)取 post1 在 [0.1, 0.9] 的全部 58,396 项，避免条件概率靠近 0 和 1 时反演不稳。没有无效 post2。

在两非泄漏态等权、与图 2a 相同的密度模型下，先在 [0, 1] 二分求解 post1 = P₁/(P₀ + P₁)，得到 z。再用上节的公式把同位置 post2 换为等效先验。两列都来自作者数据，没有使用论文后验折点。这里比较的是后验概率的相对误差，允许 1%，与图形半线宽分开。

| 分片 0 的前缀 | 入选项 | 等效先验中位数 | 0.5% 通过数 | 0.1% 通过数 | 固定训练中位数的最大相对差 |
|---|---:|---:|---:|---:|---:|
| 训练 4096 条 | 33326 | 0.13481663% | 0 | 0 | 用于估计 |
| 验证 1024 条 | 8363 | 0.13482719% | 0 | 0 | 0.01473% |
| 测试 2048 条 | 16707 | 0.13480007% | 0 | 0 | 0.02612% |

归档样本更接近 **0.1348%**。在两项候选失败后，固定训练前缀中位数，另两组 25,070 项均在 1% 相对差内。数据生成的等效先验、示意图的先验和实际泄漏发生率应分别记录。该结果限于指定距离、分片及概率区间，不能据此指定其他码距或作者整套训练参数。

[两列配对读数](results/alpha-readout-20261215/prior.gz)由 Google DeepMind 提供的 Pauli+ 数据按 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 截取、筛选和重排。每组一个 JSON 行头，随后是 n 条小端 uint32 展平位置及两个 float32 读数。原始分片链接和前缀哈希见[分组结果](results/alpha-readout-20261215/priors.json)。[反演脚本](scripts/alpha_prior.py)只用标准库。

```sh
python3 -B scripts/alpha_prior.py --output replay/alpha-readout/priors.json
```

可选用 [TFRecord 读取器](scripts/alphaqubit_data.py)和[配对提取程序](scripts/alpha_prior_inputs.py)重新构建输入。读取依赖见 [requirements.in](requirements.in)，提取用 NumPy 1.26.4。目标目录须无同名旧数据。

```sh
python3 -B scripts/alphaqubit_data.py --output replay/source --split train --count 4096
python3 -B scripts/alphaqubit_data.py --output replay/source --split eval --count 1024
python3 -B scripts/alphaqubit_data.py --output replay/source --split test --count 2048
python3 -B scripts/alpha_prior_inputs.py replay/source replay/prior.gz
```
