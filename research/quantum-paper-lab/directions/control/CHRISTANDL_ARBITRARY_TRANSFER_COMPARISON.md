# Christandl 等任意态完美传态：两链超立方体、经典 hitting time 与工程化链对照

**完整复现**　量子传输时间 π/√2，概率与 1 相差小于 10⁻¹¹。d=2、3、4 的经典精确值 18、55.285714、155.657143，与缩并链差小于 10⁻⁹。

式 (52) 是渐近估计，相应值 14、40、114，差 4、15.285714、41.657143。均匀链限制沿用原文谱论证，有限分母逼近仅作示例。

## 原文和比较范围

[Perfect Transfer of Arbitrary States in Quantum Spin Networks](https://arxiv.org/abs/quant-ph/0411020)，Physical Review A 71, 032312 (2005)，arXiv:quant-ph/0411020v2。式 (21)、(27)、(33)、(52)–(60)。

原文目标包括两链超立方体通信距离 2log3 N 与指数时间分离、均匀链 N>=4 无理性、工程化链 J_i=sqrt(i(N_C-i))。

路径积量子演化、经典到达时间和工程链。按所列参数和取点计算。无模型训练。对照条件和容差沿用[原协议](results/christandl-arbitrary-transfer-20261220/protocol.md)。

量子部分用完整邻接矩阵演化。经典部分分别求吸收链基本矩阵和按占据数缩并的线性方程。均匀链取 θ=π/(N+1)。若 cos(2θ)/cos(θ) 有理，则 2cos(θ) 满足至多二次的有理系数方程。N≥6 时实分圆域次数 φ(2N+2)/2 至少为 3。N=4、5 可直接代入根式排除有理比值。

[本次图](results/christandl-arbitrary-transfer-20261220/comparison.png) · [逐项数据](results/christandl-arbitrary-transfer-20261220/comparison.csv) · [计算结果](results/christandl-arbitrary-transfer-20261220/metrics.json) · [运行记录](results/christandl-arbitrary-transfer-20261220/run.json)

## 复跑

在 `directions/control` 下使用 Python 3.11.15、NumPy 1.26.4, SciPy 1.12.0, Matplotlib 3.7.2。运行[脚本](scripts/christandl_arbitrary_transfer.py)及[测试](tests/test_christandl_arbitrary_transfer.py)。

~~~sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
out=$(mktemp -d)
.venv/bin/python -B scripts/christandl_arbitrary_transfer.py --output "$out/metrics.json" --plot
.venv/bin/python -B -m unittest discover -s tests -p test_christandl_arbitrary_transfer.py
~~~

2026-12-20 复核。保留[复核前报告](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/CHRISTANDL_ARBITRARY_TRANSFER_COMPARISON.md)与[原始输出](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/results/christandl-arbitrary-transfer-20261220/metrics.json)用于追溯，旧结论已由本页更新。
