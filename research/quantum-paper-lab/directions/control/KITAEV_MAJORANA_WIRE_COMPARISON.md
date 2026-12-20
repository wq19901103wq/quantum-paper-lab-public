# Kitaev 量子线未配对 Majorana 费米子：拓扑相判据、零模波形与指数劈裂对照

**完整复现。** 2026 年 12 月 20 日计为第 43 篇完整复现。直接对角化式 (3)–(6) 的 Majorana 二次型实反对称矩阵 $A$：核对式 (13) 体能谱与 Majorana 数 $\mathcal M=\pm1$ 的相界 $2|w|=|\mu|$；在拓扑点 $w=1,\mu=0.5,\Delta=0.8$ 上，数值零模本征矢与式 (14) 解析波形 $x_+^j-x_-^j$ 的重叠达 $1-1.3\times10^{-15}$；有限链劈裂随 $L$ 指数衰减，拟合长度 $0.9826$ 与解析 $l_0=0.9102$ 相对差 $8.0\%$（复根振荡修正）；$w=\Delta=1,\mu=0$ 时精确零模存在，平庸相无零模。

A. Yu. Kitaev，[Unpaired Majorana fermions in quantum wires](https://doi.org/10.1070/1063-7869/44/10S/S29)，Physics-Uspekhi 44, 131 (2001)。依据 [arXiv:cond-mat/0010440v2 全文](https://arxiv.org/abs/cond-mat/0010440) 中的式 (1)–(16)、(26) 复算。

![Kitaev 体能谱与有限链最低激发随链长的指数劈裂](results/kitaev-majorana-wire-20261220/comparison.png)

## 相判据与零模对照

| 参数 $(w,\mu,\Delta)$ | 原文相分类 | 本次 Majorana 数 $\mathcal M$ | 体隙 | 最低激发（$L=16$） |
|---|---|---:|---:|---:|
| $(1.0, 3.0, 0.8)$ | 平庸相（$2w<\mu$） | $+1$ | 1.0000 | $>0.5$（无零模） |
| $(1.0, 0.5, 0.8)$ | 拓扑相（$2w>\mu,\Delta\ne0$） | $-1$ | 1.4545 | $<10^{-6}$（端点零模） |
| $(1.0, -0.5, 0.8)$ | 拓扑相（$2w>|\mu|$） | $-1$ | 1.4545 | 端点零模 |
| $(1.0, 0.0, 1.0)$ | 特殊配对点（式 7） | $-1$ | 2.0000 | 精确零模（$<10^{-14}$） |

注：零模波形按式 (14) 的 1-based 位点 $j=1,\dots,L$ 取 $b'\propto\sum_j(x_+^j-x_-^j)c_{2j-1}$，与数值零模完全吻合；由于 $|x_+|=|x_-|=1/3$ 且相位非实数，有限链劈裂带奇偶振荡，指数包络长度与 $l_0=1/\ln 3=0.9102$ 一致。

## 复跑

在 `research/quantum-paper-lab/directions/control` 下使用 Python 3.11.15：

```sh
.venv/bin/python -B scripts/kitaev_majorana_wire.py --output results/kitaev-majorana-wire-20261220/metrics.json --plot
.venv/bin/python -B -m unittest discover -s tests -p "test_kitaev_majorana_wire.py"
```
