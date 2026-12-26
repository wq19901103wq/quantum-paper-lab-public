# Macchiavello 的 Bell 态纯化与收敛域

**完整仿真复现。** 原式和原初态下，a 可以先降，二次函数 f 非减。只要一个分量超过一半，迭代就收敛到正文指出的纯态。图 1 给定初态的 22 个标记中心全部超差。另一组初态能解释整张图，属于事后推断，作者未确认。式 (7) 的严格不等式有取等例，式 (9) 所在的驻点为鞍点。下文将这些差异和最终收敛结论分开。

[原文 v1](https://arxiv.org/pdf/quant-ph/9807074v1) · [源包](https://arxiv.org/src/quant-ph/9807074v1) · [原判据](results/macchiavello-qpa-convergence-20261220/protocol.md) · [补充判据](results/bell-trajectories-20261226/protocol.md) · [实算值](results/bell-trajectories-20261226/metrics.json) · [逐点差](results/bell-trajectories-20261226/curves.csv)

![按图注和推断初值分别计算的十轮轨迹](results/bell-trajectories-20261226/comparison.png)

图中圆圈与星号为原图标记中心，线为按整数轮次算出的 a 和 f。左图按正文和图注，右图只用于定位差异。

## 原条件与结果

稳定 ID `arxiv:quant-ph/9807074`，采用第 1 页式 (1)–(5) 的 Bell 顺序 Φ⁺、Ψ⁻、Ψ⁺、Φ⁻。每次取两份独立同分布的 Bell 对角态，旋转后双侧受控非门，保留目标两位测量相同的分支。无门噪声、训练、筛选或替代目标。未找到作者作图程序。原文比较同一态的 a 与 f，无其他算法基线。

| 原文主张与位置 | 判据或原值 | 实算与差值 | 判断 |
|---|---|---|---|
| 第 1 页式 (1)–(5)，四个输出权重与成功概率 | 100 组四比特演化，最大绝对差 ≤10⁻¹⁴ | 旧计算 1.4433×10⁻¹⁵，新计算 1.1103×10⁻¹⁵ 以下 | 支持 |
| 第 2 页图例与第 3 页图 1，a 首步下降而 f 增加 | 初始 0.57、0.41、0.01、0.01 | a 从 0.57 到 0.513114，差 −0.056886。f 从 0.0252 到 0.026217，差 +0.001017。十步 f 均增加 | 支持。原图坐标另列 |
| 第 2 页，a>1/2 时 f 单调，目标为唯一吸引子 | 原抽样 5,000 次，违背数为 0。网格检查非减和收敛 | 原抽样 0 次违背。网格 1,540 点单步下降 0，取等 20，非固定点两步严格增加 1,539/1,539。a 首步下降 510 点 | 支持非减与最终收敛，严格单步说法有例外 |
| 第 2 页，a 或 b 过半趋向 Φ⁺，c 或 d 过半趋向 Ψ⁺ | 每类 1,540 个初值，非目标权重和 ≤10⁻¹²，限 4,096 步 | 四类各 1,540/1,540，错向或未到达 0，最慢 16 步 | 支持 |
| 第 3 页，四个分量均小于一半时不能越界 | 式 (10)、(11) 误差限 10⁻¹⁴，越界 0 | 旧抽样最大差 5.56×10⁻¹⁶ 以内。全网格恒等式有理数差 0，严格小于半数的 5,263 个状态越界 0 | 支持 |

[首次达到精度的轮数分布](results/bell-trajectories-20261226/rounds.csv)包含原本在目标上的两点，第 0 步达标。分母 40 的全部 12,341 种分拆中，另有 918 个最大分量恰为一半者，单步后仍有最大分量等于一半。网格只作有限模拟，连续区域的依据见下文。

## 图 1 的初值和原图点

从源包 fig1proof.eps 的矩形边框和 M17、M18 读取[标记原点](results/bell-trajectories-20261226/vertices.csv)。每轴长 5,054 个绘图单位，横跨 10 轮，纵跨 0 至 1。允许横纵各 1 个绘图单位，含端点与符号定位舍入。横坐标最大差 0.8 单位。虚线的平滑插值没有当作额外轮次。

| 量 | 第 0 步原图 | 图注实算 | 实算减图 | 第 1 步原图 | 图注实算 | 实算减图 |
|---|---:|---:|---:|---:|---:|---:|
| a | 0.550059 | 0.570000 | +0.019941 | 0.508508 | 0.513114 | +0.004606 |
| f | 0.016027 | 0.025200 | +0.009173 | 0.017016 | 0.026217 | +0.009201 |

按图注两条线均为 0/11，最大绝对差分别为 0.09793、0.20214 左右。此前程序只生成前六轮，未读取原图。现在检查到第十轮。正文对首步变化的描述仍然成立。

已看过原图后，用百分之一网格的全部 176,851 个非负归一初值，只对第 0 步的 a 和 f 加限制。四个候选都有 a=0.55、b=0.42。当 (c,d) 取 (0,0.03) 或其交换时，后续只符合 6/20。取 (0.01,0.02) 或其交换时，后续均为 20/20，连同第 0 步为 22/22。最大纵差为 0.594 和 0.702 个绘图单位以内。交换 c 和 d 在第一步后给出同一状态，所以原图不能区分它们。未将反推结果充当原初值下的逐点成功。

## 等号与驻点

- **式 (7)、(8) 的严格形式有反例。** 令 (a,b,c,d)=(3/4,1/4,0,0)，前三个 f 为 1/4、1/4、8/17。原文在讨论边界时已写 g(0,0)=0，后文把整个 R 都写成严格增加。旧随机抽样几乎碰不到这条边。
- **式 (9) 的数值仍未通过。** 印数为 0.205122，独立二分得 0.2051227438492708，差 +7.43849×10⁻⁷，大于原限 5×10⁻⁷。未改用截位。按 x=c−d、y=c+d，驻点条件为 x=0 和式 (9)，正文在 c=d 处写成 y=0。二阶导数为 −1 与 24(y−1/2)²+1，交叉项为零。后一项在根处约为 3.08686。唯一内驻点是鞍点，与正文的极小值说法矛盾。

**收敛为何仍成立。** 沿用[已有两步论证](../qec/DEJMPS_CONVERGENCE_COMPARISON.md)。写 s=a+b，p=s²+(1−s)²。在 a>1/2 内，式 (10) 保证 A>1/2，且

    f(A,B)/f(a,b) = [s²+(c−d)²]/p²
    s−p = (1−s)(2s−1) ≥ 0
    2g = p²−s²−(c−d)² ≤ 0

单步相等仅当 c=d=0。只要此时 a<1，下一态 D=2ab>0，随后严格增加。f 有上界 1，因此趋向某个正极限。由归一单纯形紧致，任一聚点以及它的一步、两步像都取得该极限。极限为正排除了 a=1/2，故上述取等条件只允许聚点 (1,0,0,0)。这避免依赖式 (9) 的极值分类。b>1/2 时第一步 A>1/2。交换 a 与 c、b 与 d 得到另两类。若四分量均小于一半，式 (10)、(11) 及对称式给出四个输出仍严格小于一半，逐步保持。

## 运行范围与复跑

- 旧 [映射和随机抽样](results/macchiavello-qpa-convergence-20261220/run.json)来自本地 `ff3e258c3`、[公开 `12877e16f`](https://github.com/wq19901103wq/quantum-paper-lab-public/commit/12877e16f)，本次重跑 metrics.json 与 comparison.csv 均逐字节一致。旧程序用同向 X 轴旋转后重排标签，注释误写 Y 轴。新计算直接用相反的 X 轴旋转，按原标签投影各纯态分量后求混合，不重排。两步论证沿用本地 `50aebd2a0`、[公开 `2cce113b4`](https://github.com/wq19901103wq/quantum-paper-lab-public/commit/2cce113b4)。
- 本次 `control-bell-trajectories` 的[脚本](scripts/bell_trajectories.py)、[测试](tests/test_bell_trajectories.py)、[运行配置和文件散列](results/bell-trajectories-20261226/run.json)。在 directions/control 目录使用 Python 3.11.15、NumPy 1.26.4、SciPy 1.12.0、Matplotlib 3.7.2。默认读归档坐标，末两行从源包提取。

~~~sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MPLBACKEND=Agg
out=$(mktemp -d)
.venv/bin/python -B scripts/bell_trajectories.py --output "$out/metrics.json" --plot
.venv/bin/python -B -m unittest discover -s tests -p 'test_bell_trajectories.py'
.venv/bin/python -B -m unittest discover -s tests -p 'test_macchiavello_qpa_convergence.py'
curl -fsSL https://arxiv.org/src/quant-ph/9807074v1 -o "$out/source.tar"
.venv/bin/python -B scripts/bell_trajectories.py --source "$out/source.tar" --output "$out/original/metrics.json" --plot
~~~
