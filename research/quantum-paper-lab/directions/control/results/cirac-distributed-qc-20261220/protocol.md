# Cirac–Ekert–Huelga–Macchiavello 分布式量子计算成本（Phys. Rev. A 59, 4249；arXiv:quant-ph/9803017）判据

## 原文模型与主指标
- 成本模型：式 (1)–(3)，独立输入 $C_1(n)=R_1(n)[nZ+(n-1)Y]$，纠缠输入 $C_2(n)=R_2(n)[P_2(n)+nZ+(n-1)Y]$。
- 相位估计精度（式 7、9、11）：$p_1=\frac12[1-\cos(\phi-\phi_1)]$，$p_2=\frac12[1-\cos(n\phi-n\phi_2)]$，最优相位下 $R_1=1/(n\epsilon^2)$、$R_2=1/(n^2\epsilon^2)$，预计算成本 $P_2(n)=(n-1)X+(n-2)Y$。
- 主对照：
  1. 式 (12) 理想成本比 $\frac{C_2}{C_1}=\frac1n\frac{(2n-3)Y+(n-1)X+nZ}{(n-1)Y+nZ}$，及式 (13) $n_{\min}\approx\frac{2Y+X+Z}{Y+Z}$（$Y+Z\ll 2Y+X+Z$ 时）。
  2. 图 2：$(X,Y,Z)=(100,10,1)$ 与 $(1000,10,1)$ 两条 $C_2/C_1$ 曲线，阈值 $n_{\rm th}\approx X/Y$。
  3. 式 (14)–(18) 含噪 Werner 型 $n$ 体输入（$F_n=x_n+(1-x_n)/2^n$）：最优 $R_2=1/(n^2\epsilon^2 x_n^2)$，成本比式 (18)；纯化方案 1（$F_s\le1-(2/3)^s(1-F_0)$，$P_0(s)\ge2^{s-1}U$）与方案 2（$F_s\simeq1-a^s(1-F_0)$，$P_0(s)=b^s$）的 $[n_{\min},n_{\max}]$ 区间（图 3）。
  4. 式 (21)–(27) 计算退相位：$p_1=\frac12[1-e^{-gt_c}\cos(\phi-\phi_1)]$，$p_2=\frac{F}{2}[1-e^{-ngt_c}\cos(n\phi-n\phi_2)]+\frac{1-F}{2}$，最优相位下 $R_1=\frac{1}{n\epsilon^2}e^{2gt_c}$，$R_2=\frac{1}{n^2\epsilon^2F^2}e^{2ngt_c}$，成本比额外因子 $e^{2gt_c(n-1)}$（图 4）。
- 结果选取规则：$\phi_1\to\pi/2$、$\phi_2\to\pi/(2n)$ 使 $\sin^2$ 项为 1；$n_{\min},n_{\max}$ 取整数节点数。

## 允许偏差
- 解析公式与数值求导/求根差 $\le 10^{-12}$；$n_{\min}$ 近似式在 $(X,Y,Z)=(100,10,1),(1000,10,1)$ 下与精确整数阈值差 $\le 1$；图 2–4 曲线与公式差 $\le 10^{-10}$。
