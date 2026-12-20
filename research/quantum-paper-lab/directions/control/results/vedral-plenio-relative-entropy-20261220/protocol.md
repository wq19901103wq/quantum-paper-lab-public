# Vedral–Plenio 纠缠度量与纯化（Phys. Rev. A 57, 1619；arXiv:quant-ph/9707035）仿真判据

## 原文模型与主指标
- 度量：量子相对熵纠缠 $E_R(\sigma)=\min_{\rho\in\mathcal D}S(\sigma\|\rho)$（自然对数与比特并列）与 Bures 度量纠缠 $E_B(\sigma)=\min_{\rho\in\mathcal D}(2-2F(\sigma,\rho))$。
- 解析核对项：
  1. 纯态 $|\psi\rangle=\alpha|00\rangle+\beta|11\rangle$：$E_R=-\alpha^2\ln\alpha^2-(1-\alpha^2)\ln(1-\alpha^2)$；$E_B=4\alpha^2(1-\alpha^2)\le E_R$（式 42、45–46）。
  2. 四个双比特例子（式 54–72）：$\sigma_1,\sigma_2,\sigma_3,\sigma_4$ 的闭式 $E_R$ 与最接近可分态 $\rho_i$。
  3. Werner 态下界（式 73）：$E_R(W_F)\ge F\ln F+(1-F)\ln(1-F)+\ln 2$（$F\ge1/2$；$F\le1/2$ 为 0），与 Wootters 形成纠缠 $E_F$ 严格不等式（图 2）。
  4. 任意可分双比特态与 PPT 判据（Peres–Horodecki）一致性。
- 数值方法：以式 (47)–(49) 的可分态谱分解/梯度搜索参数化，用凸优化（PPT 半正定约束 + 自然参数凸锥投影 / SLSQP 多初值）求最小相对熵，检验与闭式解一致。
- 基线：Wootters 双比特形成纠缠 $E_F$、PPT 可分判据、Bures 保真度闭式。

## 允许偏差
- 闭式与数值优化最大绝对差 $\le 10^{-5}$；Werner 态 $E_F-E_R>0$（除 $F=1/2,1$）且下界违背量 $\le 10^{-8}$；可分态最优 $E_R\le10^{-6}$。
