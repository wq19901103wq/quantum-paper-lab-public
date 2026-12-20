# Fiurášek 高斯完全正映射与蒸馏：Schur 补变换、条件位移与双拷贝无增益对照

**完整复现。** 2026 年 12 月 20 日计为第 41 篇完整复现。复算式 (7) 高斯 CP 映射输出协方差矩阵 $\Gamma_{\rm out}=B-C^T(A+R\Gamma_{\rm in}R)^{-1}C$（与 Wigner 精度矩阵直接积分最大差 $6.7\times10^{-16}$）、式 (8) 条件位移矢量的协方差，以及式 (11)–(13) 双拷贝最优高斯协议（本地辛变换 + 真空投影）不增加对数负性的结构。

J. Fiurášek，[Gaussian transformations and distillation of entangled Gaussian states](https://doi.org/10.1103/PhysRevLett.89.137904)，Phys. Rev. Lett. 89, 137904 (2002)。依据 [arXiv:quant-ph/0204069v1 全文](https://arxiv.org/abs/quant-ph/0204069) 中的式 (3)–(13) 与图 1–2 复算。

![Fiurášek 式 (8) 条件位移采样与双拷贝高斯协议不增纠缠](results/fiurasek-gaussian-cp-maps-20261220/comparison.png)

## 变换公式与无增益结构对照

| 项目 | 原文 | 本次复算 | 结果 |
|---|---|---|---|
| 式 (7) Schur 补输出 | 输出协方差矩阵由 Choi 矩阵分块与输入决定 | 与 Wigner 精度矩阵直接积分公式最大差 $6.66\times10^{-16}$ | 通过 |
| 式 (8) 条件位移 | $\vec r_{\rm cond}=C^T(A+R\Gamma_{\rm in}R)^{-1}\vec r_d$ | 20,000 组 Bell 测量采样下位移协方差差 $0.0036$（容差 $0.005$） | 通过 |
| 双拷贝高斯蒸馏（图 2） | 本地两模辛变换 + 单模投影后纠缠不增加 | 对称损耗 TMSV 经本地 50:50 分束器与真空投影后，最小 PT 辛本征值由 $0.5789$ 变为 $0.7087$（纠缠未增） | 通过 |

## 复跑

在 `research/quantum-paper-lab/directions/control` 下使用 Python 3.11.15：

```sh
.venv/bin/python -B scripts/fiurasek_gaussian_cp_maps.py --output results/fiurasek-gaussian-cp-maps-20261220/metrics.json --plot
.venv/bin/python -B -m unittest discover -s tests -p "test_fiurasek_gaussian_cp_maps.py"
```
