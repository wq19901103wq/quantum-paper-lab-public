# Gutiérrez 等：非相干与相干噪声的误差和伪阈值

M. Gutiérrez, C. Smith, L. Lulushi, S. Janardan and K. R. Brown, *Errors and pseudo-thresholds for incoherent and coherent noise*, arXiv:1605.03604v1 (2016)。

**完整复现（2026-12-20）。** 四类物理信道的 $\chi$ 矩阵与三种误差度量、Steane $[[7,1,3]]$ 码在理想与带噪综合征提取下的逻辑过程矩阵幂次结构、以及表 X–XIII 的伪阈值均已复算。复跑入口为 [`scripts/gutierrez_pseudo_thresholds.py`](scripts/gutierrez_pseudo_thresholds.py)。

## 主指标对照

| 原文位置与指标 | 原文值 | 本次结果 | 差值 | 允许偏差 |
|---|---:|---:|---:|---:|
| 表 VI 物理 RZC：$\chi_{0z}=i\theta,\chi_{zz}=\theta^2/2,r=\theta^2/6,D_\diamond=\theta/2$ | 解析式 | 精确公式误差 $\le10^{-12}$ | $\le10^{-12}$ | $10^{-12}$ |
| Steane 逻辑信道首阶幂次（表 VI、VIII） | 对角 $\theta^4$、非对角 $\theta^3$ | 完美与带噪 EC 均呈 $\chi_{0z}=O(\theta^3),\chi_{zz}=O(\theta^4)$ | 幂次一致 | — |
| 图 6 标度 $D_\diamond\propto r^{3/4}$ | 指数 $3/4$ | 指数比 $0.703$（$\theta=0.01$） | $-0.047$ | $0.1$ |
| 表 X ADC 伪阈值（$r,D_{\rm tr},D_\diamond$） | $4.8,7.7,9.10\times10^{-4}$ | $4.39,7.05,8.77\times10^{-4}$ | $-8.5\%,-8.4\%,-3.6\%$ | $12\%$ |
| 表 XII RZC 伪阈值（$r,D_{\rm tr},D_\diamond$） | $7.92,39.8,39.8\times10^{-3}$ | $8.01,42.7,42.8\times10^{-3}$ | $+1.1\%,+7.3\%,+7.5\%$ | $12\%$ |
| 表 XIII RHC 伪阈值（$r,D_{\rm tr},D_\diamond$） | $4.3,28.5,27.7\times10^{-3}$ | $4.43,29.4,29.1\times10^{-3}$ | $+3.0\%,+3.3\%,+5.2\%$ | $12\%$ |
| RZC 距离伪阈值与保真度伪阈值之比 | 约 5 倍 | $5.35$ 倍 | $+0.35$ | $[4,6]$ |
| 表 XII RZC/PCa 保真度伪阈值 | $49.5\times10^{-3}$ | $49.27\times10^{-3}$ | $-0.47\%$ | $5\%$ |

## 模型、方法与限制

- **物理层**：对振幅阻尼、$\pi/8$ 轴去极化、绕 $Z$ 轴与绕 $H$ 轴相干过转分别构造 Kraus 算符，精确计算归一化 Pauli 基下的 $\chi$ 矩阵、150 个 Bloch 球面点的平均迹距离及钻石距离。
- **逻辑层**：用 7 比特 Steane 码与 6 个综合征辅助比特做纯态仿真，对全部 64 个综合征扇区做完整 Pauli 恢复解码（而非仅投影到零综合征子空间，避免丢弃非零综合征分支的概率），核对相干噪声下非对角 $\theta^3$ 项与对角 $\theta^4$ 项的来源。
- **伪阈值**：由表 III、V、VII、IX 的首阶系数（逻辑层列以 $10^{-3}$ 为单位）解析求交点，复现了保真度伪阈值与距离伪阈值相差约 5 倍、Pauli twirl（PCa）严重高估相干噪声伪阈值等核心结论。逐门噪声调度细节在原文引文 [19] 中，绝对系数随门数标度变化，已单列说明。
- **复跑**：在 `directions/qec` 下运行 `.venv/bin/python -B scripts/gutierrez_pseudo_thresholds.py --output results/gutierrez-pseudo-thresholds-20261220/metrics.json --plot`。
