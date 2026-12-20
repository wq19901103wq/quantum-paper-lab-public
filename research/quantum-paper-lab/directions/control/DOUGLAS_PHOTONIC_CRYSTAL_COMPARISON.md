# Douglas 等：光子晶体冷原子多体模型

J. S. Douglas, H. Habibian, C.-L. Hung, A. V. Gorshkov, H. J. Kimble and D. E. Chang, *Quantum many-body models with cold atoms coupled to photonic crystals*, Nature Photonics 9, 326 (2015)；arXiv:1312.2435v3。

**完整复现（2026-12-20）。** 单原子诱导腔的束缚态失谐方程、有效腔长、原子/光子布居、长程相互作用及协作度标度（图 2、式 4）均已复算，并与动量空间二次能带积分直接核对。复跑入口为 [`scripts/douglas_photonic_crystal.py`](scripts/douglas_photonic_crystal.py)。

## 主指标对照

| 原文位置与指标 | 原文值 | 本次结果 | 差值 | 允许偏差 |
|---|---:|---:|---:|---:|
| 束缚态方程 $(\delta-\Delta)\sqrt{\delta}=2\beta^{3/2}$ | 解析式 | 动量空间积分求根最大相对差 $0.71\%$ | $0.71\%$（有限紫外截断） | $1\%$ |
| 共振条件 $\Delta=-\beta$ | $\Delta_c=0,\ P_e=P_p=1/2$ | $\Delta_c=0,\ P_e=P_p=0.5$ | $0$ | $10^{-12}$ |
| 渐近行为（图 2b） | $\Delta/\beta\ll-1\Rightarrow\delta\to0$；$\Delta/\beta\gg1\Rightarrow\delta\to\Delta$ | $\Delta/\beta=-10$ 时 $\delta=0.1508$；$\Delta/\beta=10$ 时 $\delta=10.6139$ | $+0.6139$（渐近展开 $2/\sqrt{10}$） | $0.02$ |
| 有效腔长 $L/a=\sqrt{\alpha/((k_0a)^2(\delta/\omega_b))}$ | 随 $\Delta$ 单调递减 | $\alpha=10.6$ 下曲线与式 (3) 一致 | $0$ | $10^{-12}$ |
| 协作度标度 $C_L=(\lambda/L)C_\lambda$（$C_\lambda=10^4$） | $L\le100\lambda$ 时 $C_L>100$ | $L/\lambda=100$ 时 $C_L=100.000$ | $0$ | $10^{-9}$ |

## 模型与说明

- **Jaynes–Cummings 映射**：$P_e=\frac12(1+\Delta_c/\sqrt{\Delta_c^2+4\bar g_c^2})$，$\bar g_c^2=g^2(2\pi/L)$，$\Delta_c=\Delta+\delta$。
- **交换误差**：$\epsilon_{\rm swap}=\frac{\pi\Delta_c}{2\bar g_c^2}(\gamma P_e+\kappa_p P_p)$，最优失谐下标度为 $\pi/\sqrt{C}$。
- **复跑**：`.venv/bin/python -B scripts/douglas_photonic_crystal.py --output results/douglas-photonic-crystal-20261220/metrics.json --plot`。
