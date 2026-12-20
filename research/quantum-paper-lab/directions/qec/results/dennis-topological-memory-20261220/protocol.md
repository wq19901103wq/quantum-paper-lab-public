# Topological quantum memory 对照协议

2026-12-20。登记并复算 Eric Dennis, Alexei Kitaev, Andrew Landahl, John Preskill，[Topological quantum memory](https://doi.org/10.1063/1.1499754)，Journal of Mathematical Physics 43, 4452 (2002)；arXiv:quant-ph/0110143v1。依据 [arXiv 全文](https://arxiv.org/abs/quant-ph/0110143) 中的公式与图表复算。

## 物理模型与主指标

- **物理模型**：环面与平面 Kitaev 表面码稳定子、同调非平凡环路与独立比特翻转/相位翻转噪声下的 syndrome 恢复。
- **复现范围**：核对式 (4)–(5) 环面/平面码参数（$n=2L^2,k=2,d=L$ 与 $n=L^2+(L-1)^2,k=1,d=L$）及稳定子对易性；在 $L=3$ 环面码上穷举全部 $2^{18}=262144$ 个错误模式，比较最小重量解码与最优（最大似然同调类）解码成功率；核对完美 syndrome 下独立 $X/Z$ 噪声散列界 $h_2(p_c)=1/2$。
- **主指标**：原文结论：完美 syndrome 最优恢复阈值约 11%（散列界 $p_c=0.110028$），严格下界 1.14%；小规模码上最优解码优于最小重量解码。
- **允许偏差**：解析恒等式与矩阵谱/保真度对照容差 $10^{-9}$ 至 $10^{-12}$；原文约数按其给出精度比较。无训练、抽样或选模。
