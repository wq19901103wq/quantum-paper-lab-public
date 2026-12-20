# Knill–Laflamme–Zurek 级联容错阈值：最小故障集计数、阈值与对易表对照

**部分复现**　17 个计数和 4 个阈值均按显示精度吻合。表 2 严格相等 7/9，允许单位模相位后 8/9。

按表 1 的矩阵，NSi 与 −i SiN 仍不等价，另一条只差负号。开销示例由本地参数算出，4¹⁰=1048576，2³⁰=1073741824。

## 原文和比较范围

[Resilient quantum computation: error models and thresholds](https://arxiv.org/abs/quant-ph/9702058)，Proceedings of the Royal Society A 454, 365–384 (1998)，arXiv:quant-ph/9702058。TeX 前导宏定义、第 IV–V 节阈值与开销公式、表 2。

原文目标包括 17 个 TeX 计数宏，双比特门阈值 3.0/1.3e-6，|pi/8> 阈值 2.2/0.9e-6，以及表 2 共轭关系。

级联门计数、阈值和表 2 矩阵乘积。按所列参数和取点计算。无模型训练。对照条件和容差沿用[原协议](results/klz-thresholds-20261219/protocol.md)。

表 1 给 N=X，Si=diag(1,i)。左侧矩阵的两个非零元为 i、1，右侧为 −i、1，比值分别为 −1、1，因此不存在统一相位。保留原写法，原因未定。

| TeX 宏 | 含义 | 原文值 | 本次复算 | 差值 |
|---|---|---:|---:|---:|
| `ooo` / `mmm` | 单个操作 / 存储位置数 | 19 / 10 | 19 / 10 | 0 |
| `xxx` / `yyy` / `xpyyy` | 编码器 / 测量 / 含存储编码器位置数 | 121 / 60 / 181 | 121 / 60 / 181 | 0 |
| `zzz` / `mzzz` | 编码器最小故障对 / 含存储 | 73,205 / 163,805 | 73,205 / 163,805 | 0 |
| `uuu` / `vvv` | 态制备故障对 | 98,000 / 220,500 | 98,000 / 220,500 | 0 |
| `ppp` / `qqq` | 1-EC 故障对 | 190,785 / 415,605 | 190,785 / 415,605 | 0 |
| `offf` / `mfff` | 双比特门 exRec 总故障对 | 337,195 / 743,215 | 337,195 / 743,215 | 0 |
| `orttt` / `mrttt` | $|\pi/8\rangle$ 制备故障对 | 313,894 / 838,831 | 313,894 / 838,831 | 0 |
| `oettt` / `mettt` | $|\pi/8\rangle$ 制备中编码器故障对 | 146,410 / 327,610 | 146,410 / 327,610 | 0 |

[本次图](results/klz-thresholds-20261219/comparison.png) · [逐项数据](results/klz-thresholds-20261219/comparison.csv) · [计算结果](results/klz-thresholds-20261219/metrics.json) · [运行记录](results/klz-thresholds-20261219/run.json)

## 复跑

在 `directions/qec` 下使用 Python 3.11.15、NumPy 1.26.4, SciPy 1.12.0, Matplotlib 3.9.4。运行[脚本](scripts/klz_thresholds.py)及[测试](tests/test_klz_thresholds.py)。

~~~sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
out=$(mktemp -d)
.venv/bin/python -B scripts/klz_thresholds.py --output "$out/metrics.json" --plot
.venv/bin/python -B -m unittest discover -s tests -p test_klz_thresholds.py
~~~

2026-12-20 复核。保留[复核前报告](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/qec/KLZ_THRESHOLDS_COMPARISON.md)与[原始输出](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/qec/results/klz-thresholds-20261219/metrics.json)用于追溯，旧结论已由本页更新。
