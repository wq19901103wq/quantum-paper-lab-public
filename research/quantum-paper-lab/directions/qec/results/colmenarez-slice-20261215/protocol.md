# 逻辑加态的分档复样和全网格复样

## 模型与原始材料

按[原文式 (1)–(3) 和图 5](https://arxiv.org/abs/2601.05113)，复用[作者电路与来源记录](../../THIRD_PARTY.md#表面码编码电路)、[既有加态仿真](../../COLMENAREZ_PLUS_COMPARISON.md)和[预印本源图读数](../colmenarez-plus-20261215/reference.csv)。作者 [Zenodo 18014961 v1](https://doi.org/10.5281/zenodo.18014961) 的 X 态电路保持原操作顺序，CX 后施加概率 p 的双比特退极化，制备零态与加态分别有 X 与 Z 错误，末端理想读出。测量编码 ME 测一轮稳定子。以 Z 基读数识别编码阶段测量。UE 和 UEA 分别为无辅助位和有辅助位的幺正编码。对未分解的检测器错误模型做最小权完美匹配。无训练或筛选。

## 两次定下的预算

1. 首先在上次两点超差所在的第 5 档（从零计数）做完整切片。物理错误率 p≈0.00517947，旋转与非旋转布局各含三方案和五个奇数码距 3 至 11。30 组各 500 万次，共 1.5 亿次。在全部 450 个电路键排序后，以从零开始的全局序号 n 确定种子 20261217000+n，随后才筛选该档。旧种子为 20261215000+n。
2. 首档结果出来后，追加剩余 420 组。预算和种子沿用上述规则，p 从 0.001 到 0.1 对数等距 15 档，前 8 档每组 500 万次，其余每组 100 万次。读取第一步的同一份 30 组计数，再独立抽取 12.6 亿次。全网格新增 14.1 亿次，每批 10 万，4 个进程。

主指标是逻辑翻转预测错误数除以全部试次。按原图中心 q、概率空间误差棒半长 h 和本地次数 N，容差 T=3√(h²+q(1−q)/N)+0.002q。绝对差大于 T 才记为超差。新旧分开比较。合并时先加总计数和试次，再按双倍 N 重算 T。Wilson 区间另列。原文未明确误差棒统计含义，不作显著性检验。没有图上读数的行留空，不计入通过数。

## 复算

在 qec 目录用 Python 3.11 标准库分析。绘图另需 Matplotlib。

```sh
python3 -B scripts/colmenarez_slice.py --output replay/slice/metrics.json
python3 -B scripts/colmenarez_slice.py --full --output replay/slice/full/metrics.json
python3 -B scripts/plot_qec_comparison.py surface replay/slice/full/comparison.csv replay/slice/full/comparison.png
python3 -B -m unittest discover -s tests -p test_colmenarez_slice.py
```

重新采样需 NumPy 1.26.4、Stim 1.16.0 和 PyMatching 2.4.0。把原包放在 .upstream/zenodo-18014961/surface_code_encodings.zip，SHA-256 为 c9f3d465ee495d51e403725b28a0dcfb68d2a085a57734a0dfd2b657c5a7bd25。以下命令使用新目录，已有 sampled.json 时拒绝覆盖。

```sh
python3 -B scripts/colmenarez_slice.py --sample --workers 4 --output replay/new/metrics.json
python3 -B scripts/colmenarez_slice.py --sample --full --workers 4 --reuse replay/new/sampled.json --output replay/new/full/metrics.json
```
