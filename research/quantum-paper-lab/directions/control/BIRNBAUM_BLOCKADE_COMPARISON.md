# 双偏振腔的光子阻塞能复现到哪一步？

[原文](https://doi.org/10.1038/nature03804) · [图 2b](https://www.nature.com/articles/nature03804/figures/2) · [补充 PDF](https://authors.library.caltech.edu/api/records/ev7p1-k4c06/files/nature03804-s1.pdf/content) · [事先约定](results/birnbaum-blockade-2005-20261213/protocol.md) · [结果](results/birnbaum-blockade-2005-20261213/metrics.json)

Birnbaum 等的铯原子双偏振腔能谱与表 I 全部吻合。四个零延迟关联点通过三个。加入双折射和光阱后仍有反聚束，但计算值从 0.035 **升至** 0.054，论文从约 0.03 **降至** 0.02。该修正的效果尚未复现。

## 能谱和稳态

按补充式 (1)–(2) 保留 F=4、F′=5 的 9+11 个态，用 QuTiP 的 Clebsch–Gordan 系数将循环跃迁归一。对各总激发数 n 分开求能谱，单位为 g₀。真空层有 9 个零态。n=1、2 分别有 29、49 个态和 13、23 个能量组。表 I 非负支 19 行，加上按原文对称性得到的负支一共 36 组，简并度全部相同，最大绝对差 0.000427，小于 0.0005。[逐组对照](results/birnbaum-blockade-2005-20261213/levels.csv)

从 ±1 单激发峰到最近的双激发能量，双光子失谐均为 0.5857864376269051，与补充第 1 页的 2−√2 差 2.22×10⁻¹⁶。首个非零双光子共振的单光子失谐为 0.258199。是否真的抑制第二个光子，还要解驱动耗散稳态。

以空腔共振光子数 0.05 驱动 y 模，收集 z 模。下标 yz 指入射与出射偏振，分子是同一路输出的 ⟨n_z(n_z−1)⟩，分母为 ⟨n_z⟩²。x 为以 g₀ 归一的探针失谐。泊松值为 1。按文中印刷值末位的一半判定，未在峰附近重选点。

| 原文位置和模型 | x | 原文 g²(0) | 仿真 | 仿真减原文 | 容差 | 结果 |
|---|---:|---:|---:|---:|---:|---|
| 图 2b，补充第 3 页简并 | −1 | ≈0.03 | 0.034983 | +0.004983 | 0.005 | 刚通过 |
| 补充式 (3)、图 2 和第 3 页 | −1 | 0.02 | 0.053929 | +0.033929 | 0.005 | 超差 |
| 补充图 1 和第 2 页理想强耦合 | −1 | ≈0.002 | 0.001610 | −0.000390 | 0.0005 | 通过 |
| 同上 | +1 | ≈0.002 | 0.001610 | −0.000390 | 0.0005 | 通过 |

固定原子 Lindblad 方程中每个跳跃算符保持或翻转同一宇称 (m+n_z+e) mod 2，e 为原子激发数。只解左右宇称相同的密度矩阵元，用稀疏 LU 或分块预条件 GMRES，再检查完整主方程残差。总激发上限 2、3、4 逐级计算，最后两级均值、二阶阶乘矩、g² 的最大相对变化为 1.27×10⁻⁵ 以内。四点均满足事先规定的收敛条件。两次运行的三份 CSV 一致。[稳态明细](results/birnbaum-blockade-2005-20261213/steady.csv) · [小空间与完整求解对照](tests/test_birnbaum_blockade.py)

## 透射吻合，关联为何超差？

[事后排查计划](results/birnbaum-blockade-2005-20261213/diagnostic-plan.md) · [逐点数据](results/birnbaum-blockade-2005-20261213/figure2.csv)

同组[另一篇理论稿](https://arxiv.org/abs/quant-ph/0507065v1)的图 6 对有限时延问题采用 z≤2、y≤1，驱动为 0.21。这里只借用光子数上限，保留原驱动 0.05 和总激发数上限 4。补充图 2 红线在 −1 插值得到 g²≈0.02261，透射 T≈0.06160，和正文近似值分开比较。

| 光子上限 | g²(0) | T | 相对原图 g² 的差 |
|---|---:|---:|---:|
| 仅总激发数 ≤4 | 0.05393 | 0.06049 | +0.03131 |
| 再限 z≤2、y≤1 | 0.02268 | 0.06029 | +0.00006 |
| 放开到 z≤2、y≤2 | 0.05439 | 0.06049 | +0.03177 |

只将 y 模上限从 1 放到 2，平均光子数变化约 0.3%，二阶阶乘矩却增至约 2.4 倍。用 Poppler 提取补充图 2 红线的原折点，不平移或重新缩放。半线宽取 |Δlog₁₀g²|≤0.0355、|ΔT|≤0.00164。

| 模型 | 关联通过点 | 关联绝对对数差中位数 / 最大 | 透射通过点 | 透射绝对差中位数 / 最大 |
|---|---:|---:|---:|---:|
| 总激发数 ≤4 | 0/101 | 0.30879 / 0.84864 | 88/88 | 0.000234 / 0.001579 |
| 再限 z≤2、y≤1 | 101/101 | 0.00790 / 0.03027 | 88/88 | 0.000188 / 0.001637 |

![补充图 2 透射与关联对照](results/birnbaum-blockade-2005-20261213/figure2.png)

附加上限可解释这条曲线的量级，但同一限制使简并、理想两组分别降至 0.01862、0.00082，均超差。无法据此确定作者稳态仿真的真实上限。保留收敛解作主结果。未比较全部同偏振频谱、时延和实验点击记录。

## 来源与复跑

K. M. Birnbaum 等，Nature 436, 87–90 (2005)。通读 Caltech 记录 ev7p1-k4c06 的四页补充，查看第 1–3 页图表和 Nature 图 2 图注。主文 PDF 入口返回 HTML，另一入口限流，本轮未取得完整主文 PDF。另读理论稿注 [20] 的偏振定义和图 6。[源包](https://arxiv.org/src/quant-ph/0507065v1)含 TeX、EPS。查过 Crossref、Caltech、DataCite、GitHub 的 DOI、题名、预印本号及 cesium、QuTiP 组合。未确认作者仿真代码。两个公开候选 [Cavity-Blockade](https://github.com/GiacomoGasparotto/Cavity-Blockade/tree/0253ef570e07826555d307cb768268b518038d30) 和 [另一独立实现](https://github.com/sahasra-sivakumar/Cavity-Blockade-A-way-to-make-photons-interact/tree/5616e6224f32012e70715ccd2952f4ef95c3a412) 采用单模两能级，不能保留这里的简并组。采用 [QuTiP](https://qutip.readthedocs.io/en/stable/guide/dynamics/dynamics-master.html) 与 SciPy 自行组装双模系统。

[求解器](scripts/birnbaum_blockade.py) · [原图读数](scripts/read_birnbaum_figures.py)。从 quantum-paper-lab 根目录运行，使用 Python 3.11、QuTiP 5.3.1、NumPy 1.26.4、SciPy 1.12.0、Matplotlib 3.7.2，PATH 中需有 pdftocairo（本次为 26.06.0）。脚本默认读取 references/kimble/fulltext/ev7p1-k4c06/nature03804-s1.pdf，SHA256 记录在结果中。缺失时从页首补充 PDF 链接下载至该路径。运行约 68 秒。

```sh
directions/control/.deps/bk98/bin/python -m unittest discover -s directions/control/tests -p test_birnbaum_blockade.py
python3 scripts/run_experiment.py control-birnbaum-blockade --output /tmp/replicate-birnbaum-2005
```
