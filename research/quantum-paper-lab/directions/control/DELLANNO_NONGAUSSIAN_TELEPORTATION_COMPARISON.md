# Dell'Anno 等连续变量非高斯资源传态：特征函数保真度与最优 Bell 参数对照

**部分复现**　已比较四种输入和四种资源。低压缩区单光子输入的相对增益最高 53.71%，超过原文 50%。

缺图 9–11 的纠缠熵、非高斯度和压缩真空重叠，不能从保真度排序推断三者。

## 原文和比较范围

[Continuous variable quantum teleportation with non-Gaussian resources](https://arxiv.org/abs/0706.3701)，Physical Review A 76, 022301 (2007)，arXiv:0706.3701v1。式 (1)–(27)、图 3–8。

原文目标包括图 3–5 不同输入下四类资源保真度，式 (25)/(26) 最优 delta，图 8 低压缩区相对提升超过 50%。 图 9–11 资源性质。

非高斯资源特征函数积分与角度优化。按所列参数和取点计算。无模型训练。对照条件和容差沿用[原协议](results/dellanno-nongaussian-teleportation-20261220/protocol.md)。

[本次图](results/dellanno-nongaussian-teleportation-20261220/comparison.png) · [逐项数据](results/dellanno-nongaussian-teleportation-20261220/comparison.csv) · [计算结果](results/dellanno-nongaussian-teleportation-20261220/metrics.json) · [运行记录](results/dellanno-nongaussian-teleportation-20261220/run.json)

## 复跑

在 `directions/control` 下使用 Python 3.11.15、NumPy 1.26.4, SciPy 1.12.0, Matplotlib 3.7.2。运行[脚本](scripts/dellanno_nongaussian_teleportation.py)及[测试](tests/test_dellanno_nongaussian_teleportation.py)。

~~~sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
out=$(mktemp -d)
.venv/bin/python -B scripts/dellanno_nongaussian_teleportation.py --output "$out/metrics.json" --plot
.venv/bin/python -B -m unittest discover -s tests -p test_dellanno_nongaussian_teleportation.py
~~~

2026-12-20 复核。保留[复核前报告](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/DELLANNO_NONGAUSSIAN_TELEPORTATION_COMPARISON.md)与[原始输出](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/results/dellanno-nongaussian-teleportation-20261220/metrics.json)用于追溯，旧结论已由本页更新。
