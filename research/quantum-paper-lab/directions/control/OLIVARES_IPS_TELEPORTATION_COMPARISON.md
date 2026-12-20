# Olivares、Paris 与 Bonifacio 非结论性光子减除传态：平均保真度与阈值对照

**部分复现**　截断到 48 阶，式 (21) 与 (22) 误差不超过 3.6×10⁻¹⁵。图 5 的阈值次序通过，缺失交点用空值表示。

图 4 仍缺原曲线的逐点比较。

## 原文和比较范围

[Teleportation improvement by inconclusive photon subtraction](https://arxiv.org/abs/quant-ph/0209140)，Physical Review A 67, 032314 (2003)，arXiv:quant-ph/0209140v2。式 (10)–(23)、图 4–5。

原文目标包括图 4 保真度曲线、图 5 改进阈值 x_th 与 x_{2/3}<x<x_th 安全窗口，tau_eff=0.5 时始终低于 TWB。

IPS 光子数级数、闭式和阈值。按所列参数和取点计算。无模型训练。对照条件和容差沿用[原协议](results/olivares-ips-teleportation-20261220/protocol.md)。

[本次图](results/olivares-ips-teleportation-20261220/comparison.png) · [逐项数据](results/olivares-ips-teleportation-20261220/comparison.csv) · [计算结果](results/olivares-ips-teleportation-20261220/metrics.json) · [运行记录](results/olivares-ips-teleportation-20261220/run.json)

## 复跑

在 `directions/control` 下使用 Python 3.11.15、NumPy 1.26.4, SciPy 1.12.0, Matplotlib 3.7.2。运行[脚本](scripts/olivares_ips_teleportation.py)及[测试](tests/test_olivares_ips_teleportation.py)。

~~~sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
out=$(mktemp -d)
.venv/bin/python -B scripts/olivares_ips_teleportation.py --output "$out/metrics.json" --plot
.venv/bin/python -B -m unittest discover -s tests -p test_olivares_ips_teleportation.py
~~~

2026-12-20 复核。保留[复核前报告](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/OLIVARES_IPS_TELEPORTATION_COMPARISON.md)与[原始输出](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/results/olivares-ips-teleportation-20261220/metrics.json)用于追溯，旧结论已由本页更新。
