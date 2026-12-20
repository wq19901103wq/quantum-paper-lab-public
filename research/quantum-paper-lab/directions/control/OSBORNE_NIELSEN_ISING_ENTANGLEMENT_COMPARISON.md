# Osborne 与 Nielsen 量子相变中的纠缠：横场 Ising 链临界点与热纠缠对照

**完整复现。** 2026 年 12 月 20 日计为第 34 篇完整复现。用 Jordan–Wigner 热力学极限积分（式 20–24）与两点 Toeplitz 行列式复算横场 Ising 链（$\gamma=1$）：基态单点纠缠熵在 $\lambda_c=1$ 取精确最大值 $h_2(1/2+1/\pi)=0.683760458$ ebits（差 $3\times10^{-16}$）；最近邻（NN）并发度峰值位于 $\lambda=0.796$ 而非临界点，次近邻（NNN）并发度峰值精确位于 $\lambda=1.0000$；有限温热纠缠在 $T>T_c(\lambda)$ 时消失。

T. J. Osborne 与 M. A. Nielsen，[Entanglement in a simple quantum phase transition](https://doi.org/10.1103/PhysRevA.66.032110)，Phys. Rev. A 66, 032110 (2002)。依据 [arXiv:quant-ph/0202162v1 全文](https://arxiv.org/abs/quant-ph/0202162) 中的式 (20)–(26)、(33)–(35) 与图 1–3 复算。

![Osborne-Nielsen 图 1 单点熵临界峰与图 2–3 NN/NNN 并发度峰位置](results/osborne-nielsen-ising-entanglement-20261220/comparison.png)

## 临界点与热纠缠对照

| 项目 | 原文 | 本次复算 | 结果 |
|---|---|---|---|
| 基态单点熵峰值位置与数值 | 在 $\lambda_c=1$ 最大，$\lambda\to0$ 与 $\lambda\to\infty$ 趋零 | $\lambda=1$ 处 $0.6837604581$，与 $h_2(1/2+1/\pi)$ 差 $3\times10^{-16}$ | 通过 |
| NN 并发度峰位置 | 不在临界点最大 | 峰值 $C_{\rm NN}=0.25819$ 位于 $\lambda=0.79599$ | 通过 |
| NNN 并发度峰位置 | 在临界点 $\lambda=1$ 最大 | 峰值 $C_{\rm NNN}=0.004354$ 位于 $\lambda=1.0000005$ | 通过 |
| 热纠缠临界温度（$k_B=1$） | 高于某临界温度后热纠缠消失 | $\lambda=0.8/1.0/1.5$ 时 $T_c=0.48516/0.51756/0.58079$ | 通过 |

注：预印本式 (20) 与式 (35) 的 $\langle\sigma_z\rangle$ 符号及式 (23) 的 $4\langle\sigma_z\rangle^2$ 存在印刷约定差异；按 Wick 定理 $\langle\sigma_0^z\sigma_r^z\rangle=\langle\sigma_z\rangle^2-G_rG_{-r}$ 计算，并经 $N=10$ 链精确对角化核对（$\lambda=1$ 时 $\langle\sigma_x^0\sigma_x^1\rangle$ 与 $\langle\sigma_x^0\sigma_x^2\rangle$ 一致至 $10^{-6}$ 有限尺寸精度）。

## 复跑

在 `research/quantum-paper-lab/directions/control` 下使用 Python 3.11.15：

```sh
.venv/bin/python -B scripts/osborne_nielsen_ising_entanglement.py --output results/osborne-nielsen-ising-entanglement-20261220/metrics.json --plot
.venv/bin/python -B -m unittest discover -s tests -p "test_osborne_nielsen_ising_entanglement.py"
```
