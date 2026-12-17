# Yan 图 3a Large MLP：共同覆盖率反演协议

范围仅为 arXiv:2605.12046v1 / 出版版 *Rethink the Role of Neural Decoders in Quantum Error Correction* 图 3a 中码距 3、5 的 Large MLP。图读数沿用[码距 3 协议](../yan-mlp-large-d3-100k-20261217/protocol.md)和[码距 5 协议](../yan-mlp-large-d5-100k-20261217/protocol.md)：原图均值分别 1.676666208%、7.516685788%，同批 MWPM 为 1.659999742%、1.369997672%；三模型 MLP 极值范围分别 [1.662000490,1.703985187]% 和 [7.251970106,7.804150525]%。均值/MWPM 容差完全沿用两协议，分别 0.246773385/0.245548710 pp 与 0.583204546/0.235671849 pp，不因本次结果调整。

物理模型和网络沿用表 4：Stim memory-Z 旋转表面码，d=3 或 5、轮数等于码距，各噪声位置 p=0.005；Large MLP 为 1024 隐藏宽度、6 残差块、LayerNorm、GELU、dropout 0.1，训练 100,000 条。三次初始化 17/29/43 按既有验证集准确率规则选轮（记录中的最优 epoch 不变）。本分析固定分组内实测 MLP 与 MWPM 错误率，只反演 selection 训练已见/未见比例 p，不训练、不改模型、不重新选模。完整输入向量重复按见过一次即“已见”，与既有归档定义一致。

主约束是同一个 p 同时使三模型均值与匹配 MWPM 落入原图读数±既有容差；将三个种子各自均值的最小值/最大值另作独立范围约束。各码距内的共同可行区间为各约束区间交集，报告连续区间与在 N=50,000 上可实现的整数已见样本数。最小样本数变动是实测已见数到最近可行整数区间的距离及方向。若约束不相交，明确报告无解，不外推解释。

选模集是唯一用于反演的集合。独立测试集分列：沿同一 p 线性混合其已见/未见实测组错误率，给出模型与 MWPM 的投影范围；它不参加拟合。单种子分组计数取自归档 counts.json 中按初始化拆开的实际计数，而非合成逐样本记录；输入为原批归档的 counts.json、模型原始指标及图读数/容差。作者原始分组和随机种子未公开。作者仓库 aeca633b4c30022193dfe1b18a41e860d3496b87、模型结构与训练实现检索沿用既有[复现对照](../../YAN_COVERAGE_COMPARISON.md)和两份训练协议；覆盖率反演是事后解释，不是论文结果，也不能替代原条件重训。

运行（在本 qec 目录）：

```sh
python3 -B scripts/yan_coverage_shift.py --output results/yan-coverage-shift-20261218/metrics.json
python3 -B -m unittest discover -s tests -p test_yan_coverage_shift.py
```
