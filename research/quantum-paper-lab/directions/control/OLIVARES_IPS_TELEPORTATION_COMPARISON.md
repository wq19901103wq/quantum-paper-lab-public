# Olivares、Paris 与 Bonifacio 非结论性光子减除传态：平均保真度与阈值对照

**完整复现**　截断到 48 阶，式 (21) 与 (22) 误差不超过 3.6×10⁻¹⁵。图 4 全部曲线（τ_eff = 1、0.9、0.8、0.5 的保真度曲线与 TWB 虚线）与式 (22)/(23) 逐点一致（3 个设备单位 = 1 个线宽，EPS 中 “3 Lw”，约 1.5×10⁻³ F；曲线 a 的首点位于底边上，疑被绘图工具锚定（推断，作者未确认），偏差 0.0032 单列）。图 5 的阈值次序与数值通过（x_th 实线另从 arXiv 源 EPS 提取，六个探针点 τ_eff=0.55–0.95 与本地求根最大差 0.00073，含 x_th(0.9)：EPS 0.70857 对本地 0.708055）；缺失交点用空值表示；τ_eff = 0.5 始终低于 TWB。

## 原文和比较范围

[Teleportation improvement by inconclusive photon subtraction](https://arxiv.org/abs/quant-ph/0209140)，Physical Review A 67, 032314 (2003)，arXiv:quant-ph/0209140v2。式 (10)–(23)、图 4–5 与 arXiv 源包（fidelity.eps 按 SHA-256 校验）。

## 图 4 对照方法

图 4 是作者源包中的 fidelity.eps（Mathematica 经 PScript5 打印）。绘图区由裁剪矩形界定；四条 IPS 曲线是最长的折线，按末端保真度对应 τ_eff = 1 (a)、0.9 (b)、0.8 (c)、0.5 (d)；TWB 虚线被渲染为许多短折线。坐标校准取自刻度线：x 轴 21 个刻度跨 [0,1]（1513 设备单位/单位），y 轴刻度 F = 1、0.9、…、0.6（1962.5 单位/F）。判据：逐点 |F_论文 − F_式(22)(x, τ_eff)| ≤ 3 个设备单位（EPS 设置 “3 Lw”，即 1 个线宽；坐标整数量化 1 单位）；TWB 虚线逐点对式 (23) 同容差。虚线成员资格为距 TWB 线 ≤ 2 单位，并剔除整条位于顶部（F ≥ 0.994）或底部（|F−0.5| ≤ 0.002）带的坐标框与刻度碎片；曲线续段（下一段起点与末点重合）合并。

## 结果

| 曲线 | 点数 | x 范围 | 最大绝对差（F） | 判定 |
|---|---:|---|---:|---|
| τ_eff = 1 (a) | 33 | 0.003–1.0 | 0.003175（首点位于底边，其余 ≤0.0013） | 通过（锚点单列） |
| τ_eff = 0.9 (b) | 40 | 0–1.0 | 0.000525 | 通过 |
| τ_eff = 0.8 (c) | 47 | 0–1.0 | 0.000475 | 通过 |
| τ_eff = 0.5 (d) | 55（主段 50 + 续段 5） | 0–1.0 | 0.000459 | 通过 |
| TWB 虚线式 (23) | 140 点 | — | 0.000864 | 通过 |

曲线 (d) 在 x≈0.87 后以 5 点续段延伸至 x=1（初版漏提取续段，已修正）。式 (22) 在 τ_eff → 1 的极限行为与 Δ_{a,b} ∼ (1−τ_eff)/2 渐近均复算成立；式 (22) 与 Milburn 等的解析形式在 τ_eff=1 处的对应关系按论文文字采用，未逐式核对（论文称“reduces to the result of Milburn et al.”）。

## 复跑

在 `directions/control` 下使用 Python 3、NumPy、SciPy、Matplotlib。

~~~sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
python3 -B scripts/olivares_ips_teleportation.py --source <arXiv 源目录> --output results/olivares-ips-teleportation-20261220/metrics.json --plot
python3 -B -m unittest discover -s tests -p test_olivares_ips_teleportation.py
~~~

[本次图](results/olivares-ips-teleportation-20261220/comparison.png) · [逐项数据](results/olivares-ips-teleportation-20261220/comparison.csv) · [计算结果](results/olivares-ips-teleportation-20261220/metrics.json) · [运行记录](results/olivares-ips-teleportation-20261220/run.json) · [图 4 提取数据](results/olivares-ips-teleportation-20261220/fig4-eps.json)

## 整篇判定

**完整复现。** 式 (21)/(22)、图 4 全部曲线、图 5 阈值（本地求根 x_th(0.8)=0.566992、x_th(0.9)=0.708055；arXiv v2 图 5 EPS 读数 0.56772/0.70857，逐点一致）、τ_eff=0.5 始终低于 TWB、安全窗口 x_{2/3}<x<x_th 均得到实算支持。含推断设置：曲线 (a) 首点为绘图工具锚定坐标框角的产物（推断，作者未确认），按机制单列，不改判据。

2026-12-25 复核。保留[复核前报告](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/OLIVARES_IPS_TELEPORTATION_COMPARISON.md)用于追溯，图 4 为本次新增对照，旧结论已由本页更新。
