# 单原子激光在两种偏振下的光子数和零延迟关联

Boozer 等的[预印本 v2 第 V 节](https://arxiv.org/pdf/quant-ph/0309133v2#page=13)用 32 个铯原子态和两个三维光场实现了 288 维量子跳跃仿真。本次按照文中常相位模型，计算了图 12c、d 全部 99 个顶点的稳态，还在两个泵浦强度下实际运行了随机量子跳跃。**非零泵浦下的 97 个预测都高于原图，图 13、14 的零延迟关联偏低。** 图 12c、d 及两条关联曲线均未达标。

![图12两条原文理论线、双模稳态、量子跳跃交叉检查及偏差](results/boozer-modes-20261216/comparison.png)

## 图 12 的比较

[第 15 页原图](https://arxiv.org/pdf/quant-ph/0309133v2#page=15)的两条绿色线是仿真目标。红、蓝实验点不参与比较。用图内刻度标定 PDF 路径坐标，保留全部顶点。取 I₄=13，x=7I₃/(9I₄)，θ=π/2。比较双偏振平均 (nₐ+nᵦ)/2，沿用[原四能级对照](BOOZER_RECYCLING_COMPARISON.md)的纵轴满幅 2% 判据，本图为 0.000118005。每条线须所有点通过。下列位置为各自偏差最大处，差值均为本次减原文。

| 子图 | 通过数 | x | 原文读数 | 本次稳态 | 差值 |
|---|---:|---:|---:|---:|---:|
| 12c | 1/51 | 0.460040 | 0.00433127 | 0.01713628 | +0.01280501 |
| 12d | 1/48 | 2.349362 | 0.00451036 | 0.02355734 | +0.01904698 |

两图只有 x=0 时相符。此时 g₃ 真空子空间没有光子，磁场仍可使各磁子能级间发生进动。表中精度用于重算差值，原图未给出完整小数。[逐点数据](results/boozer-modes-20261216/comparison.csv)中 four_level 按四能级正文将 e₄→g₃ 的衰减率降至 7%，列出单模光子数作为参照。288 维模型保留原分支率，不再乘这个经验因子。

## 两种算法给出的光子数

三个无量纲速率 g、κ、γ 之比为 16∶4.2∶2.6。按[比较约定](results/boozer-modes-20261216/protocol.md)，采用同一哈密顿量、两个腔漏光和十二个自发跃迁通道。无跳跃演化保持 nₐ+nᵦ+1(F=3)，将状态空间分成 18、50、82、78、46、14 维六块。每个跳跃通道将一块送到唯一的目标块。从固定扇区内的初态出发，块间不会产生相干项。对各块积分无跳跃传播，再用 GMRES 解带迹约束的稳态方程。各点代回原主方程的最大逐元素残差为 5.58×10⁻¹³。θ=0 时两个基态流形各有一个无光暗态，残差均小于 2.1×10⁻¹⁵。

另对图 13、14 指定的泵浦值，用无跳跃生存概率抽取等待时间，再按各通道的跳跃率抽取事件。每档 16 条独立轨迹，先演化 1,024/γ，再统计 16,384/γ。两路漏光总数除以 4κ 和计时长度，得到每模平均光子数。标准误按 16 条轨迹间的变动估算。

| x | 稳态 | 量子跳跃均值 | 均值标准误 | 跳跃减稳态，单位为标准误 |
|---:|---:|---:|---:|---:|
| 0.17 | 0.01249717 | 0.01246035 | 0.00009956 | −0.37 |
| 0.83 | 0.01932426 | 0.01943852 | 0.00010240 | +1.12 |

两条计算路径共用物理设定和通道，因此这项对照只能检验数值求解。两档的跳跃预算由本地指定，不能推断作者每个顶点的采样时长。

## 图 13、14 的零延迟关联

下表仅比较正文概述。[图 13d、14d 的逐点对照](BOOZER_DELAY_COMPARISON.md)显示，图 14d 理论蓝线零点约为 0.882，与正文的 0.6 不同。

[第 16 页正文](https://arxiv.org/pdf/quant-ph/0309133v2#page=16)给出的两个近似值分别为 0.3 和 0.6。固定图 12 的参数，沿用式 (17)，假定探测不区分偏振且两模等效率。以任一路腔光子跳跃后的混合态为条件初态，按量子回归定理求关联。未经平滑的零时值还用总光子数的二阶阶乘矩独立核对。按两图图注用标准差 5 ns 的高斯核卷积，积分步数加倍时变化不超过 2.2×10⁻⁹。

| 图 | x | 原文约值 | 未平滑 | 平滑后 | 平滑后减原文 |
|---|---:|---:|---:|---:|---:|
| 13 | 0.17 | 0.3 | 0.159705 | 0.161700 | −0.138300 |
| 14 | 0.83 | 0.6 | 0.238423 | 0.240962 | −0.359038 |

两点均超出半个末位 0.05。光子数统一乘常数可以改变强度，但同一常数会在归一化关联中消掉，无法同时消除以上两类差距。这里没有用跳跃符合计数重建整条时延曲线，也未计算图 12e、f 的运动模型。

## 输入来源与未确定的参数

沿用[模型与公开代码检索](BOOZER_LASER_COMPARISON.md)及[磁子能级的矩阵元](BOOZER_DARK_COMPARISON.md)。以预印本编号查 GitHub README 未找到作者程序。原文引用 Tan 的 Quantum Optics Toolbox，未给出运行脚本。对照[同版排版源包](https://arxiv.org/src/quant-ph/0309133v2)与正文，式 (15) 的重复 x 标签按 z 分量读，式 (16) 按同 F 驱动处理。用 [Steck 的铯 D₂ 数据图 2](https://steck.us/alkalidata/cesiumnumbers.pdf#page=25)估计磁子能级漂移。0.75 G 是赝磁场峰值，将它当成均匀磁场作用于四组能级、零失谐和按各跃迁的 Clebsch–Gordan 系数归一化都是本地约定。缺少作者的实际光移、场和失谐配置，不能将差距归为单一因素。没有按图调整这些值。

## 复跑方法

在 control 目录运行。仿真使用 Python 3.11.15、NumPy 1.26.4 和 SciPy 1.12.0，绘图另用 Matplotlib 3.11.2。下列主脚本读取随库的[论文坐标](results/boozer-modes-20261216/reference.csv)及[逐轨迹计数](results/boozer-modes-20261216/jumps.csv)。后两条可从原 PDF 和固定种子独立重建输入。不同线性代数库可能影响浮点末位及随机轨迹。

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
python3 -B scripts/boozer_modes.py --output replay/boozer-modes/metrics.json
python3 -B -m unittest discover -s tests -p test_boozer_modes.py
python3 -B scripts/plot_boozer_modes.py replay/boozer-modes
pdftocairo -svg -f 15 -l 15 boozer.pdf replay/boozer-modes/page15.svg
python3 -B scripts/read_boozer_modes.py replay/boozer-modes/page15.svg replay/boozer-modes/reference.csv
python3 -B scripts/sample_boozer_modes.py --output replay/boozer-modes/jumps.csv
```

原文 PDF 的 SHA-256 为 `f50fb999435516128eaf34eb0ea7cf3d975e83ed6f1e58b376956566fd6c67d2`。读取程序按 Poppler 26.06.0 导出的路径和颜色定位，若版本差异导致无法匹配，可直接使用随库坐标。[指标与误差](results/boozer-modes-20261216/metrics.json) · [运行说明](results/boozer-modes-20261216/run.json) · [源程序](scripts/boozer_modes.py) · [测试](tests/test_boozer_modes.py)
