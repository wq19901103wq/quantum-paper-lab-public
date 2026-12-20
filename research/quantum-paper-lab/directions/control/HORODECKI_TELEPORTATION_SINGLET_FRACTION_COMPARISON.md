# Horodecki、Horodecki 与 Horodecki：一般传态信道、单态份额与准蒸馏

M. Horodecki, P. Horodecki, and R. Horodecki, *General teleportation channel, singlet fraction, and quasidistillation*, Phys. Rev. A 60, 1888 (1999)；arXiv:quant-ph/9807091v2。

**完整复现（2026-12-20）。** 信道—态同构下的 $f=(Fd+1)/(d+1)$ 关系、经典传态保真度极限、束缚纠缠态不超过经典极限、以及结论性滤波提升非最大纠缠纯态的单态份额均已复算。复跑入口为 [`scripts/horodecki_teleportation_singlet_fraction.py`](scripts/horodecki_teleportation_singlet_fraction.py)。

## 主指标对照

| 原文位置与指标 | 原文值 | 本次结果 | 差值 | 允许偏差 |
|---|---:|---:|---:|---:|
| 式 (29)–(30) $f=(Fd+1)/(d+1)$ | $d=2,3$ 解析关系 | 200 组 Haar 随机输入信道模拟最大差 $1.11\times10^{-16}$ | $\le1.11\times10^{-16}$ | $10^{-12}$ |
| 第 IV 节经典传态极限 | $f_{\rm cl}=2/(d+1)$ | $d=2,3,4$ 分别为 $2/3,\ 1/2,\ 2/5$ | $0$ | $10^{-12}$ |
| 第 IV 节束缚纠缠态上界 | PPT 纠缠态 $F_{\max}\le1/d$，$f_{\max}\le f_{\rm cl}$ | 三组 Horodecki $2\otimes4$ 态 PT 最小本征值 $\ge-2.7\times10^{-17}$，$f_{\max}=0.638889/0.657407/0.664141\le2/3$ | 无违背 | $10^{-10}$ |
| 式 (31)–(32) 结论性滤波 | $W=\mathrm{diag}(b,a)$，$p=2a^2b^2$，$F=f=1$ | 4 组 $a$ 值成功概率与解析式差 $0$，滤波后 $F=f=1$；未滤波 $f=\frac23(1+ab)$ 为 $0.7598/0.9282/0.9867/1$ | $\le2\times10^{-16}$ | $10^{-12}$ |

## 模型与实现说明

- **同构关系**：由 $\varrho_\Lambda=(I\otimes\Lambda)P_+$ 构造信道的 Choi 态，并对 200 个 Haar 随机单态输入直接求平均输出保真度，与 $F$ 的线性关系在机器精度内一致。
- **束缚纠缠态**：取 $b=0.2,0.5,0.8$ 的 $2\otimes4$ 边沿 PPT 纠缠态，$F_{\max}$ 相对于 $2\otimes2$ 最大纠缠态计算，验证其不超过 $d=2$ 的经典极限 $2/3$。
- **复跑**：`.venv/bin/python -B scripts/horodecki_teleportation_singlet_fraction.py --output results/horodecki-teleportation-singlet-fraction-20261220/metrics.json --plot`。
