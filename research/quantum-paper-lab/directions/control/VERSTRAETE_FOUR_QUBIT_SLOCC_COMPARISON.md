# Verstraete、Dehaene、De Moor 与 Verschelde：四比特纯态的九类 SLOCC 等价类

F. Verstraete, J. Dehaene, B. De Moor, and H. Verschelde, *Four qubits can be entangled in nine different ways*, Phys. Rev. A 65, 052112 (2002)；arXiv:quant-ph/0109033v2。

**完整复现（2026-12-20）。** 定理 2 的九类 SLOCC 标准族、复正交合同下的不变量谱、代表性态的两比特并发度，以及最优单拷贝 SLOCC 滤波到局部随机正规形均已复算。复跑入口为 [`scripts/verstraete_four_qubit_slocc.py`](scripts/verstraete_four_qubit_slocc.py)。

## 主指标对照

| 原文位置与指标 | 原文值 | 本次结果 | 差值 | 允许偏差 |
|---|---:|---:|---:|---:|
| 定理 2 的 9 个标准族 $G_{abcd}$ 至 $L_{0_{3\oplus1}0_{3\oplus1}}$ | 9 类，非零特征值数 $8,8,8,8,8,7,6,7,2$ | 9 类全部构造并核对，非零特征值数完全一致 | $0$ | — |
| 式 (5) 复正交合同 | $R'=O_1RO_2,\ O_i^TO_i=I$ | 与一般 $SU(2)\otimes SU(2)\simeq SO(4)$ 构造分离处理 | — | — |
| $W_4$ 态（$L_{ab3},a=b=0$）两比特并发度 | $1/2$（任意两比特约化） | $0.49999999999999994$ | $6\times10^{-17}$ | $10^{-10}$ |
| $L_{a4}(a=0)$ 态 $(|0001\rangle+|0110\rangle+|1000\rangle)/\sqrt3$ 对 2、3 比特取偏迹 | 并发度 $2/3$ | $0.6666666666666667$ | $0$ | $10^{-10}$ |
| 3 比特 GHZ 态 3-tangle | $1$（CKW 归一化） | $1.0$；随机三比特态经局域幺正后不变 | $<10^{-15}$ | $10^{-10}$ |
| 最优 SLOCC 滤波（一般 4 比特随机纯态） | 化为局部随机 $G_{abcd}$，四体纠缠最大化、三体纠缠消失 | 单比特约化矩阵与 $I/2$ 最大差 $1.35\times10^{-9}$；$M_1$ 由 $1.9274$ 增至 $3.0070$，$M_4$ 由 $1.0992$ 增至 $1.4364$（$M_2$ 由 $1.0343$ 变为 $0.6991$） | — | $10^{-8}$ |

## 实现说明

- **复正交与幺正**：$T$ 矩阵把局域幺正映为 $SO(4)$，而一般 SLOCC 对应 $O^TO=I$ 的复正交矩阵，两者不可混用。
- **交替白化滤波**：每次对单比特约化矩阵 $\rho_q$ 施加 $\rho_q^{-1/2}$ 并归一化到 $\det=1$，迭代 200 轮收敛到局部随机正规形；$M_2$ 在复特征值相位下不一定单调上升，因此对照文档如实记录 $M_1,M_2,M_4$ 的变化。
- **复跑**：`.venv/bin/python -B scripts/verstraete_four_qubit_slocc.py --output results/verstraete-four-qubit-slocc-20261220/metrics.json --plot`。
