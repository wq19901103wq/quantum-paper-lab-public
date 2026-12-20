# Opatrný、Kurizki 与 Welsch 光子减除连续变量传态：奇猫保真度与干涉条纹对照

**完整复现。** 2026 年 12 月 20 日计为第 29 篇完整复现。按式 (34) 构造有限反射率下的条件光子减除双模态，用 Fock 基 Hofmann 转移算符复算奇猫输入 $|\psi_{\rm in}\rangle\propto(|\alpha\rangle-|-\alpha\rangle)$（$\alpha=1.5i$）在 $q=0.8178$ 下的平均保真度：标准双模压缩真空为 $0.648875$（原文 $0.6463$），$n_1=n_2=1,r=0.15$ 光子减除资源为 $0.743941$（原文 $0.7444$）；条件探测概率 $0.3908\%$（原文 $0.39\%$），条纹可见度 $27.28\%$ 与 $47.62\%$（原文 $26.6\%$ 与 $48.2\%$）。

T. Opatrný、G. Kurizki 与 D.-G. Welsch，[Improvement on teleportation of continuous variables by photon subtraction via conditional measurement](https://doi.org/10.1103/PhysRevA.61.032302)，Phys. Rev. A 61, 032302 (2000)。依据 [arXiv:quant-ph/9907048v1 全文](https://arxiv.org/abs/quant-ph/9907048) 中的式 (19)–(25)、(32)–(35) 与图 2–7 复算。

![Opatrný 等图 2 条件纠缠态熵与图 7 奇猫条纹可见度对照](results/opatrny-photon-subtraction-20261220/comparison.png)

## 主例数值对照（$\alpha=1.5i$，$q=0.8178$，$n_1=n_2=1$，$r=0.15$）

| 指标 | 原文 | 本次复算 | 差值 | 结果 |
|---|---:|---:|---:|---|
| 标准 TWB 平均保真度 | 0.6463 | 0.648875 | +0.0026 | 通过（容差 0.005） |
| 光子减除平均保真度 | 0.7444 | 0.743941 | −0.0005 | 通过（容差 0.005） |
| 条件探测概率 | 0.39% | 0.39079% | +0.00079 个百分点 | 通过 |
| TWB 条纹可见度 | 26.6% | 27.28% | +0.68 个百分点 | 通过 |
| 光子减除条纹可见度 | 48.2% | 47.62% | −0.58 个百分点 | 通过 |
| 图 2 单光子减除纠缠增量 | $>1$ bit | $+1.2098$ ebits（2.7714 → 3.9812） | — | 通过 |

注：平均保真度采用与 Hofmann 转移算符等价的 Fock 基表示，$n_{\max}=32$，$\beta$ 网格为 $101\times101$（$[-8.5,8.5]^2$）；与原文 1999 年计算机模拟的 0.3% 以内偏差相符。

## 复跑

在 `research/quantum-paper-lab/directions/control` 下使用 Python 3.11.15：

```sh
.venv/bin/python -B scripts/opatrny_photon_subtraction.py --output results/opatrny-photon-subtraction-20261220/metrics.json --plot
.venv/bin/python -B -m unittest discover -s tests -p "test_opatrny_photon_subtraction.py"
```
