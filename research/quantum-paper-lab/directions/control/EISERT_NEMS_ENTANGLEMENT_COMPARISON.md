# Eisert 等纳米机械振子阵列纠缠：非绝热开关与传播对照

**部分复现**　修正模序后，c=0.1 开链在 t≤6 的峰由 0.174695 降至数值零，延至 t=50 得 0.071377。双振子直接耦合峰 1.09861，超过 0.6，使用自然对数。

弹簧耦合是另一模型，峰 0.39419。缺图 3 的有限温度和品质因数。

## 原文和比较范围

[Towards Quantum Entanglement in Nanoelectromechanical Devices](https://arxiv.org/abs/quant-ph/0311113)，Physical Review Letters 93, 190402 (2004)，arXiv:quant-ph/0311113。哈密顿量与简正模方程、图 1–3。

原文目标包括图 1 N=8 周期/开链三档 c 的纠缠曲线，图 2 t'<1 无损与慢开关下降，双振子 c=0.4 对数负性 >0.6。

振子链协方差演化与部分转置。按所列参数和取点计算。无模型训练。对照条件和容差沿用[原协议](results/eisert-nems-entanglement-20261220/protocol.md)。

以 q₁,…,qₙ,p₁,…,pₙ 存储时，必须先选出 qᵢ,pᵢ,qⱼ,pⱼ，再用按振子分块的不变量。独立压缩态的对数负性应为零。

[本次图](results/eisert-nems-entanglement-20261220/comparison.png) · [逐项数据](results/eisert-nems-entanglement-20261220/comparison.csv) · [计算结果](results/eisert-nems-entanglement-20261220/metrics.json) · [运行记录](results/eisert-nems-entanglement-20261220/run.json)

## 复跑

在 `directions/control` 下使用 Python 3.11.15、NumPy 1.26.4, SciPy 1.12.0, Matplotlib 3.7.2。运行[脚本](scripts/eisert_nems_entanglement.py)及[测试](tests/test_eisert_nems_entanglement.py)。

~~~sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
out=$(mktemp -d)
.venv/bin/python -B scripts/eisert_nems_entanglement.py --output "$out/metrics.json" --plot
.venv/bin/python -B -m unittest discover -s tests -p test_eisert_nems_entanglement.py
~~~

2026-12-20 复核。保留[复核前报告](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/EISERT_NEMS_ENTANGLEMENT_COMPARISON.md)与[原始输出](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/results/eisert-nems-entanglement-20261220/metrics.json)用于追溯，旧结论已由本页更新。
