# Simon 连续变量 Peres–Horodecki 判据：相空间镜像反射与不变量条件对照

**完整复现。** 2026 年 12 月 20 日计为第 32 篇完整复现。在 $[x,p]=i$（真空方差 $1/2$）单位制下复算式 (14)/(34) 的可分协方差矩阵不变量条件、标准形不等式 $4(ab-c_1^2)(ab-c_2^2)\ge(a^2+b^2)+2|c_1c_2|-1/4$ 以及对易算符 $\hat X,\hat Y$ 总方差下界 $4$；在 500 组随机物理双模高斯态上与部分转置最小辛本征值判据逐点对照，判定完全一致。

R. Simon，[Peres-Horodecki separability criterion for continuous variable systems](https://doi.org/10.1103/PhysRevLett.84.2726)，Phys. Rev. Lett. 84, 2726 (2000)。依据 [arXiv:quant-ph/9909044v1 全文](https://arxiv.org/abs/quant-ph/9909044) 中的式 (10)–(19)、(28)、(34) 与定理复算。

![Simon 不变量判据与 PPT 辛本征值散点对照及对易算符总方差下界](results/simon-peres-horodecki-cv-20261220/comparison.png)

## 判据等价性与下界核对

| 项目 | 原文 | 本次复算 | 结果 |
|---|---|---|---|
| Simon 不变量条件 vs PPT | 高斯态可分 $\iff$ 部分转置后满足测不准关系（$\tilde\nu_{\min}\ge1/2$） | 500 组随机物理双模态（含 20 组非局域分束器+压缩纠缠态）判定 100% 一致 | 通过 |
| 标准形条件 | $4(ab-c_1^2)(ab-c_2^2)\ge(a^2+b^2)+2\|c_1c_2\|-1/4$ | 100 组标准形矩阵与式 (34) 不变量形式完全等价 | 通过 |
| $\det C\ge0$ 引理 | $\det C\ge0$ 的双模高斯态必可分 | 300 组可分态最小总方差 $5.4176\ge4$ | 通过 |
| 对易算符 $\hat X=\hat x_1+\hat p_1+\hat x_2+\hat p_2,\hat Y=\hat x_1-\hat p_1-\hat x_2+\hat p_2$ | $[\hat X,\hat Y]=0$，可分态总方差 $\ge4$ | 对易子为 $0$；TMSV 在 $r=0$ 时取等号 $4.0000$，$r>0$ 时 $>4$ | 通过 |

## 复跑

在 `research/quantum-paper-lab/directions/control` 下使用 Python 3.11.15：

```sh
.venv/bin/python -B scripts/simon_peres_horodecki_cv.py --output results/simon-peres-horodecki-cv-20261220/metrics.json --plot
.venv/bin/python -B -m unittest discover -s tests -p "test_simon_peres_horodecki_cv.py"
```
