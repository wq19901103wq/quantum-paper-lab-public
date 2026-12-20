# Douglas 等光子晶体冷原子多体模型（Nature Photonics 9, 326；arXiv:1312.2435）仿真判据

## 原文模型与主指标
- 单原子诱导腔（式 2–4 与图 2）：二次能带色散 $\omega_k\approx\omega_b(1-\alpha(k-k_0)^2/k_0^2)$，束缚态能量在带隙内的失谐 $\delta=\omega_b-\omega>0$ 满足 $(\delta-\Delta)\sqrt{\delta}=2\beta^{3/2}$，其中 $\beta=\pi g^2|u_{k_0}(0)|^2k_0/(4\alpha\omega_b)$。
- 有效腔参数：衰减长度 $L=\sqrt{\alpha\omega_b/(k_0^2\delta)}$（晶格常数单位 $L/a=\sqrt{\alpha/((k_0a)^2(\delta/\omega_b))}$），有效原子-腔耦合 $\bar g_c=g\sqrt{2\pi/L}$，有效失谐 $\Delta_c=\Delta+\delta$，原子激发布居 $P_e=\cos^2\theta=\frac{\Delta_c}{\Delta_c+\sqrt{\Delta_c^2+4\bar g_c^2}}$（由 Jaynes–Cummings 映射 $\tan2\theta=2\bar g_c/\Delta_c$），光子布居 $P_p=1-P_e$。
- 主对照：
  1. 图 2(b)–(e)：$\alpha=10.6$、$k_0a=\pi$ 时 $\delta/\beta$、$P_e,P_p$ 与 $L/a$ 随 $\Delta/\beta\in[-10,10]$ 的曲线；验证 $\Delta/\beta\ll-1$ 时 $\delta\to0$、$\Delta/\beta\gg1$ 时 $\delta\to\Delta$，以及 $\Delta=-\beta$ 时 $\Delta_c=0$。
  2. 式 (4) 与图 3(b)：单带模型长程相互作用 $U_{jl}\propto\frac{\bar g_c^2}{\Delta_c}e^{-|z_j-z_l|/L}$（含 Bloch 周期因子）随原子间距 $r_{jl}/a$ 的指数衰减与调谐。
  3. 正文相干交换误差：$\tau=\pi\Delta_c/(2\bar g_c^2)$，损失 $\tau(\gamma P_e+\kappa_p P_p)$，最优失谐下交换误差 $\pi/\sqrt{C}$，以及 $C_L=(\lambda/L)C_\lambda$（$C_\lambda=10^4$ 时 $L\le100\lambda$ 仍有 $C_L>100$）。

## 允许偏差
- 三次方程 $(\delta-\Delta)\sqrt{\delta}=2\beta^{3/2}$ 求根与 1D 离散动量空间格林函数数值积分/对角化差 $\le 1\%$（连续极限）；式 (4) 与数值对角化在长波近似区一致；$C_L$ 标度误差 $\le 10^{-12}$。
