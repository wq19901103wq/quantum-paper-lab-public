# Yan 图 3a：大网络共同已见比例与两套样本约束

## 结果

下表将同一个已见比例同时用于三次 MLP 均值、同批 MWPM，以及三次 MLP 极小值和极大值各自的半 PDF 坐标单位读数带。原图数值及主指标容差不变；差值为本地实测值减论文图读数，单位为百分点。

|码距与数据集|MLP均值：论文 → 本地（差）|MWPM：论文 → 本地（差）|共同 p 可行区间|整数已见数 / 相对实测变动|端点带外最小额外容差|
|---|---:|---:|---|---|---:|
|d3 selection|1.676666 → 1.820000（+0.143334）|1.660000 → 1.670000（+0.010000）|无|无可行整数|0.013419 pp|
|d3 独立 final test|1.676666 → 1.780667（+0.104001）|1.660000 → 1.590000（−0.070000）|95.5947–95.6183%|47,798–47,809 / 最近 +323|在原半单位带内可行|
|d5 selection|7.516686 → 8.928000（+1.411314）|1.369998 → 1.358000（−0.011998）|无|无可行整数|0.076088 pp|
|d5 独立 final test|7.516686 → 9.180667（+1.663981）|1.369998 → 1.468000（+0.098002）|无|无可行整数|0.041198 pp|

selection 实测已见比例为 d3 94.920%、d5 8.714%；final test 为 94.950%、8.718%。d3 selection 与 d5 selection 均须在原图最小/最大各自读数带之外再放宽端点错误率，才可能同时满足既有均值和 MWPM 容差及三次极值。额外容差是对两端各自对称扩展的百分点数，不改动均值或 MWPM 容差。独立测试中仅 d3 有可行区间，属于事后分析；各码距的选模集与测试集没有共同可行 p，因此两套样本不能同时满足全部条件。

本地三次 MLP 极值分别为 d3 selection 1.818–1.822%、final 1.758–1.810%；d5 selection 8.834–9.114%、final 8.976–9.342%。论文图的三次极值为 d3 1.662000–1.703985%、d5 7.251970–7.804151%。端点的半 PDF 坐标单位换算带详见[协议](results/yan-shared-coverage-20261218/protocol.md)。d5 selection 的三次均值偏差 +1.411314 pp 已超过均值允差 0.583205 pp；三次极值也高于对应图示端点。额外端点放宽不能改变这些固定观测，也不等同于本地训练结果。

初稿把 d5 均值的纵坐标 74.206026 用作最大值，原先计算的 d5 测试可行区间因此失效。用既有选模脚本的原图纵坐标经对数轴逐项换算，均值对应 7.516686%，最大值由 75.839496−0.37422×8.934324 换算为 7.804151%。已对两种码距的每个数据集另行遍历 0 至 50,000 个已见样本，整数结果与区间法一致。见[逐项差值](results/yan-shared-coverage-20261218/comparison.csv)与[判定区间](results/yan-shared-coverage-20261218/metrics.json)。

## 来源、方法与限制

原文为 Yan 等 *Rethink the Role of Neural Decoders in Quantum Error Correction*，arXiv:2605.12046v1；图 3a 在出版版 PDF 第 7 页：[出版 PDF](https://raw.githubusercontent.com/mlresearch/v306/main/assets/yan26g/yan26g.pdf#page=7)、[arXiv v1](https://arxiv.org/pdf/2605.12046v1#page=7)。作者代码固定版本为 [aeca633b4c30022193dfe1b18a41e860d3496b87](https://github.com/GrahamYan/QEC-neural-decoder-benchmark/tree/aeca633b4c30022193dfe1b18a41e860d3496b87)。原论文、作者实现及可复用本地训练流程的检索结果沿用[覆盖率总报告](YAN_COVERAGE_COMPARISON.md)，完整模型与训练预算记录在 [d3 协议](results/yan-mlp-large-d3-100k-20261217/protocol.md)及[d5 协议](results/yan-mlp-large-d5-100k-20261217/protocol.md)。

两码距均为 Stim memory-Z 旋转表面码、轮数等于码距、四处噪声率 0.005；Large MLP 使用 1,024 隐藏宽度、6 个残差块、LayerNorm/GELU/dropout 0.1。每码距三种初始化各训练 100,000 条，selection 和 final 各 50,000 条，依原验证准确率规则选模；MWPM 使用作者分解超边基线。没有在本次重训或改变结果选取规则。

输入为[归档实际计数](results/yan-coverage-20261217/counts.json)中的大网络 selection 与 final 已见/未见组及逐初始化错误数。d3 训练集有 8,008 个不同输入，selection 已见 47,460 条、final 已见 47,475 条；d5 分别为 92,619、4,357 和 4,359 条。小网络数据未纳入。以各组错误率固定、只改变已见比例的线性混合求每项约束的 p 区间，并求交。final test 单独分析；同时可行性取 selection 和 final 区间交集。

分组重加权是假设性诊断：作者没有公布相同样本的分组错误数据，固定组内错误率不能证明覆盖率导致论文差异，也不是作者数据或新模型。selection 与 final 同时约束更不是原文选模办法。本报告没有扩大论文复现范围，原模型得分、MWPM 预测和原选中轮次不变。原文主指标仍为逻辑错误率；共同 p、整数样本数、额外读图容差是补充诊断量。

## 复跑

在 `research/quantum-paper-lab/directions/qec/` 下运行：

```sh
python3 -B scripts/yan_shared_coverage.py --output "replay/yan-shared-coverage/metrics.json"
python3 -B -m unittest discover -s tests -p test_yan_shared_coverage.py
```

第一条同时生成同目录 `comparison.csv`（UTF-8、LF）。只依赖 Python 3 标准库；结果定义及读图协议见 [protocol.md](results/yan-shared-coverage-20261218/protocol.md)。
