# Christandl 等自旋网络完美传态：均匀链、超立方体与工程化耦合对照

**完整复现**　普通超立方体、三顶点路径的笛卡尔积和工程链均达到单位传输概率。路径积直接演化与解析值最大差 6.67×10⁻¹⁶。

均匀链有限时间扫描只检验选定时窗。任意时刻能否完美传输沿用原文谱条件，未由采样推断。

## 原文和比较范围

[Perfect state transfer in quantum spin networks](https://arxiv.org/abs/quant-ph/0309131)，Physical Review Letters 92, 187902 (2004)，arXiv:quant-ph/0309131v2。式 (eq:eigstates)–(eq:transferamplitude)、式 (eq:heisenberg2)、图 1。

原文目标包括均匀链仅 N=2,3 完美传态；超立方体在 t=pi/2 与 t=pi/sqrt(2) 完美传态且距离 2log3 N；工程化链 F(t)=[-i sin(lambda t/2)]^(N-1)。

单激发邻接矩阵演化与解析传输幅度。按所列参数和取点计算。无模型训练。对照条件和容差沿用[原协议](results/christandl-perfect-transfer-20261219/protocol.md)。

对三顶点路径的 d 重积，直接构造 3ᵈ 个节点的邻接矩阵，在 π/√2 演化后读取对角两端的转移概率，再和解析乘积比较。工程化链另用耦合与谱检验。

[本次图](results/christandl-perfect-transfer-20261219/comparison.png) · [逐项数据](results/christandl-perfect-transfer-20261219/comparison.csv) · [计算结果](results/christandl-perfect-transfer-20261219/metrics.json) · [运行记录](results/christandl-perfect-transfer-20261219/run.json)

## 复跑

在 `directions/control` 下使用 Python 3.11.15、NumPy 1.26.4, SciPy 1.12.0, Matplotlib 3.7.2。运行[脚本](scripts/christandl_perfect_transfer.py)及[测试](tests/test_christandl_perfect_transfer.py)。

~~~sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
out=$(mktemp -d)
.venv/bin/python -B scripts/christandl_perfect_transfer.py --output "$out/metrics.json" --plot
.venv/bin/python -B -m unittest discover -s tests -p test_christandl_perfect_transfer.py
~~~

2026-12-20 复核。保留[复核前报告](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/CHRISTANDL_PERFECT_TRANSFER_COMPARISON.md)与[原始输出](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/results/christandl-perfect-transfer-20261219/metrics.json)用于追溯，旧结论已由本页更新。
