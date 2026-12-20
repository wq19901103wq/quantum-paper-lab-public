# Asenjo-Garcia–Hood–Chang–Kimble 准一维纳米结构原子-光相互作用（Phys. Rev. A 95, 033813；arXiv:1606.04977）判据

## 原文模型与主指标
- 单原子透射（式 13）与 Fano 线形（式 14）：$\frac{t(\Delta_A)}{t_0}=\frac{\Delta_A+i\Gamma'/2}{\Delta_A+J_{1D}+i(\Gamma'+\Gamma_{1D})/2}$，归一化透射率 $\frac{T}{T_0}=\frac{(q+\chi)^2}{1+\chi^2}+\frac{\Gamma'}{\Gamma'+\Gamma_{1D}}\frac{1}{1+\chi^2}$，其中 $\chi=2(\Delta_A+J_{1D})/(\Gamma'+\Gamma_{1D})$、$q=-2J_{1D}/(\Gamma'+\Gamma_{1D})$。
- $N$ 原子乘积公式（式 12）：$\frac{t}{t_0}=\prod_{\xi=1}^N\frac{\Delta_A+i\Gamma'/2}{\Delta_A+J_{\xi,1D}+i(\Gamma'+\Gamma_{\xi,1D})/2}$，其中 $J_{\xi,1D}-i\Gamma_{\xi,1D}/2$ 为 $N\times N$ 投影格林函数矩阵 $g_{ij}$ 的本征值。
- 主对照：
  1. 图 1(b)：$\Gamma_{1D}=\Gamma'$ 时 $J_{1D}/\Gamma_{1D}=0,1,3,10$ 的 Fano 透射谱（不对称度与蓝移随 $J/\Gamma$ 增大）。
  2. 图 2：无损耗波导中 5 原子链（$g_{ij}=-\frac{i}{2}\Gamma_{1D}e^{ik_p|x_i-x_j|}$）的频率移动 $J_{\xi,1D}$ 与衰减率 $\Gamma_{\xi,1D}$ 随 $d/\lambda_p\in[0,2]$ 的变化；$d=\lambda_p/2$ 时单超辐射模 $\Gamma_{\max}=5\Gamma_{1D}$、其余 4 模暗态。
  3. 图 3：20 原子无序波导（$\Gamma_{1D}=\Gamma'$）规则间距 $d=\lambda_p/2$、10 组随机填充与非相互作用 Beer–Lambert 基线（式 25–26）的透射/反射谱。
  4. 图 4(b) 与式 (28)–(29)：光子晶体带隙中 $g=J_{1D}^{\max}\chi^{|i-j|}$ 的实对称 Toeplitz 矩阵本征值，近邻三对角近似 $\lambda_\xi=J_{1D}^{\max}+2J_{1D}^{\max}e^{-\kappa_x d}\cos\frac{\xi\pi}{N+1}$ 及 $\kappa_xd\to0$ 时单亮模 $\lambda_B=10J_{1D}^{\max}$。

## 允许偏差
- 式 (13) 与式 (14) 最大绝对差 $\le 10^{-14}$；$N$ 原子直接线性方程求解与式 (12) 乘积公式差 $\le 10^{-12}$；图 2 暗态衰减率与图 4(b) 三对角近似误差符合原文解析式（误差 $\le 10^{-12}$）。
