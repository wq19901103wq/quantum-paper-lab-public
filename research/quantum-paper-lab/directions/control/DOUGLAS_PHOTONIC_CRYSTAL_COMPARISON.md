# Douglas 等：光子晶体冷原子多体模型

**部分复现**　Δ/β=−5 时旧解的相对差为 4.316%，原报告误报 0.651%。按参考值作分母并分段积分，五点最大相对差降至 7.93×10⁻¹⁵，低于 1%。

图 3(b) 四档失谐的单带曲线和 FDTD 比较仍缺。

## 原文和比较范围

[Quantum many-body models with cold atoms coupled to photonic crystals](https://arxiv.org/abs/1312.2435)，Nature Photonics 9, 326 (2015)，arXiv:1312.2435v3。式 (1)–(4)、图 2–3。

原文目标包括图 2(b)-(e) 束缚态失谐、布居与腔长，式 (4) 长程相互作用与交换误差/协作度标度。

带隙束缚态求根与动量积分。按所列参数和取点计算。无模型训练。对照条件和容差沿用[原协议](results/douglas-photonic-crystal-20261220/protocol.md)。

[本次图](results/douglas-photonic-crystal-20261220/comparison.png) · [逐项数据](results/douglas-photonic-crystal-20261220/comparison.csv) · [计算结果](results/douglas-photonic-crystal-20261220/metrics.json) · [运行记录](results/douglas-photonic-crystal-20261220/run.json)

## 复跑

在 `directions/control` 下使用 Python 3.11.15、NumPy 1.26.4, SciPy 1.12.0, Matplotlib 3.7.2。运行[脚本](scripts/douglas_photonic_crystal.py)及[测试](tests/test_douglas_photonic_crystal.py)。

~~~sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
out=$(mktemp -d)
.venv/bin/python -B scripts/douglas_photonic_crystal.py --output "$out/metrics.json" --plot
.venv/bin/python -B -m unittest discover -s tests -p test_douglas_photonic_crystal.py
~~~

2026-12-20 复核。保留[复核前报告](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/DOUGLAS_PHOTONIC_CRYSTAL_COMPARISON.md)与[原始输出](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/results/douglas-photonic-crystal-20261220/metrics.json)用于追溯，旧结论已由本页更新。
