# Fujii 与 Nakajima 图 8 误差棒与均值偏差协议

## 来源、检索与可复用实现

目标为 Keisuke Fujii、Kohei Nakajima, “Harnessing Disordered-Ensemble Quantum Dynamics for Machine Learning,” arXiv:1602.08159v2 图 8（PDF 第 11 页，https://arxiv.org/pdf/1602.08159v2#page=11），知识索引稳定 ID `arxiv:1602.08159`。既有检索记录见 `FUJII_RESERVOIR_COMPARISON.md`；没有找到作者生成图 8 的程序或逐实例数据。复用项目独立模型实现 `scripts/fujii_size.py`、原图读数 `scripts/read_fujii_size.py` 和归档 `results/fujii-size-20261215/{trials.json,reference.csv}`；沿用范围是 20 系统容量与图中读数，差异是本次只重算误差棒/均值偏差统计，不运行新的模拟。已知对照见 `FUJII_SIZE_COMPARISON.md` 和 `results/fujii-spread-20261218/metrics.json`。

## 原文条件与判据

模型为全连接横场 Ising 自旋储备池：每对自旋 XX 耦合独立均匀分布于 [−0.5,0.5]，横场 h/Δ=0.5；每步重置首自旋并输入等概率随机位，间隔 τ 分 V 段，在段末读出全部自旋的 (1+Z)/2。N=2…7，τΔ=1,2,4,8,16,32,64,128，V=1,2,5,10,25,50，每格 20 个随机系统，不择优。洗出/训练/测试为 1000/3000/1000 步，带截距最小二乘截断 10⁻¹⁵。STM 预测过去 d 步输入；PC 预测包含当步的连续异或。容量为 d=0…500 的测试相关系数平方减去 d=500 背景后求和，保留负值。没有另需训练的基线；图中 PC 的 2(N−2) 是参照线。

原图均值点和向上误差棒长度来自 `reference.csv`，原统计口径按 SD 处理。逐格均值差为本地均值减原图均值。原点判定为 `|均值差| ≤ 3√((本地棒长²+原图棒长²)/20)+余量`，STM 余量 0.02、PC 余量 0.005；整线要求六个 N 点均可读且均过点判定，且均值 RMSE ≤ STM 1.25 或 PC 0.50。只以显式 SEM 假设把原图棒长解释为 20 系统 SEM，并在该分支将本地 SD 除以 √20；此时均值容差为 3√(本地样本方差/20+原图棒长²)+余量。SD 主判据不变。两种解释均重新计算点数和整线判定，不把误差棒差异说成作者采用了其他口径。

## 预先约定的比较与限制

误差棒逐格差定义为本地棒长减原图棒长，报告 STM/PC 的 RMSE、MAE 和有符号平均差。均值容差外的整线 RMSE 条件在两读法下不变，因为沿用同一均值和同一原始曲线规则；缺少原图标记的点不插补，且所在曲线不能通过。原文没有声明 SD/SEM 误差棒 RMSE 或 MAE 的数值容差，因此报告偏差而不另造通过标准。已知基线是 `FUJII_SIZE_COMPARISON.md` 的均值点通过 STM 265/288、PC 24/260，以及整线 STM 29/48、PC 0/48；新统计从原始归档独立重算，不把上次汇总当作输入。

适用范围限于现存 20 个系统结果和图像可读的 548/576 个格。读图误差和随机系统集合差异无法与口径差异分离；SEM 情景是诊断假设。整项仍为部分复现，不代表论文整篇完成。已确认的常见失误是把 `SD/√20` 仅用于本地棒长，却仍拿它直接与原图 SD 比较；本协议把这项混合口径清楚标为假设，并额外保留纯 SD 口径及均值整线不变条件。

## 输入文件与复跑

输入文件：`results/fujii-size-20261215/trials.json`、`results/fujii-size-20261215/reference.csv`。相关复用代码：`scripts/fujii_size.py`、`scripts/read_fujii_size.py`；既有比较文档：`FUJII_SIZE_COMPARISON.md`、`FUJII_SPREAD_COMPARISON.md`。

在 `research/quantum-paper-lab/directions/control/` 执行：

```sh
python3 -B scripts/fujii_error_bars.py --output results/fujii-error-bars-20261218/metrics.json
python3 -B -m unittest discover -s tests -p test_fujii_error_bars.py
```

首条命令同时生成 576 行 `comparison.csv`，使用 LF 行尾；只依赖 Python 标准库，不联网、不重新模拟。
