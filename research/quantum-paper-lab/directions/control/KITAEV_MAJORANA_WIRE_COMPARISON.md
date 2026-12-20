# Kitaev 量子线未配对 Majorana 费米子：拓扑相判据、零模波形与指数劈裂对照

**部分复现**　拓扑相界为 2 倍跃迁幅值等于化学势绝对值。链长 8–14 给出拟合长度约 0.9826，对解析 0.9102 高约 8%。

有限链含振荡，原协议没有给出 10% 的宽限。需检验更长区间及拟合的稳定性。

## 原文和比较范围

[Unpaired Majorana fermions in quantum wires](https://arxiv.org/abs/cond-mat/0010440)，Physics-Uspekhi 44, 131 (2001)，arXiv:cond-mat/0010440v2。式 (1)–(16)、(26)。

原文目标包括 Majorana 零模存在的体谱条件、零模空间波形与有限链指数劈裂。

Majorana 链的体谱、边缘波形和劈裂。按所列参数和取点计算。无模型训练。对照条件和容差沿用[原协议](results/kitaev-majorana-wire-20261220/protocol.md)。

[本次图](results/kitaev-majorana-wire-20261220/comparison.png) · [逐项数据](results/kitaev-majorana-wire-20261220/comparison.csv) · [计算结果](results/kitaev-majorana-wire-20261220/metrics.json) · [运行记录](results/kitaev-majorana-wire-20261220/run.json)

## 复跑

在 `directions/control` 下使用 Python 3.11.15、NumPy 1.26.4, SciPy 1.12.0, Matplotlib 3.7.2。运行[脚本](scripts/kitaev_majorana_wire.py)及[测试](tests/test_kitaev_majorana_wire.py)。

~~~sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
out=$(mktemp -d)
.venv/bin/python -B scripts/kitaev_majorana_wire.py --output "$out/metrics.json" --plot
.venv/bin/python -B -m unittest discover -s tests -p test_kitaev_majorana_wire.py
~~~

2026-12-20 复核。保留[复核前报告](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/KITAEV_MAJORANA_WIRE_COMPARISON.md)与[原始输出](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/results/kitaev-majorana-wire-20261220/metrics.json)用于追溯，旧结论已由本页更新。
