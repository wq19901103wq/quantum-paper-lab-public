# Vedral 与 Plenio：纠缠度量与纯化程序

**部分复现**　修正图 2 横轴后，F=0.5 的形成纠缠由 0.117619 bit 回到 0。多初值并含边界的实 X 态最小化与例 1–4 闭式最大差 4.67×10⁻¹² nats。

搜索限于实 X 态，未完成一般两比特 PPT 可行集的优化。

## 原文和比较范围

[Entanglement Measures and Purification Procedures](https://arxiv.org/abs/quant-ph/9707035)，Physical Review A 57, 1619 (1998)，arXiv:quant-ph/9707035v2。式 (42)–(46)、(54)–(73)，图 2。

原文目标包括纯态 E_R 与 E_B、例 1–4 的相对熵纠缠闭式与数值解、Werner 态 E_R 下界与图 2。

相对熵的实 X 态约束优化与 Werner 曲线。按所列参数和取点计算。无模型训练。对照条件和容差沿用[原协议](results/vedral-plenio-relative-entropy-20261220/protocol.md)。

横轴是 Bell 保真度 F，按 max(0,2F−1) 取并发度。用不同初始值搜索两个正半定块同时满足 PPT 的实 X 态，同时检查可分边界。

[本次图](results/vedral-plenio-relative-entropy-20261220/comparison.png) · [逐项数据](results/vedral-plenio-relative-entropy-20261220/comparison.csv) · [计算结果](results/vedral-plenio-relative-entropy-20261220/metrics.json) · [运行记录](results/vedral-plenio-relative-entropy-20261220/run.json)

## 复跑

在 `directions/control` 下使用 Python 3.11.15、NumPy 1.26.4, SciPy 1.12.0, Matplotlib 3.7.2。运行[脚本](scripts/vedral_plenio_relative_entropy.py)及[测试](tests/test_vedral_plenio_relative_entropy.py)。

~~~sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
out=$(mktemp -d)
.venv/bin/python -B scripts/vedral_plenio_relative_entropy.py --output "$out/metrics.json" --plot
.venv/bin/python -B -m unittest discover -s tests -p test_vedral_plenio_relative_entropy.py
~~~

2026-12-20 复核。保留[复核前报告](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/VEDRAL_PLENIO_RELATIVE_ENTROPY_COMPARISON.md)与[原始输出](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/results/vedral-plenio-relative-entropy-20261220/metrics.json)用于追溯，旧结论已由本页更新。
