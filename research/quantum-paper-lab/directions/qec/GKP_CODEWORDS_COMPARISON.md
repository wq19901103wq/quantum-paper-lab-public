# Gottesman–Kitaev–Preskill 振子量子比特编码：有限压缩码字与纠错子空间对照

**完整复现**　Δ=0.5、0.25 的误码率为 1.21915% 和 5.35165×10⁻⁷，符合约 1% 和低于 10⁻⁶。图 2 恢复奇偶两族峰，九个峰与高斯包络最大差 3.94×10⁻⁶。九个错误子空间正交。

图 2 为分布和包络对照。式 (39) 是量级估计，Δ=0.25 的二阶矩光子数 7.51492，估算 16，二者不可当成恒等式。

## 原文和比较范围

[Encoding a qubit in an oscillator](https://arxiv.org/abs/quant-ph/0008040)，Physical Review A 64, 012310 (2001)，arXiv:quant-ph/0008040。式 (8)–(43)、图 1、图 2。

原文目标包括图 2 概率分布，Delta=0.5 约 1% 与 Delta=0.25 小于 1e-6 的错误率，式 (38) 渐近上界，d=18 九错误子空间正交性。

有限压缩梳状码字的分峰积分、Wigner 边缘与 18 维移位码。按所列参数和取点计算。无模型训练。对照条件和容差沿用[原协议](results/gkp-codewords-20261220/protocol.md)。

按式 (31) 为偶数与奇数格点分别构造高斯梳，使用平移高斯的重叠矩阵分别归一化，再按图注求叠加概率。图 2 横轴有刻度，纵轴未给数值，故比较峰间距 √π、奇偶峰是否齐全及包络，不声称读取了纵轴原始值。式 (28) 用相邻的 s 和 s+1 消去半格点。光子数由位置二阶矩与波函数导数平方积分求出。

[本次图](results/gkp-codewords-20261220/comparison.png) · [逐项数据](results/gkp-codewords-20261220/comparison.csv) · [计算结果](results/gkp-codewords-20261220/metrics.json) · [运行记录](results/gkp-codewords-20261220/run.json)

## 复跑

在 `directions/qec` 下使用 Python 3.11.15、NumPy 1.26.4, SciPy 1.12.0, Matplotlib 3.9.4。运行[脚本](scripts/gkp_codewords.py)及[测试](tests/test_gkp_codewords.py)。

~~~sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
out=$(mktemp -d)
.venv/bin/python -B scripts/gkp_codewords.py --output "$out/metrics.json" --plot
.venv/bin/python -B -m unittest discover -s tests -p test_gkp_codewords.py
~~~

2026-12-20 复核。保留[复核前报告](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/qec/GKP_CODEWORDS_COMPARISON.md)与[原始输出](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/qec/results/gkp-codewords-20261220/metrics.json)用于追溯，旧结论已由本页更新。
