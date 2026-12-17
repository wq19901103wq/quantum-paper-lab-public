# Boozer 等图 13d、14d 的光子延迟关联

**两档泵浦下，本地计算都给出零延迟处的凹谷，但在两幅图的 402 个取样点上均低于理论蓝线，差值均超过 0.05。** 旧对照用[正文第 16 页](https://arxiv.org/pdf/quant-ph/0309133v2#page=16)的 0.3 和 0.6 比较。按图注，a、b 是实验，c、d 才是仿真。图 14d 的理论蓝线在零点约为 0.882，比正文概述高 0.282。

![蓝线为原图 13d 与 14d 的理论读数，橙线为双模稳态条件演化，虚线标出无关联时的 1。](results/boozer-delay-20261217/comparison.png)

|面板和泵浦|蓝线零点|本次零点|本次减蓝线中点|本次减正文|整线平均绝对差|最大绝对差|
|---|---:|---:|---:|---:|---:|---:|
|[13d](https://arxiv.org/pdf/quant-ph/0309133v2#page=16)，0.17|0.278916 至 0.287553|0.161700|−0.121534|−0.138300|0.418973|0.617432|
|[14d](https://arxiv.org/pdf/quant-ph/0309133v2#page=17)，0.83|0.881853|0.240962|−0.640891|−0.359038|1.020780|1.480327|

[402 点的读数和差值](results/boozer-delay-20261217/comparison.csv) · [计算协议](results/boozer-delay-20261217/protocol.md) · [指标](results/boozer-delay-20261217/metrics.json) · [运行记录](results/boozer-delay-20261217/run.json)

## 从原图读数

用横轴两端的 ±1 μs 和零刻度分别标定两侧，每隔 10 ns 截取一次蓝色折线。用底轴与单位虚线定纵轴。图 13d 在零点的线段竖直，保留两端。图 14d 在同一刻度为水平段，原始纵坐标 4635.507812，底轴 4023.515625，单位线 4717.5，换算得 0.881853。图线有采样起伏。沿用正文一位小数的半末位 0.05 作读图诊断，不解释成统计误差。未把实验点混入计算。

## 两种计算和剩余条件

沿用[双模模型和作者代码检索](BOOZER_MODES_COMPARISON.md)，常相位 π/2，I₄=13。按式 (17) 在两个漏光通道上求和，归一化第一次探测后的条件态，再用主方程传播并计算总光子数。按图注以标准差 5 ns 的高斯核卷积。作者用量子跳跃法，本地用量子回归定理算同一给定模型的期望，未还原作者的随机计数和预算。没有训练或按图拟合。

把积分步长从 1 ns 减至 0.5 ns，最大变化为 1.42×10⁻⁸。零延迟值与前次独立积分相差不到 8×10⁻¹⁰。取腔内总光子数加 F=3 的基态及激发态占据数，相干项不改变此和，故稳态须满足 κ(nₐ+nᵦ)=(5/12)Pₑ₄−(1/4)Pₑ₃（γ 为单位）。两次残差均小于 6.2×10⁻¹⁴。磁场整体反号只交换两路偏振的稳态光子数，改变不了均值。原文给出的是赝磁场峰值，本地采用均匀场和零失谐。实际光移、各流形的相对磁移和失谐仍未确定。[图 13c、14c 的更长时延](BOOZER_LONG_COMPARISON.md)已另算，图 12e、f 的运动模型仍未完成。

## 复跑

在 control 目录使用 Python 3.11、NumPy 1.26.4、SciPy 1.12.0，绘图另用 Matplotlib 3.7.2。首条命令读取归档预测，第二条重算主方程。用 Poppler 26.06.0 的 pdftocairo 将 v2 PDF 的第 16、17 页分别导成 p16.svg、p17.svg 后，另加 `--extract 所在目录` 可核对图线读数。

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
python3 -B scripts/boozer_delay.py --output replay/boozer-delay/metrics.json
python3 -B scripts/boozer_delay.py --simulate --plot --output replay/boozer-delay-fresh/metrics.json
python3 -B -m unittest discover -s tests -p test_boozer_delay.py
```
