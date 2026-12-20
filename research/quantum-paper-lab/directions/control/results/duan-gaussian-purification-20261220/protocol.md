# Entanglement purification of Gaussian continuous variable quantum states 对照协议

2026-12-20。登记并复算 Lu-Ming Duan, G. Giedke, J. I. Cirac, P. Zoller，[Entanglement purification of Gaussian continuous variable quantum states](https://doi.org/10.1103/PhysRevLett.84.4002)，Physical Review Letters 84, 4002 (2000)；arXiv:quant-ph/9912017v2。依据 [arXiv 全文](https://arxiv.org/abs/quant-ph/9912017) 中的公式与图表复算。

## 物理模型与主指标

- **物理模型**：m 对双模压缩真空总激发数 QND 投影到 $d_j=\binom{j+m-1}{j}$ 维最大纠缠态 $|j\rangle$，权重 $f_j^{(m)}=\binom{j+m-1}{j}$；弱损耗下双侧符合投影 $j_A=j_B=j$；级联腔交叉 Kerr QND 测量。
- **复现范围**：复算纯态蒸馏概率分布、平均输出纠缠与每对效率、纠缠提升概率、损耗下 $p'_j=p_j e^{-(\eta_A+\eta_B)\tau j}$ 的产率变化，以及式 (9) QND 测量时间窗。
- **主指标**：原文渐近结论：$m\to\infty$ 时以单位概率达到 $mE(|\Psi\rangle)$ 的最优效率；式 (9) 参数 $\chi/2\pi=0.1$ MHz、$\kappa/2\pi=4$ MHz、$\gamma/2\pi=100$ MHz、$g=100$、$r=1$ 时 $T\sim8$ ns 可行。
- **允许偏差**：解析恒等式与矩阵谱/保真度对照容差 $10^{-9}$ 至 $10^{-12}$；原文约数按其给出精度比较。无训练、抽样或选模。

2026-12-20 更正公式说明。旧记录的 j+1 仅在 m=2 成立，脚本按全部 m 个模式的弱分拆计数。指标和容差未变。
