# Glancy 与 Knill 振子编码误差分析：$\sqrt{\pi}/6$ 阈值、无错概率与光子数对照

**完整复现**　图 6、7 的无错概率 0.9 和 0.99 分别对应 Δ=0.214371、0.148873，光子数 10.39168、22.06547，对原文 10.4、22.1 差 −0.00832、−0.03453。先解析积掉一个变量复核，两档概率误差均小于 10⁻⁹。

旧求和截断漏掉梳齿。原文第 4 页按无错概率指定光子数。若先把 Δ 舍入到 0.149 再代回，得到 22.02706，差 −0.07294，未过 ±0.05。此项作为提前舍入的敏感性对照。

## 原文和比较范围

[Error Analysis For Encoding A Qubit In An Oscillator](https://arxiv.org/abs/quant-ph/0510107)，Physical Review A 73, 012325 (2006)，arXiv:quant-ph/0510107。式 (1)–(25)、图 1–7。

原文目标包括 P_0->1 在 0.5 与 0.25 的数值，P_no_error=0.9/0.99 对应的 Delta=k 与光子数 10.4/22.1，式 (14)–(19) 纠错规则。

位移分布的二维积分、无错概率求根和交替纠错。按脚本所列种子和样本数计算，未按结果筛选。无模型训练。对照条件和容差沿用[原协议](results/glancy-knill-gkp-20261220/protocol.md)。

用原文式 (24) 的无错概率作自变量，计算图 7 的光子数。将梳齿求和从 −5…5 扩到 −12…12，动量二阶矩也按峰分段积分。短截断给出 22.02466，不能通过原精度。现用二维 Gauss–Legendre 积分求根，再将 v 积分写成 sinc 核独立核对。两档使用同一求根规则，Δ 在最后才按印数显示。式 (15)、(18) 检查交替校正，单次测量最多叠加三项严格小于 √π/6 的位移，故其和的模小于 √π/2。

[本次图](results/glancy-knill-gkp-20261220/comparison.png) · [逐项数据](results/glancy-knill-gkp-20261220/comparison.csv) · [计算结果](results/glancy-knill-gkp-20261220/metrics.json) · [运行记录](results/glancy-knill-gkp-20261220/run.json)

## 复跑

在 `directions/qec` 下使用 Python 3.11.15、NumPy 1.26.4, SciPy 1.12.0, Matplotlib 3.9.4。运行[脚本](scripts/glancy_knill_gkp.py)及[测试](tests/test_glancy_knill_gkp.py)。

~~~sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
out=$(mktemp -d)
.venv/bin/python -B scripts/glancy_knill_gkp.py --output "$out/metrics.json" --plot
.venv/bin/python -B -m unittest discover -s tests -p test_glancy_knill_gkp.py
~~~

2026-12-20 复核。保留[复核前报告](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/qec/GLANCY_KNILL_GKP_COMPARISON.md)与[原始输出](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/qec/results/glancy-knill-gkp-20261220/metrics.json)用于追溯，旧结论已由本页更新。
