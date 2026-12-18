# Yan 图 3a 大网络共同已见比例分析协议

## 范围与来源

对象是 Yan 等 *Rethink the Role of Neural Decoders in Quantum Error Correction* 的出版版图 3a 中 Large MLP 的 d=3、d=5 两格。原文版本为 arXiv:2605.12046v1，出版 PDF 第 7 页：[出版 PDF 图 3a](https://raw.githubusercontent.com/mlresearch/v306/main/assets/yan26g/yan26g.pdf#page=7)，[arXiv v1 PDF](https://arxiv.org/pdf/2605.12046v1#page=7)。作者仓库和固定版本为 [GrahamYan/QEC-neural-decoder-benchmark，aeca633b4c30022193dfe1b18a41e860d3496b87](https://github.com/GrahamYan/QEC-neural-decoder-benchmark/tree/aeca633b4c30022193dfe1b18a41e860d3496b87)。原文、作者代码、适配实现和实现差异的检索记录沿用 [YAN_COVERAGE_COMPARISON.md](../../YAN_COVERAGE_COMPARISON.md)；直接复用现有训练协议及归档数据，不访问网络、不重新运行作者训练。

输入仅为 [yan-coverage-20261217/counts.json](../yan-coverage-20261217/counts.json) 的大网络 selection 与 final 分组总数及三个初始化逐组错数、MWPM 错数。每个集合 50,000 条。selection 的 d3 已见/未见数为 47,460/2,540，d5 为 4,357/45,643；final 分别为 47,475/2,525 和 4,359/45,641。d3/d5 训练集不同向量数是 8,008/92,619。没有载入或合并另一次小网络数据。

## 论文条件与图读数

沿用 [d3 Large MLP 协议](../yan-mlp-large-d3-100k-20261217/protocol.md)及[d5 Large MLP 协议](../yan-mlp-large-d5-100k-20261217/protocol.md)：Stim memory-Z 旋转表面码，码距及轮数为 3 或 5，四处噪声率均为 0.005；Large MLP 输入为探测器综合征，隐藏宽度 1,024、6 个残差块、LayerNorm、GELU、dropout 0.1。每个码距使用三次独立初始化（17、29、43），每次训练 100,000 条，选模与独立最终测试各 50,000 条，按作者验证准确率规则选择 epoch。基线是同批 PyMatching/MWPM，按作者分解超边检测器错误模型计算。

论文图上点的均值、三次极值和 MWPM 原值（%）沿上述协议：d3 为 1.676666208、1.662000490、1.703985187、1.659999742；d5 为 7.516685788、7.251970106、7.804150525、1.369997672。均值和 MWPM 的容差沿原协议，d3 为 0.246773385/0.245548710 个百分点，d5 为 0.583204546/0.235671849 个百分点。不得因本次结果改变。

极值改用图上三次 MLP 的最小、最大各自读数带：沿出版 PDF 矢量纵轴标定，d3 y 坐标端点为 120.540824（最小）与 120.540824−0.37422×17.708197（最大），d5 为 75.839496（最小）与 75.839496−0.37422×8.934324（最大）。74.206026 对应均值。与既有 yan_selection_bound.py 的四个纵坐标及原图百分数分别核对；分别向两侧扩展半个 PDF 坐标单位，再经原图对数纵轴换算成错误率区间。区间按顺序统计量约束：三个预测中至少一个落入最小端带、至少一个落入最大端带，其余值不能低于最小端带下边界或高于最大端带上边界。两个端点约束与三次均值、同批 MWPM 共用同一个已见比例 p，求其交集。端点额外容差以百分点计，表示在上述半坐标单位读图带之外，对最小和最大端带各自对称增加的错误率容差。

## 分析定义与解释边界

对 selection、final 分别固定各分组实测的 MLP/MWPM 错数率，只以 p 线性混合已见组与未见组。逐初始化保留各自错数。selection 是主要反演对象；独立 final test 使用相同的约束另求可行集，但不参与模型选择。再计算两套集合的 p 区间交集，作为更严格的同时可行性描述，不把测试集包装成原文选模规则。

这是对既有归档结果的事后重加权诊断。作者没有发布这批数据按覆盖组拆分的逐样本错数，且本地已见/未见错误率固定是假设；因此不可称为重新训练、作者数据、论文新结果或覆盖率因果解释。原模型选中轮次、得分、错误率和 MWPM 数值均不被改写。原文主指标是逻辑错误率；本报告附加共同 p、整数已见数和额外端点容差，仅用于检验该诊断假设是否能同时满足图上约束。

## 复跑

在 `research/quantum-paper-lab/directions/qec/` 下运行：

```sh
python3 -B scripts/yan_shared_coverage.py --output "replay/yan-shared-coverage/metrics.json"
python3 -B -m unittest discover -s tests -p test_yan_shared_coverage.py
```

脚本自动在 JSON 同目录写出 UTF-8、LF 换行的 `comparison.csv`。运行依赖只有 Python 3 标准库；JSON 输入为 `results/yan-coverage-20261217/counts.json`。分析代码、测试和报告分别见 `scripts/yan_shared_coverage.py`、`tests/test_yan_shared_coverage.py`、`YAN_SHARED_COVERAGE_COMPARISON.md`。
