# Wootters 双量子比特形成纠缠：自旋翻转并发度闭式与凸顶最优性对照

**完整复现。** 2026 年 12 月 20 日计为第 35 篇完整复现。复算式 (7)–(10) 自旋翻转并发度 $C(\rho)=\max(0,\lambda_1-\lambda_2-\lambda_3-\lambda_4)$ 与形成纠缠闭式 $E(\rho)=\mathcal E(C(\rho))$：在 12 组随机秩 1–4 双比特混态上检验 360 个 Haar 随机纯态分解，平均纠缠均不小于闭式（凸顶下界违背量为 $0$），并以 $U(4)$ 数值优化验证平均纠缠收敛于闭式，最大差 $1.25\times10^{-8}$。

W. K. Wootters，[Entanglement of Formation of an Arbitrary State of Two Qubits](https://doi.org/10.1103/PhysRevLett.80.2245)，Phys. Rev. Lett. 80, 2245 (1998)。依据 [arXiv:quant-ph/9709029v1 全文](https://arxiv.org/abs/quant-ph/9709029) 中的式 (1)–(10)、(21) 复算。

![Wootters 形成纠缠 E(C) 曲线](results/wootters-eof-20261220/comparison.png)

## 闭式与最优性核对

| 项目 | 原文 | 本次复算 | 结果 |
|---|---|---|---|
| 纯态极限 | Bell 态 $C=1,E=1$；乘积态 $C=0,E=0$ | $C_{\rm Bell}=1.000000000000$，$C_{\rm prod}=0.0$ | 通过 |
| 凸顶下界（式 21） | 任意纯态分解的平均纠缠 $\ge\mathcal E(C(\rho))$ | 12 组随机混态 × 30 个随机分解，违背量为 $0$ | 通过 |
| 闭式可达性（式 9） | 存在平均纠缠恰为 $\mathcal E(C(\rho))$ 的最优分解 | $U(4)$ 参数化数值优化与闭式最大差 $1.25\times10^{-8}$ | 通过 |

## 复跑

在 `research/quantum-paper-lab/directions/control` 下使用 Python 3.11.15：

```sh
.venv/bin/python -B scripts/wootters_entanglement_of_formation.py --output results/wootters-eof-20261220/metrics.json --plot
.venv/bin/python -B -m unittest discover -s tests -p "test_wootters_entanglement_of_formation.py"
```
