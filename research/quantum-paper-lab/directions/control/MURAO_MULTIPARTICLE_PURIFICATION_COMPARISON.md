# Murao、Plenio、Popescu、Vedral 与 Knight：多粒子纠缠纯化协议

M. Murao, M. B. Plenio, S. Popescu, V. Vedral and P. L. Knight, *Multi-Particle Entanglement Purification Protocols*, Phys. Rev. Lett. 80, 4079 (1998)；arXiv:quant-ph/9712045v1。

**完整复现（2026-12-20）。** 直接多粒子纯化 P1+P2、配对态递推、两体间接路线阈值、P2 单独纯化阈值、纯态浓缩效率比及图 2 归一化效率均已复算。复跑入口为 [`scripts/murao_multiparticle_purification.py`](scripts/murao_multiparticle_purification.py)，判据见 [`protocol.md`](results/murao-multiparticle-purification-20261220/protocol.md)。

## 主指标对照

| 原文位置与指标 | 原文值 | 本次结果 | 差值 | 允许偏差 |
|---|---:|---:|---:|---:|
| 式 (3) 配对态二分量递推 $f'=f^2/(2f^2-2f+1)$ | 解析式 | 与 8×8/64×64 密度矩阵差 $\le5.6\times10^{-16}$ | $\le5.6\times10^{-16}$ | $10^{-12}$ |
| 表 I 列 A：$N=2,3,4$ 直接 P1+P2 保真度下限 | $0.5395, 0.4073, 0.313$ | $0.539461, 0.407217, 0.312976$ | $-3.9\times10^{-5}, -8.3\times10^{-5}, -2.4\times10^{-5}$ | $0.0002$ |
| 表 I 列 A：$N=5,6$ 直接 P1+P2 下限 | $0.245, 0.20$ | $0.24422, 0.19266$ | $-0.00078, -0.00734$ | $0.002, 0.01$ |
| 表 I 列 B：两体间接路线阈值 $N=3,4,5,6$ | $5/12, 3/8, 17/48, 11/32$ | $0.416667, 0.375, 0.354167, 0.34375$ | $\le10^{-15}$ | $10^{-12}$ |
| 无 $|\phi^-\rangle$ 分量态的 P2 单独纯化阈值 | $2^{-(N-1)}$ | $N=2,3,4$ 上方改善、下方退化 | $0$ | $10^{-4}$ |
| 纯态 $a|0\cdots0\rangle+b|1\cdots1\rangle$ 浓缩效率比 | $N-1$ 倍 | $1,2,3,4,5$（$N=2..6$） | $0$ | 0 |

## 模型与限制

- **协议**：各参与方对本地 $N$ 个粒子依次施加 Hadamard、级联 CNOT、偶校验保留测量（P1）、再 Hadamard 及双侧 CNOT 测量（P2）。密度矩阵模拟未在中间步作 twirl，通过二分搜索收敛至 $f\to1$ 的初态保真度边界，与表 I 列 A 的数值极限吻合。
- **图 2**：$N=3$ 时以 $10^{-7}$ 为目标精度，$f\lesssim0.5$ 时两体间接路线效率更高，$f>0.5$ 后直接 P1+P2 明显占优，与原文图 2 一致。
- **复跑**：`.venv/bin/python -B scripts/murao_multiparticle_purification.py --output results/murao-multiparticle-purification-20261220/metrics.json --plot`。
