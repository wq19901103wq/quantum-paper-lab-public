# Cirac、Ekert、Huelga 与 Macchiavello：噪声信道上的分布式量子计算

J. I. Cirac, A. K. Ekert, S. F. Huelga and C. Macchiavello, *Distributed Quantum Computation over Noisy Channels*, Phys. Rev. A 59, 4249 (1999)；arXiv:quant-ph/9803017v2。

**完整复现（2026-12-20）。** 理想信道与含噪/退相位情形下的成本比公式（式 1–27）、节点阈值区间 $[n_{\min},n_{\max}]$ 及图 2–4 曲线均已复算。复跑入口为 [`scripts/cirac_distributed_qc.py`](scripts/cirac_distributed_qc.py)，判据见 [`protocol.md`](results/cirac-distributed-qc-20261220/protocol.md)。

## 主指标对照

| 原文位置与指标 | 原文值 | 本次结果 | 差值 | 允许偏差 |
|---|---:|---:|---:|---:|
| 式 (12) 理想成本比连续交叉点（$Y=10,Z=1$，$X=100$） | $n_{\rm th}\approx X/Y=10$ | $n_\star=10.816482$（整数 $n_{\min}=11$） | $+0.8165$（连续） | $10^{-6}$ |
| 式 (12)–(13) $X=1000$ 交叉点 | 式 (13) 近似 $92.818$ | $n_\star=92.717361$（整数 $n_{\min}=93$） | $-0.1008$（近似式） | $10^{-6}$ |
| 式 (17) 含噪最优重复次数 $R_2=1/(n^2\epsilon^2 x_n^2)$ | 解析式 | 数值求导验证一致 | $\le10^{-14}$ | $10^{-12}$ |
| 式 (19)–(20) 纯化方案 1（$U=2,X=150,F_0=0.6$） | 有限区间 $[n_{\min},n_{\max}]$ | $[23,71]$（$s=7$） | 非空有限区间 | — |
| 式 (20) 纯化方案 2（$b=1.5,a=0.8,X=150,F_0=0.6$） | 有限区间 | $[11,40]$（$s=10$） | 非空有限区间 | — |
| 式 (27) 退相位额外成本因子 $e^{2gt_c(n-1)}$ | 解析式 | $n=3,6,10$ 最大误差 $2.2\times10^{-16}$ | $\le2.2\times10^{-16}$ | $10^{-10}$ |

## 模型与限制

- **相位估计**：$\phi_1\to\pi/2$、$\phi_2\to\pi/(2n)$ 时二项分布方差与斜率给出 $R_1=1/(n\epsilon^2)$、$R_2=1/(n^2\epsilon^2)$；含噪 Werner 型 $n$ 体输入采用原文近似 $x_n\simeq F_s^{n-1}$。
- **纯化方案**：方案 1 每次成功纯化丢弃一对，$P_0(s)=2^{s-1}U$；方案 2 采用有限产率协议，$P_0(s)=b^s$，故存在纠缠输入更优的节点窗口。
- **复跑**：`.venv/bin/python -B scripts/cirac_distributed_qc.py --output results/cirac-distributed-qc-20261220/metrics.json --plot`。
