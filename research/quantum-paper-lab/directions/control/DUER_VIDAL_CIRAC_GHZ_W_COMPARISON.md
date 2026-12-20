# Dür、Vidal 与 Cirac 三比特不等价纠缠：GHZ/W 分类与抗粒子丢失对照

**完整复现**　实际施加局域矩阵后最大误差 2.49×10⁻¹⁶。GHZ 和 W 三缠结分别为 1、0。W 约化并发度 2/3，平均平方 4/9，N=3 至 7 符合 2/N。

比较时去除归一化和整体相位，数值例只检验所选轨道及不变量。

## 原文和比较范围

[Three qubits can be entangled in two inequivalent ways](https://arxiv.org/abs/quant-ph/0005115)，Physical Review A 62, 062314 (2000)，arXiv:quant-ph/0005115v1。式 (1)–(3)、(15)、(26)、(34)–(45)。

原文目标包括三比特 GHZ/W 两类不等价纠缠、W 态最大残余双体纠缠与 W_N 标度。

三比特局域可逆变换、三缠结与约化态。按脚本所列种子和样本数计算，未按结果筛选。无模型训练。对照条件和容差沿用[原协议](results/duer-vidal-cirac-ghz-w-20261220/protocol.md)。

把三个局域可逆矩阵作用到振幅张量，比较变换后归一化的态，再从各双比特约化矩阵独立求并发度。只比较两类标准态不会检验转换步骤。

[本次图](results/duer-vidal-cirac-ghz-w-20261220/comparison.png) · [逐项数据](results/duer-vidal-cirac-ghz-w-20261220/comparison.csv) · [计算结果](results/duer-vidal-cirac-ghz-w-20261220/metrics.json) · [运行记录](results/duer-vidal-cirac-ghz-w-20261220/run.json)

## 复跑

在 `directions/control` 下使用 Python 3.11.15、NumPy 1.26.4, SciPy 1.12.0, Matplotlib 3.7.2。运行[脚本](scripts/duer_vidal_cirac_ghz_w.py)及[测试](tests/test_duer_vidal_cirac_ghz_w.py)。

~~~sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
out=$(mktemp -d)
.venv/bin/python -B scripts/duer_vidal_cirac_ghz_w.py --output "$out/metrics.json" --plot
.venv/bin/python -B -m unittest discover -s tests -p test_duer_vidal_cirac_ghz_w.py
~~~

2026-12-20 复核。保留[复核前报告](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/DUER_VIDAL_CIRAC_GHZ_W_COMPARISON.md)与[原始输出](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/results/duer-vidal-cirac-ghz-w-20261220/metrics.json)用于追溯，旧结论已由本页更新。
