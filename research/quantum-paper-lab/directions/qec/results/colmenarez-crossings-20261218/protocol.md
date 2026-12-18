# Colmenarez 相邻码距曲线交点协议

## 原文、模型与比较范围

论文为 Colmenarez 等，*Unitary fault-tolerant encoding of Pauli states in surface codes*，npj Quantum Information 12, 159 (2026)，arXiv:2601.05113。预印本图 5 加态曲线与正式版补充材料 S4 第 4 页分开读数。作者表面码编码模型包含 CX 后双比特退极化、Pauli 加态制备翻转和理想末端读出；ME 为测量编码基线，UE/UEA 为幺正编码。主指标是逻辑错误概率。来源、作者程序检索及复用范围沿知识索引稳定 ID `arxiv:2601.05113` 和 [前作](../../COLMENAREZ_COMPARISON.md)、[码距对照](../../COLMENAREZ_DISTANCE_COMPARISON.md)、[版本对照](../../COLMENAREZ_MIRROR_COMPARISON.md)。作者电路来自既有 Zenodo v1 记录；本次仅读取固定结果，不重新运行作者程序。

本地固定基线为 `COLMENAREZ_EXACT` 两批合并计数：通常每条件 10,000,000 shots，高物理错误率点 2,000,000。预印本图 5 与正式版 S4 是两套原图基线，不能拼接。论文没有报告曲线交点指标或交点容差；本报告把交点作为本地描述性诊断，不称为论文指标或复现达标。

## 事前交点规则

比较每个布局、编码和相邻码距 `d→d+2`。横轴为物理错误率 p，纵轴为逻辑错误率 pL，均取对数。候选网格为原索引 0–14；每条曲线只有该码距在该索引有有限正值时才可用。只在相邻索引连续且两码距两端均有值的网格段上，按 log-log 线性折线求两曲线交点：相邻区间共享的同值点只计一次，整段重合单独报错，端点差异号时在 log(p) 上线性求根；不跨缺值、不跨非相邻索引、不外推。预印本、正式版和本地各自独立计算。

完整分母按 2 布局 × 3 编码 × 4 组相邻码距 = 24 条系列/版本报告；另报每条系列的有效共同网格点、连续区间数、缺值和无交点。有限交点数以系列为单位计数，多个交点仍逐个列出。零或非有限率不进入 log 曲线并作为缺值列出。

沿用既有单点容差 `T=3*sqrt(h²+q*(1-q)/N)+0.002*q`，q 为对应原图版本中心，h 为 plus 表原图半误差棒，N 为固定双批分母。交点两侧每个网格端点分别检查两码距本地率差的符号：只有本地差绝对值超过两端 T 之和，才把该端符号标记为容差稳健。它仅作既有容差下的符号敏感性诊断，不是交点允差，也不把读图误差当作显著性检验。index 13 非旋转 UE 的 d=9→11 单列：按原值与本地值分别检查能否形成/改变交点，并报告端点容差符号。

输入固定为 `results/colmenarez-exact-20261217/comparison.csv`、`results/colmenarez-mirror-20261215/s4.csv`、`results/colmenarez-plus-20261215/comparison.csv`。EXACT 只用固定网格错误数，不用旧残差触发的选择性追样；保留 360/362 的原逐点容差状态，不因交点分析改写。原图数值是读图近似值，作者未公开逐点原始计数与可确认作图预算。

## 复跑

在 `research/quantum-paper-lab/directions/qec/` 执行：

```sh
outdir="$(mktemp -d)"
python3 -B scripts/colmenarez_crossings.py --output "$outdir/metrics.json"
python3 -B -m unittest discover -s tests -p test_colmenarez_crossings.py
```

只需 Python 3 标准库。脚本把 JSON 和 LF 行尾 `comparison.csv` 写到指定输出同目录。归档目录为 `results/colmenarez-crossings-20261218/`。
