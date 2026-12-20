# Adesso–Serafini–Illuminati 连续变量体系中的极值纠缠与混度（Phys. Rev. A 70, 022318；arXiv:quant-ph/0402124）判据

## 原文模型与主指标
- 双模高斯态标准形（式 9–14，真空辛本征值 $\nu_i\ge1$）：$a=1/\mu_1,b=1/\mu_2$，相关块 $C=\mathrm{diag}(c_+,c_-)$，全局与边际纯度满足 $\mu\ge\mu_1\mu_2$。
- 主对照：
  1. 式 (62)–(64) GMEMS（$c_\pm=\pm\sqrt{1/(\mu_1\mu_2)-1/\mu}$）与式 (67) GLEMS 闭式系数；直接用 $|i\Omega\sigma|$ 与 $|i\Omega\sigma^{T_B}|$ 求辛谱，验证 GLEMS 满足 $\nu_-=1,\nu_+=1/\mu$，并与 Adesso–Illuminati (2005) 式 (33) 的 $\lambda=+1$ 分支交叉核对。
  2. 表 I 与图 4：按全局纯度 $\mu$ 划分非物理区（$\mu<\mu_1\mu_2$ 或 $\mu>\mu_1\mu_2/(\mu_1\mu_2+|\mu_1-\mu_2|)$）、可分态区（$\mu\le\mu_1\mu_2/(\mu_1+\mu_2-\mu_1\mu_2)$）、共存区（至 $\mu_1\mu_2/\sqrt{\mu_1^2+\mu_2^2-\mu_1^2\mu_2^2}$）与仅纠缠态区；对称情形（$\mu_1=\mu_2$）式 (70) 上限为 1。
  3. 式 (71) 热噪声衰减 $\sigma(t)=e^{-\Gamma t}\sigma_r+(1-e^{-\Gamma t})\sigma_{n,n}$：初始纯双模压缩真空（$r=1$）在 $\Gamma t=1.2$ 后 $\tilde\nu_->1$（解析临界点 $\Gamma t=\ln[(1+2n_{\rm th}-e^{-2r})/(2n_{\rm th})]\approx1.1520$）。
  4. 式 (88)–(89) 平均对数负性 $\bar E_N=(E_N^{\max}+E_N^{\min})/2$ 与相对误差 $\delta\bar E_N=(E_N^{\max}-E_N^{\min})/(E_N^{\max}+E_N^{\min})$，并核对式 (91) 的 $E_N^{\min}$ 闭式。
- 结果选取规则：固定解析模型与矩阵对角化，不依赖抽样或选模。

## 允许偏差
- GLEMS 谱与式 (13) 最大误差 $\le10^{-10}$；与 Adesso 2005 交叉核对差 $\le10^{-8}$；式 (91) 闭式差 $\le10^{-10}$；式 (71) 纠缠猝死阈值附近单调跨越 $\tilde\nu_-=1$。

## 限制
- 预印本 v3 式 (90) 的 $E_N^{\max}$ 印刷闭式在所测参数点给出负括号或非物理值，故 $E_N^{\max}$ 直接由式 (62)–(64) 的协方差矩阵计算；式 (91) 的 $E_N^{\min}$ 闭式与数值结果一致到 $10^{-15}$。
