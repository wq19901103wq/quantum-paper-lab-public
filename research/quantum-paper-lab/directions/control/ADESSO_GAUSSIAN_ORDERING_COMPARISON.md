# Adesso 与 Illuminati：高斯纠缠度量与负性的排序

G. Adesso and F. Illuminati, *Gaussian measures of entanglement versus negativities: the ordering of two-mode Gaussian states*, Phys. Rev. A 72, 032334 (2005)；arXiv:quant-ph/0506124v2。

**完整复现（2026-12-20）。** GLEMS 与 GMEMS 的最优单模行列式、图 2（$a=5$）排序反转区域、以及式 (43) 的 $\tilde\nu_-(\sigma_{\rm opt}^P)\le\tilde\nu_-(\sigma)$ 不等式均已复算。复跑入口为 [`scripts/adesso_gaussian_ordering.py`](scripts/adesso_gaussian_ordering.py)。

## 主指标对照

| 原文位置与指标 | 原文值 | 本次结果 | 差值 | 允许偏差 |
|---|---:|---:|---:|---:|
| 式 (41) GMEMS 闭式 $m_{\rm opt}$ vs Wolf rim 椭圆最小化 | 解析等价 | 6 组非对称态最大相对差 $0$（如 $s=3.5,d=1.5,g=5$ 时为 $1.08216242$） | $0$ | $10^{-6}$ |
| 式 (35)–(36) 分离边界 | GMEMS: $g=2s-1$；GLEMS: $g=\sqrt{2(s^2+d^2)-1}$ | 与数值判据完全一致 | $0$ | $10^{-10}$ |
| 式 (42) 排序反转区（图 2，$a=5$） | 存在低 $g$ 反转区 | 网格中 403 个反转点，35 条精确边界根 | 非空反转区 | — |
| 式 (43) $\tilde\nu_{\rm opt}^P\le\tilde\nu_-(\sigma)$（200 组随机态） | 恒成立 | 违背数 0，最小裕度 $2.34\times10^{-6}$ | $0$ | $10^{-8}$ |
| 对称纠缠混态（$n=3,k_q=-k_p=2.2$）饱和式 (43) | 取等号 | $\tilde\nu_{\rm mix}=\tilde\nu_{\rm pure}=0.8$ | $0$ | $10^{-10}$ |

## 模型与预印本排版差异

- **闭式核对**：式 (40) 中 $x_0^\pm$ 的判别式含因子 $(-d^2+s^2-g)$；漏掉该因子会得到偏大的 $m$。补齐后与 Wolf–Giedke–Krüger–Werner–Cirac 的 rim 椭圆最小化精确一致。
- **式 (39) 排版问题**：预印本 v2 式 (39) 的中、低 $g$ 分支在较大 $d$ 处给出 $m<1$ 或负值，本次采用经 Wolf 原文验证的 rim 椭圆最小化（与式 (37) 在 $\theta=\pi$ 分支一致）计算 GLEMS。
- **复跑**：`.venv/bin/python -B scripts/adesso_gaussian_ordering.py --output results/adesso-gaussian-ordering-20261220/metrics.json --plot`。
