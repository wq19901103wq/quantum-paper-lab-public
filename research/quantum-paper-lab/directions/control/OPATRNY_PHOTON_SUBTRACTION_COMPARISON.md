# Opatrný、Kurizki 与 Welsch 光子减除连续变量传态：奇猫保真度与干涉条纹对照

**部分复现**　图 2 单光子减除增益最高 1.20979 bit。奇猫输入的两种保真度 0.648875、0.743941，对原文 0.6463、0.7444 差 +0.002575、−0.000459。

原精度下保真度未过，条纹可见度 0.27279、0.47625 对原文 0.266、0.482 也有偏差。

## 原文和比较范围

[Improvement on teleportation of continuous variables by photon subtraction via conditional measurement](https://arxiv.org/abs/quant-ph/9907048)，Physical Review A 61, 032302 (2000)，arXiv:quant-ph/9907048v1。式 (19)–(25)、(32)–(35)、图 2–7。

原文目标包括图 2 纠缠增量 >1 bit、图 3/7 奇猫保真度与条纹可见度、图 4 条件概率。

有限反射率减光子与 Fock 空间传态。按所列参数和取点计算。无模型训练。对照条件和容差沿用[原协议](results/opatrny-photon-subtraction-20261220/protocol.md)。

[本次图](results/opatrny-photon-subtraction-20261220/comparison.png) · [逐项数据](results/opatrny-photon-subtraction-20261220/comparison.csv) · [计算结果](results/opatrny-photon-subtraction-20261220/metrics.json) · [运行记录](results/opatrny-photon-subtraction-20261220/run.json)

## 复跑

在 `directions/control` 下使用 Python 3.11.15、NumPy 1.26.4, SciPy 1.12.0, Matplotlib 3.7.2。运行[脚本](scripts/opatrny_photon_subtraction.py)及[测试](tests/test_opatrny_photon_subtraction.py)。

~~~sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
out=$(mktemp -d)
.venv/bin/python -B scripts/opatrny_photon_subtraction.py --output "$out/metrics.json" --plot
.venv/bin/python -B -m unittest discover -s tests -p test_opatrny_photon_subtraction.py
~~~

2026-12-20 复核。保留[复核前报告](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/OPATRNY_PHOTON_SUBTRACTION_COMPARISON.md)与[原始输出](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/results/opatrny-photon-subtraction-20261220/metrics.json)用于追溯，旧结论已由本页更新。
