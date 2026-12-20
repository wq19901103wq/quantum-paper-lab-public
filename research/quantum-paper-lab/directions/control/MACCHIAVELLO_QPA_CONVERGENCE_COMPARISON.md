# Macchiavello：QPA 程序的解析收敛性

C. Macchiavello, *On the analytical convergence of the QPA procedure*, arXiv:quant-ph/9807074v1 (1998)。

**完整复现（2026-12-20）。** QPA 映射（式 1–5）、李雅普诺夫函数 $f(a,b)=(2a-1)(1-2b)$ 的严格单调性（式 6–11）、收敛域及图 1 轨迹均已复算。复跑入口为 [`scripts/macchiavello_qpa_convergence.py`](scripts/macchiavello_qpa_convergence.py)。

## 主指标对照

| 原文位置与指标 | 原文值 | 本次结果 | 差值 | 允许偏差 |
|---|---:|---:|---:|---:|
| 式 (1)–(4) QPA 映射 vs 4 比特密度矩阵模拟（100 组随机态） | 解析式 | 最大绝对差 $1.44\times10^{-15}$ | $\le1.44\times10^{-15}$ | $10^{-13}$ |
| 式 (10)–(11) 恒等式 | 解析式 | 最大绝对差 $5.6\times10^{-16}$ | $\le5.6\times10^{-16}$ | $10^{-13}$ |
| 式 (8) $g(c,d)<0$（5000 组区域 $R$ 内随机态） | 严格负 | 最大值为 $-4.46\times10^{-6}$，违背数 0 | $0$ | 0 |
| 式 (9) $8y^3-12y^2+7y-1=0$ 在 $(0,0.5)$ 唯一根 | $y_0=0.205122$ | $0.205122744$ | $+7.44\times10^{-7}$（原文截断） | $10^{-6}$ |
| 图 1 初态 $\{0.57,0.41,0.01,0.01\}$ | $a$ 首步下降，$f$ 递增 | $a:0.57\to0.5131$，$f:0.0252\to0.02622$ | 定性定量一致 | — |
| 全部分量 $<0.5$ 的态 | 不可纯化 | 收敛至 $(1/4,1/4,1/4,1/4)$，最大分量 $0.25$ | $0$ | $10^{-6}$ |

## 模型与说明

- **旋转约定**：采用双侧 $R_y(-\pi/2)$ + CNOT + 偶校验测量的 DEJMPS 电路；在 Macchiavello 的 Bell 标记下对应局部 Clifford 重排后的 $(C,D,A,B)$，按原文 $(A,B,C,D)$ 重标号后与式 (1)–(4) 精确一致。
- **边界情形**：$b>1/2$ 时一步进入区域 $R$ 并收敛至 $|\phi^+\rangle$；$c>1/2$ 或 $d>1/2$ 时利用对称性收敛至 $|\psi^+\rangle$。
- **复跑**：`.venv/bin/python -B scripts/macchiavello_qpa_convergence.py --output results/macchiavello-qpa-convergence-20261220/metrics.json --plot`。
