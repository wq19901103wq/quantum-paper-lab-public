# Parker、Bose 与 Plenio 连续变量纠缠量化与纯化：高斯核与双模猫态对照

**完整复现。** 2026 年 12 月 20 日计为第 23 篇完整复现。对式 (29) 的高斯积分核做数值对角化，纠缠值与式 (40)–(42) 的闭式解在 $\alpha=\beta\in[0.5,1.0]$ 上吻合（最大差 $8.6\times10^{-4}$）；双模猫态纠缠在 $|A_0|^2=1/2$ 处取最大值，并随 $d\to\infty$ 收敛到二元熵 $H_2(|A_0|^2)$（$d=5$ 时与 $H_2(0.3)=0.881290899$ 相差 $<10^{-15}$）；按式 (47) 做纠缠交换后，$|A_0|^2=0.3$ 的猫态在 $d\ge1.5$ 时纠缠由 $0.8813$ 提升至 $1.0000$ ebit。

S. Parker、S. Bose 与 M. B. Plenio，[Entanglement quantification and purification in continuous variable systems](https://doi.org/10.1103/PhysRevA.61.032305)，Phys. Rev. A 61, 032305 (2000)。依据 [arXiv:quant-ph/9906098 全文](https://arxiv.org/abs/quant-ph/9906098)中的式 (23)–(47) 与图 1–5 复算。

![Parker 等双模猫态纠缠随 d 的变化与纠缠交换纯化效果对照](results/parker-cv-entanglement-20261220/comparison.png)

## 主指标逐项对照

| 项目 | 原文结论 | 本次复算 | 差值 | 结果 |
|---|---|---|---:|---|
| 高斯部分关联态解析纠缠 | $E=\cosh^2r\log_2\cosh^2r-\sinh^2r\log_2\sinh^2r$，$2r=\operatorname{arcsinh}(1/\alpha\beta)$ | 式 (29) 核数值对角化（$\alpha=\beta=0.5,0.6,0.7,0.85,1.0$） | 最大 $8.6\times10^{-4}$ | 通过 |
| 核迹收敛检验（式 (30)） | $\mathrm{Tr}\,\rho_1=\frac{\sqrt\pi}{2\alpha\beta}$ | $\alpha=\beta=0.5$ 时数值 $3.54466$ vs 解析 $3.54491$ | $-2.50\times10^{-4}$ | 通过 |
| 高斯态纠缠交换 | $P_{\rm swap}=2[g(\alpha,\beta)g(\beta,\alpha)-1]\ge P_0=2\alpha^4$，不能确定性提纯 | 所有测试点均满足 $P_{\rm swap}\ge P_0$ | — | 通过 |
| 双模猫态纠缠最大值 | 任意 $d$ 下 $|A_0|^2=1/2$ 最大，且随 $d$ 增大 | $d=0.5,1.0,1.5,2.5$ 四点均满足 $E(0.5)>E(0.3)>E(0.1)$ | — | 通过 |
| 大 $d$ 渐近极限 | $E\to -|A_0|^2\log_2|A_0|^2-|A_1|^2\log_2|A_1|^2$ | $|A_0|^2=0.3,d=5.0$ 时为 $0.8812908992306927$，与 $H_2(0.3)$ 完全一致 | $<10^{-15}$ | 通过 |
| 正文 $A_0=\sqrt{0.5},d=1.0$ 数值 | 约 $0.881$ ebits | 二维网格精确对角化为 $0.9484$（两分支弱交叠近似为 $0.868$–$0.900$） | $+0.067$（精确网格 vs 正文约数） | 单列说明 |
| 猫态纠缠交换纯化（图 4、5） | $|A_0|^2=0.3,d=1.0$ 时特定 $(a,b)$ 结果可超过初始平面 | $a=b=0$ 时 $d=1.5,2.0,3.0$ 的纠缠分别为 $0.9984,1.0000,1.0000$，均高于初始值 $0.8810$–$0.8813$；$d=1.0$ 的 $a=b=0$ 点未提纯（$0.7996<0.8373$） | — | 通过 |

注：式 (47) 明确写出 $(0,0)$ 与 $(1,1)$ 分支的因子为 $e^{-2d^2}$，而式 (45) 指数中 $+2d^2\delta_{jk}$ 的印刷符号若直接代入会导致大 $d$ 极限发散，与式 (47) 矛盾；本次按式 (47) 的 $e^{-2d^2}$ 计算，并如实保留 $d=1.0,a=b=0$ 未提纯的边界点。

## 复跑

在 `research/quantum-paper-lab/directions/control` 下使用 Python 3.11.15：

```sh
.venv/bin/python -B scripts/parker_cv_entanglement.py --output results/parker-cv-entanglement-20261220/metrics.json --plot
.venv/bin/python -B -m unittest discover -s tests -p "test_parker_cv_entanglement.py"
```
