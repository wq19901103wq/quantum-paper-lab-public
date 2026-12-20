# Murao、Plenio、Popescu、Vedral 与 Knight：多粒子纠缠纯化协议

**部分复现**　表 I 的 B 列全部符合。A 列 N=6 为 0.192591 对 0.20，差 −0.007409，未过两位有效数字。图 2 直接和间接路线最大差分别为 0.0000278、0.011920。

间接路线超过 0.01。保留未收敛零产率，按轮累乘成功概率。纯态的 N−1 是资源计数。

## 原文和比较范围

[Multi-Particle Entanglement Purification Protocols](https://arxiv.org/abs/quant-ph/9712045)，Physical Review Letters 80, 4079 (1998)，arXiv:quant-ph/9712045v1。式 (1)–(3)、图 1–2、表 I。

原文目标包括表 I 直接 P1+P2 与两体路线保真度下限、配对态递推、P2 单独纯化阈值、纯态效率比与图 2 归一化效率。

P1、P2 投影、Werner 约化与两体路线产率。按所列参数和取点计算。无模型训练。对照条件和容差沿用[原协议](results/murao-multiparticle-purification-20261220/protocol.md)。

[图 2 参考值](results/murao-multiparticle-purification-20261220/fig2_reference.csv)取自原文 PDF 第 4 页，两条曲线各 20 个标记。转成矢量坐标后横轴 0.4…0.9 映射 964.678329…2607.799，纵轴 0…0.8 映射 4149.973124…3151.75915。中空圆由右缘减去半径 18.99 取中心。计算时用约化 Werner 态进入两体纯化，每轮消耗和条件成功率分别累计。

[本次图](results/murao-multiparticle-purification-20261220/comparison.png) · [逐项数据](results/murao-multiparticle-purification-20261220/comparison.csv) · [计算结果](results/murao-multiparticle-purification-20261220/metrics.json) · [运行记录](results/murao-multiparticle-purification-20261220/run.json)

## 复跑

在 `directions/control` 下使用 Python 3.11.15、NumPy 1.26.4, SciPy 1.12.0, Matplotlib 3.7.2。运行[脚本](scripts/murao_multiparticle_purification.py)及[测试](tests/test_murao_multiparticle_purification.py)。

~~~sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
out=$(mktemp -d)
.venv/bin/python -B scripts/murao_multiparticle_purification.py --output "$out/metrics.json" --plot
.venv/bin/python -B -m unittest discover -s tests -p test_murao_multiparticle_purification.py
~~~

2026-12-20 复核。保留[复核前报告](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/MURAO_MULTIPARTICLE_PURIFICATION_COMPARISON.md)与[原始输出](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/results/murao-multiparticle-purification-20261220/metrics.json)用于追溯，旧结论已由本页更新。
