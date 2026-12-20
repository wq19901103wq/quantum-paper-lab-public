# Dennis、Kitaev、Landahl 与 Preskill 拓扑量子存储：表面码参数、精确恢复阈值与散列界对照

**部分复现**　L=3 同重时选概率最高的类。p=0.02 两种成功率均为 0.991115，p=0.11 最轻为 0.735921、最优为 0.736277。

小环面枚举是本地比较。约 11% 是论文阈值，未独立做大尺寸标度和含噪测量的时空解码。

## 原文和比较范围

[Topological quantum memory](https://arxiv.org/abs/quant-ph/0110143)，Journal of Mathematical Physics 43, 4452 (2002)，arXiv:quant-ph/0110143v1。式 (1)–(5)、图 1–4、散列界与 1.14% 下界。

原文目标包括环面/平面表面码参数、完美 syndrome 恢复阈值约 11% 与最优/最小重量解码比较。

环面综合征分组、相对闭链与最轻解码。按所列参数和取点计算。无模型训练。对照条件和容差沿用[原协议](results/dennis-topological-memory-20261220/protocol.md)。

同一综合征的错误先与固定代表元异或，得到闭链后再归入同调类。p=0.02 时零错和单错概率之和为 0.950491，旧最轻解码 0.8881 违反这个下界。

[本次图](results/dennis-topological-memory-20261220/comparison.png) · [逐项数据](results/dennis-topological-memory-20261220/comparison.csv) · [计算结果](results/dennis-topological-memory-20261220/metrics.json) · [运行记录](results/dennis-topological-memory-20261220/run.json)

## 复跑

在 `directions/qec` 下使用 Python 3.11.15、NumPy 1.26.4, SciPy 1.12.0, Matplotlib 3.9.4。运行[脚本](scripts/dennis_topological_memory.py)及[测试](tests/test_dennis_topological_memory.py)。

~~~sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
out=$(mktemp -d)
.venv/bin/python -B scripts/dennis_topological_memory.py --output "$out/metrics.json" --plot
.venv/bin/python -B -m unittest discover -s tests -p test_dennis_topological_memory.py
~~~

2026-12-20 复核。保留[复核前报告](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/qec/DENNIS_TOPOLOGICAL_MEMORY_COMPARISON.md)与[原始输出](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/qec/results/dennis-topological-memory-20261220/metrics.json)用于追溯，旧结论已由本页更新。
