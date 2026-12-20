# Entanglement of Formation of an Arbitrary State of Two Qubits 对照协议

2026-12-20。登记并复算 William K. Wootters，[Entanglement of Formation of an Arbitrary State of Two Qubits](https://doi.org/10.1103/PhysRevLett.80.2245)，Physical Review Letters 80, 2245 (1998)；arXiv:quant-ph/9709029v1。依据 [arXiv 全文](https://arxiv.org/abs/quant-ph/9709029) 中的公式与图表复算。

## 物理模型与主指标

- **物理模型**：双量子比特密度矩阵自旋翻转 $\tilde\rho=(\sigma_y\otimes\sigma_y)\rho^*(\sigma_y\otimes\sigma_y)$ 与 $R=\sqrt{\sqrt\rho\tilde\rho\sqrt\rho}$ 本征值。
- **复现范围**：复算式 (7)–(10) 纯态/混态并发度与形成纠缠闭式 $E(\rho)=\mathcal E(C(\rho))$，在 12 组随机秩 1–4 双比特混态上检验 360 个随机纯态分解均满足凸顶下界（式 21），并以数值优化验证平均纠缠收敛于闭式。
- **主指标**：原文公式：$C(\rho)=\max(0,\lambda_1-\lambda_2-\lambda_3-\lambda_4)$，$E(\rho)=\mathcal E(C(\rho))$；任意分解的平均纠缠不小于该闭式。
- **允许偏差**：解析恒等式与矩阵谱/保真度对照容差 $10^{-9}$ 至 $10^{-12}$；原文约数按其给出精度比较。无训练、抽样或选模。

## 2026-12-20 复核说明

抽样按脚本固定种子执行，原记录中“无抽样”的表述有误。原判据保留，实算范围见[本次对照](../../WOOTTERS_EOF_COMPARISON.md)。
