# Colmenarez 随物理错误率的逻辑错误斜率协议

## 来源与固定范围

论文 Colmenarez 等，*Unitary fault-tolerant encoding of Pauli states in surface codes*，npj Quantum Information 12, 159 (2026)，arXiv:2601.05113。加态读数取自正式版补充材料 S4 第 4 页和预印本图 5，正式版正文图 5 的零态不混入。原文模型为表面码编码电路：CX 后双比特退极化、Pauli 加态制备翻转、理想末端读出；ME 是测量编码基线，UE/UEA 是幺正编码方案。主指标为逻辑错误率。原文及作者程序/可复用实现检索沿稳定 ID `arxiv:2601.05113`、[前作](../../COLMENAREZ_COMPARISON.md)、[交点分析](../../COLMENAREZ_CROSSINGS_COMPARISON.md)与既有作者 Zenodo v1 来源记录；本次只分析既有曲线和计数，不重跑作者电路。

本地固定参照为 `COLMENAREZ_EXACT` 双批全部计数，通常累计 10,000,000 shots，高 p 点累计 2,000,000；对应单批 5,000,000/1,000,000。原图逐点预算未确认。原图两版本各自独立作为图示参照。查阅可用原文与本地记录，未找到作者明确写出低噪幂次 `(d+1)/2` 的原句及适用区间，因此仅将其作为本地诊断参照，不称论文定量结论。作者程序沿 Zenodo v1 与前作记录；不另行下载或联网。

## 事前指标、缺值及容差

在每个版本、布局和编码方案内，按 d 比较相邻索引 i、i+1 的 `log(pL)` 对 `log(p)` 割线斜率；按两个端点各自真实 p 计算，不把斜率沿码距拟合。对比参照 `(d+1)/2`，报告有序差值、绝对偏差及最大偏差位置。若 `pL>0` 且有限，端点可用于斜率；零计数/零率、缺读及非有限值保留为不可计算记录，不以伪计数替代。只配对相邻索引，不跨缺口连接，不挑选或追加样本。

完整系列分母为每版本 2 布局×3 方案×5 个固定码距，每条有 14 个相邻物理错误率区间。初稿误用了相邻码距的四个起点，复核时已补回 d=11；逐版本汇总完整配对数、斜率方向、最低 p 端可计算相邻对和最大绝对偏差（含原值、位置）。低噪端固定为各系列最小两个有效 p 的相邻索引对。论文未报告该斜率指标、斜率容差或逐点原始整数；故容差不用于重判既有原图/本地比较结论，仅报斜率与幂次差值。读图误差和本地 Monte Carlo 波动均限制解释。

输入固定为 `results/colmenarez-plus-20261215/comparison.csv`、`results/colmenarez-mirror-20261215/s4.csv`、`results/colmenarez-exact-20261217/comparison.csv`。原图列为前两份文件中的读图值；本地值从固定双批错误数/shot 数重算。

## 复跑

在 `research/quantum-paper-lab/directions/qec/` 执行：

```sh
outdir="$(mktemp -d)"
python3 -B scripts/colmenarez_p_slopes.py --output "$outdir/metrics.json"
python3 -B -m unittest discover -s tests -p test_colmenarez_p_slopes.py
```

仅用 Python 标准库。脚本在 JSON 同目录生成 LF 行尾 `comparison.csv`。结果归档到 `results/colmenarez-p-slopes-20261218/`。
