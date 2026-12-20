# Cavalcanti–Jones–Wiseman–Reid EPR 导引判据（Phys. Rev. A 80, 032112；arXiv:0907.1109）判据

## 原文模型与主指标
- 连续变量（式 69–77，图 2）：对称双模高斯态 $V_2$（$\gamma=1+2\bar n$，$\delta=2\mu\sqrt{\bar n(1+\bar n)}$，真空方差 $1/4$）：
  1. 可分性边界（式 71）：$\mu=\sqrt{\bar n/(1+\bar n)}$。
  2. 加性导引判据（式 72–74）：$\Delta^2(x_A-x_B)+\Delta^2(p_A+p_B)\ge2$，边界 $\mu=\sqrt{\frac{1+4\bar n}{4\bar n(1+\bar n)}}$。
  3. Reid 乘性判据（式 75–77）：$\Delta_{\rm inf}x_B\Delta_{\rm inf}p_B\ge1/4$（原文归一 1），边界 $\mu=\sqrt{\frac{1+2\bar n}{2(1+\bar n)}}$。
- 离散变量 Werner 态（式 78 及正文）：$\rho_W=\mu|\psi^-\rangle\langle\psi^-|+(1-\mu)I/4$：
  1. 判据 (39)：$\mu>(\sqrt5-1)/2\approx0.618$；判据 (57) 与 (66)：$\mu>1/\sqrt3\approx0.57735$；线性判据 (64)：$\mu>1/\sqrt2\approx0.70711$。
  2. 可分性阈值 $\mu=1/3$（PPT），理论导引阈值 $\mu=1/2$。
- 结果选取规则：以最优推断方差（线性估计）计算各判据左端，与图 2 三条边界及 Werner 态阈值对照。

## 允许偏差
- 三条 CV 边界与协方差矩阵直接计算差 $\le 10^{-12}$；四个离散 Werner 阈值差 $\le 10^{-12}$；$\mu=0,1$ 端点行为符合原文。

## 2026-12-20 复核说明

式 (74) 整个分子不取平方根，分母为 4√(n(1+n))。原判据保留，实算范围见[本次对照](../../CAVALCANTI_STEERING_CRITERIA_COMPARISON.md)。
