# 图 1 复算协议

## 原文条件与结果选择

- 来源：Smith 与 Smolin，arXiv:quant-ph/0604107v2，第 3 页图 1。此前图 2 对照记录为 `SMITH_SMOLIN_COMPARISON.md`，外码长度补充为 `SMITH_OUTER_COMPARISON.md`。
- 实现检索：本地论文目录将作者代码标为未确认。检查了图 2 的 `smith_smolin.py` 与 `cat_capacity.py`；它们实现退极化信道综合征率，复用了其图 2 结果记录、二分阈值与全综合征约定，信道概率和速率公式不能直接套到图 1。未发现可直接复用的本地图 1 算法或作者源码；本脚本按图 1 独立错误模型用标准库实现。
- 图注内容： “Best Z-cat code rates for independent phase and amplitude errors with q_z/q_x=(p_z+p_y)/(p_x+p_y)=9 (and where p=p_x+p_y+p_z). The optimal m increases with p. m=33 gives the best threshold of ≈.295, compared to a hashing threshold less than .274. The rule of thumb m≈1/p_z gives an estimated m=36, not far from the optimum.” 横轴为 p，图例为 hashing rate 与 max over m≤33。
- 噪声模型：独立 X、Z 翻转率为 qx、qz；物理 Pauli 概率按原文映射 `px=qx(1-qz)`、`py=qx*qz`、`pz=qz(1-qx)`，故总误差 `p=qx+qz-qx*qz`。图注所写 `qz/qx=9` 和正文方向 `qx≫qz` 对应的反向 `qx/qz=9` 分别计算，未按吻合程度选条件。
- 编码与指标：长度 m 的 Z 型重复码纠正 X 错误；X 综合征全部保留，逻辑 Z 错误是物理 Z 奇偶。按 `[1-H(X_logical|all X syndromes)-H(Z_logical)]/m` 计算每物理位相干信息；绘图速率截在零。hashing 基线为 `1-H2(qx)-H2(qz)`，同样按零截断显示。
- 预算：m=1..33 全部整数，每个长度单独在总 p 的 `[0,0.30]` 区间二分 60 次求零点；hashing 独立二分。对原图全部 766 组坐标逐点计算每长度速率、逐点最大速率和 hashing 速率。没有训练、抽样、参数拟合或最优解初始化。
- 结果选择：每个 p 取 m=1..33 中最高的带符号速率；阈值由该逐点最大包络的零点给出。逐长度阈值单独报告，避免以单一长度的阈值替代逐点包络。

## 图像读取与判据

横轴七刻度坐标为 `[1248,1821,2395,2969,3542,4116,4690]`，对应 p=`[.24,.25,.26,.27,.28,.29,.30]`，以最小二乘拟合 p(x)。纵轴端点用 y=3315 对应 0、y=307 对应 0.1 标定。原线半宽 3 个纵坐标单位，等价速率半宽约 `9.9734e-5`。原路径的 766 个顶点都写入逐点 CSV；汇总时纠正了最初将横轴首末刻度视为边框的错误。另列七个刻度之间的 631 个点、图框 699 至 4865 内的 765 个点、含 x=4866 的全部 766 个点。

正式判据保留图注近似阈值 `.295±.0005`，以及 hashing 阈值严格 `<.274`。线宽用于判断逐点曲线位置，不替代阈值判据。另按物理映射给出的真实 `pz` 核对 `1/pz`；同时列出 `1/qz`，用来辨认图注中的 36 更接近哪种参数读法。小码长用枚举全部 X 错误字符串、按 syndrome 分组的独立计算核对解析公式。

## 运行

从 `research/quantum-paper-lab/directions/qec/` 执行：

```sh
python3 -B scripts/smith_rates.py --output replay/smith-rates/metrics.json
python3 -B -m unittest discover -s tests -p test_smith_rates.py
```

程序同时在输出 JSON 同目录写出 `comparison.csv`。原 EPS 的读数来自 `read_smith_rates.py` 和 `reference.csv` 完成；此脚本仅读取该 CSV，不改动原坐标或读图程序。
