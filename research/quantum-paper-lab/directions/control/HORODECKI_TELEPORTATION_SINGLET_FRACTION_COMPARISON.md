# Horodecki、Horodecki 与 Horodecki：一般传态信道、单态份额与准蒸馏

**完整复现**　同向信道与 (Fd+1)/(d+1) 最大差 2.22×10⁻¹⁶；式 (29)–(30) 另在 8 组 Bell 对角信道上验证（旋转到最大 Bell 系数后最大差 6×10⁻⁴，Haar 采样）。加入混态准蒸馏，n=16 时单态份额 0.997403，成功率 0.002350。

第 VI–VII 节（2026-12-25 补齐）：d=3 准蒸馏态 σ_F 按原文滤波闭式 F/(F+(1−F)/n²)→1、p→0 精确成立（原文中间表达式系数有一处不一致，极限结论相同，按直算归档）；同一滤波使阈值态 ρ_F 的 F→0；多种子局域滤波优化（含配对近奇异初值，可达构造性 2/3 极限）下 ρ_F（F=0.3/0.6/0.9）与满秩各向同性态搜索最佳值 0.667/0.667/0.900、0.6444，全部严格 <0.99；为可达份额下界 F_best≤S，结合原文阈值定理 F_best≤S≤C<1（搜索不独立证明 S<1）。式 (29)–(30) 另在 8 组 Bell 对角信道上验证（可分态取确定性 LQCC 最优 max(1/2, p_max) 与经典策略分支），式 (2)–(9) 的 U⊗U* twirl 不变性已数值验证。

## 原文和比较范围

[General teleportation channel, singlet fraction, and quasidistillation](https://arxiv.org/abs/quant-ph/9807091)，Physical Review A 60, 1888 (1999)，arXiv:quant-ph/9807091v2。式 (2)–(9)、(29)–(32)，第 IV–VII 节。

原文目标包括式 (2)–(9)、(29)–(32)，第 IV–VII 节。

同向信道、滤波与混态准蒸馏。按脚本所列种子和样本数计算，未按结果筛选。无模型训练。对照条件和容差沿用[原协议](results/horodecki-teleportation-singlet-fraction-20261220/protocol.md)。

[本次图](results/horodecki-teleportation-singlet-fraction-20261220/comparison.png) · [逐项数据](results/horodecki-teleportation-singlet-fraction-20261220/comparison.csv) · [计算结果](results/horodecki-teleportation-singlet-fraction-20261220/metrics.json) · [运行记录](results/horodecki-teleportation-singlet-fraction-20261220/run.json)

## 复跑

在 `directions/control` 下使用 Python 3.11.15、NumPy 1.26.4, SciPy 1.12.0, Matplotlib 3.7.2。运行[脚本](scripts/horodecki_teleportation_singlet_fraction.py)及[测试](tests/test_horodecki_teleportation_singlet_fraction.py)。

~~~sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
out=$(mktemp -d)
.venv/bin/python -B scripts/horodecki_teleportation_singlet_fraction.py --output "$out/metrics.json" --plot
.venv/bin/python -B -m unittest discover -s tests -p test_horodecki_teleportation_singlet_fraction.py
~~~

2026-12-20 复核。保留[复核前报告](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/HORODECKI_TELEPORTATION_SINGLET_FRACTION_COMPARISON.md)与[原始输出](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/results/horodecki-teleportation-singlet-fraction-20261220/metrics.json)用于追溯，旧结论已由本页更新。
