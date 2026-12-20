# Adesso–Illuminati 高斯纠缠度量与负性排序（Phys. Rev. A 72, 032334；arXiv:quant-ph/0506124）判据

## 原文模型与主指标
- 协方差矩阵标准形 $\sigma=\mathrm{diag}(a,b)\oplus\mathrm{diag}(c_+,c_-)$（真空涨落归一 1），纯度参数化 $a=s+d,b=s-d,\mu_1=(s+d)^{-1},\mu_2=(s-d)^{-1},\mu=g^{-1}$，式 (33) 的 $c_\pm$ 在 $\lambda=-1$（GLEMS）与 $\lambda=+1$（GMEMS）取极值；物理约束 $s\ge1,|d|\le s-1,g\ge2|d|+1$（式 34）。
- 主对照：
  1. 式 (17)–(18) 部分转置最小辛本征值 $\tilde\nu_-$ 与负性 $N=(1-\tilde\nu_-)/(2\tilde\nu_-)$、对数负性 $E_N=\max(0,-\log\tilde\nu_-)$。
  2. 式 (39) GLEMS 与式 (41) GMEMS 的最优单模行列式 $m_{\rm opt}$ 闭式，与式 (29) 在 $\theta\in[0,2\pi)$ 上直接最小化一致；分离边界分别为式 (36) $g=\sqrt{2(s^2+d^2)-1}$ 与式 (35) $g=2s-1$。
  3. 式 (42) 排序反转判据 $m_{\rm opt}^{\rm GMEMS}\ge m_{\rm opt}^{\rm GLEMS}$：在图 2（$a=5$ 固定，$b=m_2^{-1}\in[1,5],g\in[1,30]$）上复现排序反转区、共存区与物理禁区的边界。
  4. 式 (43) 不等式 $\tilde\nu_-(\sigma_{\rm opt}^P)\le\tilde\nu_-(\sigma)$：在 200 组随机物理双模高斯态上验证，对称态取等号；图 3–4 的下界曲线。

## 允许偏差
- 式 (39)、(41) 与数值最小化最大相对差 $\le 10^{-6}$；式 (43) 违背量 $\le 10^{-10}$；图 2 边界与式 (36)、(35) 差 $\le 10^{-10}$。

## 2026-12-20 复核说明

原记录的式 (42) 方向写反。大于等于表示排序保持，反转要求严格小于。标准形的两局域块为 aI、bI，相关块为 diag(c₊,c₋)。原判据保留，实算范围见[本次对照](../../ADESSO_GAUSSIAN_ORDERING_COMPARISON.md)。
