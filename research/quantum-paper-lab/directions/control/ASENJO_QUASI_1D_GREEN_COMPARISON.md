# Asenjo-Garcia、Hood、Chang 与 Kimble：准一维纳米结构原子-光相互作用

**部分复现**　补做直接解线性方程，11 种几何下与透射乘积式最大差 5.14×10⁻¹⁵。半波长间距的 5 原子链有一个亮模和四个暗模。

尚缺图 3(b) 反射谱和图 5 的电磁诱导透明。

## 原文和比较范围

[Atom-light interactions in quasi-1D nanostructures: a Green's function perspective](https://arxiv.org/abs/1606.04977)，Physical Review A 95, 033813 (2017)，arXiv:1606.04977v2。式 (8)–(14)、(25)–(29)，图 1–4。

原文目标包括图 1(b) Fano 谱、图 2 5 原子集体模、图 3(a) 20 原子透射谱、图 4(b) 带隙本征值与式 (29a) 近似。

准一维格林函数、集体模与透射谱。按脚本所列种子和样本数计算，未按结果筛选。无模型训练。对照条件和容差沿用[原协议](results/asenjo-quasi-1d-green-20261220/protocol.md)。

[本次图](results/asenjo-quasi-1d-green-20261220/comparison.png) · [逐项数据](results/asenjo-quasi-1d-green-20261220/comparison.csv) · [计算结果](results/asenjo-quasi-1d-green-20261220/metrics.json) · [运行记录](results/asenjo-quasi-1d-green-20261220/run.json)

## 复跑

在 `directions/control` 下使用 Python 3.11.15、NumPy 1.26.4, SciPy 1.12.0, Matplotlib 3.7.2。运行[脚本](scripts/asenjo_quasi_1d_green.py)及[测试](tests/test_asenjo_quasi_1d_green.py)。

~~~sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
out=$(mktemp -d)
.venv/bin/python -B scripts/asenjo_quasi_1d_green.py --output "$out/metrics.json" --plot
.venv/bin/python -B -m unittest discover -s tests -p test_asenjo_quasi_1d_green.py
~~~

2026-12-20 复核。保留[复核前报告](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/ASENJO_QUASI_1D_GREEN_COMPARISON.md)与[原始输出](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/results/asenjo-quasi-1d-green-20261220/metrics.json)用于追溯，旧结论已由本页更新。
