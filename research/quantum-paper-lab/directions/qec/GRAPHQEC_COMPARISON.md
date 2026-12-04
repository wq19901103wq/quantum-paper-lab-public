# GraphQEC：作者模型的 CPU 推理与 BP+OSD 对照

更新：2026-11-02。已运行作者 BB72 神经网络，不再受原 FLA 的 CUDA 依赖阻碍；当前是三个噪声点的小样本部分复现，不能代表全文完成。

来源：[论文](https://arxiv.org/abs/2502.19971)、[作者工程](https://github.com/Fadelis98/graphqec-paper)，提交 `51c40743d9cb83a468c4512e34752ea807f1ce21`（MIT）；作者发布的 BB72 checkpoint SHA256 为 `b5b5bb3f64fb9d07887a3c29bef182794f745b77d1f268db80eaf3296445f149`。

## 模型、预算和指标

![BB72 小网格上的比较经过哪些步骤？ 同一电路与噪声点，五轮 syndrome，保留各法输入约定 → 分为「神经解码，CPU 注意力实现加载作者 BB72 权重」和「BP+OSD，沿作者 Z 配置做传统解码」两路 → 原指标换算，按逻辑位错误换算每轮失败率，样本未配对。](figures/graphqec-comparison.svg)

使用作者 ETHBB72 电路，12 个逻辑比特、5 个 syndrome cycles，电路级 Pauli 噪声。神经网络按作者 ZX 输入运行，BP+OSD 按作者 Z 配置运行，两方法的样本并非配对。种子为 424242，每点各 1,024 shots，全部结果纳入。

主指标沿作者分析脚本：令 `q=failed_qubits/(shots*12)`，每轮逻辑失败率为 `(1-(1-2*q)**(1/(cycles+1)))/2`。这里 cycles=5，所以指数分母是 6。逻辑块错误率另列，不能当成单逻辑比特错误率。最初两个运行文件中使用另一非线性换算的字段仍保留，正式比较以 [派生 metrics.json](results/graphqec-comparison-20261102/metrics.json) 为准；重算未增加 shots，公式已与作者 CSV 中全部 BB72 行逐项一致。

原扫描 p=0.001 到 0.0075，步长 0.0005。作者 NN 每批 80,000 shots、batch 125、至少 5,000 failed shots；BP+OSD 每批 10,000、batch 25、至少 1,000 failed shots，max_iter=3,000、OSD order=10。本次未达到原统计停止预算。原训练为 5M updates×1,024、1B 数据、23 cycles、p=0.005、seed 42，学习率 1e-4 到 5e-6；本次加载权重，未重训。

## 结果

| p | 本地 GraphQEC /轮 | 作者 GraphQEC /轮 | 本地 BP+OSD /轮 | 作者 BP+OSD /轮 |
| --- | ---: | ---: | ---: | ---: |
| 0.003 | 0.000149308 | 0.000099857 | 0.001008764 | 0.000779770 |
| 0.005 | 0.001723773 | 0.001529884 | 0.006849244 | 0.006646519 |
| 0.0075 | 0.016076515 | 0.014607887 | 0.038985807 | 0.035943161 |

作者 NN 对应 shots 为 720,000 / 80,000 / 80,000，BP+OSD 为 160,000 / 80,000 / 80,000。本地 NN 的错误逻辑位数为 11 / 126 / 1,094，错误 shots 为 2 / 24 / 203；BP+OSD 分别为 74 / 488 / 2,369 和 11 / 85 / 386。低噪声点只有 2 个神经解码失败 shots，误差较大。三个点均显示神经网络优于 BP+OSD，但本地绝对值比作者高，尚不能据此宣称逐点复现或把差距归于单一原因。

12 个逻辑位可能相关，未保存每 shot 错误位数，不能把 12×shots 当成独立二项样本计算误差条。派生文件只给块错误率的 Wilson 95% 区间。

## 兼容实现与运行代价

[graphqec_cpu.py](scripts/graphqec_cpu.py) 沿用 FLA 0.3.0 的递推公式（提交 `17dd5662554d46b6bcb1d1ff728cebb461c9aef9`，许可证同目录），以 PyTorch CPU 操作替换相关 kernel。保留模型结构；移除 `_orig_mod.` 前缀，两个冗余静态边表先逐元素确认一致，再 strict load 28,032,689 个参数。零 syndrome 四个样本均成功。三个针对递推、归一化和状态的测试通过，尚无原 CUDA kernel 的数值对照；不支持训练 chunk、mask、varlen 或 cache，不能当作完整 FLA 移植。

本地 NN 三点解码分别 666.052 / 645.903 / 561.228 秒，完整运行 1,889.784 秒，峰值 RSS 1,524,826,112 bytes。BP+OSD 解码分别 140.395 / 191.656 / 389.931 秒。它们是本机批量墙钟，不是作者 GPU 吞吐或在线延迟。

运行入口：[作者推理](scripts/graphqec_author_inference.py)、[指标重算](scripts/graphqec_compare.py)；原始结果：[NN](results/graphqec-nn-20261102/metrics.json)、[BP+OSD](results/graphqec-bposd-20261102b/metrics.json)。尚缺原预算训练、完整码族/噪声网格、原停止预算及 GPU 性能对照。
