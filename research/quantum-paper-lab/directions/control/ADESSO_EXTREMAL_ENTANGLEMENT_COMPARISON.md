# Adesso、Serafini 与 Illuminati：连续变量体系中的极值纠缠与混度

G. Adesso, A. Serafini, and F. Illuminati, *Extremal entanglement and mixedness in continuous variable systems*, Phys. Rev. A 70, 022318 (2004)；arXiv:quant-ph/0402124v3。

**完整复现（2026-12-20）。** 式 (62)–(67) 的 GMEMS/GLEMS 标准形、表 I 与图 4 的纯度分区、式 (71) 热噪声衰减导致的纠缠猝死，以及式 (88)–(91) 的平均对数负性均已复算。复跑入口为 [`scripts/adesso_extremal_entanglement.py`](scripts/adesso_extremal_entanglement.py)。

## 主指标对照

| 原文位置与指标 | 原文值 | 本次结果 | 差值 | 允许偏差 |
|---|---:|---:|---:|---:|
| 式 (13)、(67) GLEMS 辛谱 | $\nu_-=1,\ \nu_+=1/\mu$ | 4 组纠缠区纯度点最大误差 $2.55\times10^{-15}$ | $\le2.55\times10^{-15}$ | $10^{-10}$ |
| 式 (62) GMEMS 与 Adesso–Illuminati (2005) 式 (33) | 解析一致 | 最大系数差 $8.88\times10^{-16}$ | $8.88\times10^{-16}$ | $10^{-8}$ |
| 表 I / 图 4 纯度分区（$\mu_1,\mu_2\in[0.3,1]$） | 非物理 / 可分 / 共存 / 仅纠缠 | 样本计数 $0/4936/1701/10183$；$\mu_1=0.8$ 截面对应图 4 三区边界 | — | — |
| 式 (70) GMEMMS 纯度上限 | $\mu_{\max}=\mu_1\mu_2/(\mu_1\mu_2+|\mu_1-\mu_2|)$，对称时 $=1$ | 对称点全部取 $1$ | $0$ | $10^{-12}$ |
| 式 (71) 热噪声衰减（$r=1,n_{\rm th}=0.2$） | 有限 $\Gamma t$ 纠缠猝死 | $\tilde\nu_-$ 从 $0.135335$ 单调升至 $\Gamma t=1.2$ 时 $1.019090>1$（解析临界点 $1.1520$） | 跨阈值一致 | — |
| 式 (88)–(89) 平均对数负性相对误差 | 随纠缠增大指数衰减，$\lesssim5\%$ | 三组点分别为 $2.87\%$、$4.35\%$、$2.63\%$ | — | — |
| 式 (91) GLEMS 最小对数负性闭式 | 解析式 | 与数值 $\tilde\nu_-$ 计算最大差 $1.05\times10^{-15}$ | $1.05\times10^{-15}$ | $10^{-10}$ |

## 模型与预印本排版说明

- **GLEMS 谱与 PPT 谱**：式 (67) 的 $c_\pm$ 同号，对应最小不确定混合态 $\nu_-=1,\nu_+=1/\mu$，其部分转置最小辛本征值 $\tilde\nu_-$ 在共存区边界 $\mu=\mu_1\mu_2/\sqrt{\mu_1^2+\mu_2^2-\mu_1^2\mu_2^2}$ 处恰为 $1$；$\mu$ 超过该边界后 $\tilde\nu_->\tilde\nu_{-,\rm GMEMS}$。
- **式 (90) 排版差异**：预印本 v3 式 (90) 的 $E_N^{\max}$ 印刷闭式在所测点括号内出现负值或偏差，因此 $E_N^{\max}$ 直接由式 (62)–(64) 构造协方差矩阵计算；式 (91) 的 $E_N^{\min}$ 闭式与数值结果一致到 $10^{-15}$。
- **复跑**：`.venv/bin/python -B scripts/adesso_extremal_entanglement.py --output results/adesso-extremal-entanglement-20261220/metrics.json --plot`。
