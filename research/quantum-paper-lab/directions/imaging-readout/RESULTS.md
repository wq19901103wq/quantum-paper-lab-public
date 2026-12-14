# 成像、光镊生成与读出运行记录

日期：2026-10-27。以下是基线、作者工程部分运行或参考实现；未完整复现论文。
本页是早期运行的选择性记录，不覆盖之后的结果；完整清单与状态见 [PAPERS.md](PAPERS.md)，数字以各次运行的 `metrics.json`/`run.json` 为准。

![为什么读出实验同时报告误检和漏检？ 实际空位点，在校准集选定阈值 → 误检率，空位点被判成有原子的比例。另一路从实际有原子，在独立测试集沿用同一阈值 → 漏检率，有原子的位点被判成空的比例。](figures/results.svg)


## 五种传统图像检测方法

16 张校准图、32 张测试图；阈值仅在校准集选择。

限制：固定 PSF 非负线性拟合不是论文迭代 Gauss–Newton；输入不是论文 EMCCD 模拟器。

[完整结果](results/detection-20261027/metrics.json) · [环境与命令](results/detection-20261027/run.json)

## 原子检测算法对比（本地模拟）

按 arXiv:2409.16856 §IV/V 的本地模拟：Poisson+高斯读出噪声、论文式 (1)–(5) 噪声链与 2881 counts/s 拟合率；ROI（≤5 px 圆盘和）、Wiener(balance=10)、RL(4 次) 与分块加权 Gauss-Newton（权重 1/(σ²+λ)、周期重建）。每曝光校准 8 帧、测试 12 帧（19,200 位点）。

80 ms（230 pe）测试错误率：GN 0.66% < Wiener 0.86% < RL 1.11% < ROI 1.56%，与论文 Fig.11 排序一致；GN 单帧 2–9 s（论文优化后 1.84 s，同量级）。论文 FN>FP 规律本地不总成立（读出链差异）；CR 界仅取式 (10) SN-FN 闭式作参照。统一入口退出码 0、用时 709 s；3 项必要单测通过。

[方法、口径与原文对照](ATOM_DETECTION_COMPARISON.md) · [完整指标](results/local-atom-detection/metrics.json) · [环境与命令](results/local-atom-detection/run.json)

## slmsuite GS / WGS

3 种算法 × 2 种目标阵列，共 6 组相位优化。

限制：128×128 数值演示；未实现 U-Net、相机闭环或 SLM 实验。

[完整结果](results/hologram-20261027/metrics.json) · [环境与命令](results/hologram-20261027/run.json)

## CAPS 投影与 C++ 重建

与传统检测同一测试输入：512 位点、0 次误检/漏检。

限制：小型合成数据、已知 PSF/位置；未做自动标定、低间距算法或论文级精度比较。

[完整结果](results/projection-20261027/metrics.json) · [环境与命令](results/projection-20261027/run.json)

## 复跑与历史记录

统一入口拒绝覆盖已有结果，复跑需换一个输出目录。每次记录依赖、命令、输入/源码哈希与原始指标；源码后续修改不会回写旧记录。结果中的本机绝对路径仅表示当时运行位置，复跑请使用当前 checkout 路径。

初次失败目录保留（若有）；catalog/runs.json 指向成功重跑的目录，不把失败计为通过。
