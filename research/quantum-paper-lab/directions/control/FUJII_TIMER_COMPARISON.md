# Fujii 与 Nakajima 图 11 的计时任务

**总容量 4/4 项在 ±1 内。逐延迟的相关系数平方有 198/404 点在 ±0.02 内，短延迟处的低估与后段高估部分抵消。**

[计算约定](results/fujii-timer-20261215/protocol.md) · [逐点差值](results/fujii-timer-20261215/comparison.csv) · [完整指标](results/fujii-timer-20261215/metrics.json) · [运行记录](results/fujii-timer-20261215/run.json) · [程序](scripts/fujii_timer.py) · [测试](tests/test_fujii_timer.py)

## 对照条件

[附录 A1 及图 11](https://arxiv.org/pdf/1602.08159v2#page=15)。沿用式 (16) 六比特全连接模型，J/Δ=1，h/Δ=0.5，τΔ=1。每对无序自旋独立抽取均匀耦合，范围为 ±J/2。每步清除第一比特后注入纯态，输入在第 500 步从 0 变为 1。每步等分十段，V=1、2、5、10 取相应段末的 (1+Zᵢ)/2。

每个延迟 d 的目标只在第 500+d 步为 1。10 个随机系统各用 5 条训练和 5 条测试轨迹，每条 800 步。原文同时写了前 400 步洗出及 400 至 800 的窗口，本地取 401 至 800。训练时合并 2,000 行，用带截距的最小二乘，截断 10⁻¹⁵。初态分布未明，取 Haar 纯态，基础种子 160208159，不选优。

按测试轨迹分别计算 Pearson 相关系数平方，先平均五次，再平均十个系统。按 V 逐组对照，无额外基线。图 11a 取 0 至 100，逐点绝对差不超过 0.02。图 11b 按 0 至 300 共 301 项求和，绝对差不超过 1。

模型与实现检索沿用[六比特 NARMA 实验](FUJII_NARMA_COMPARISON.md)和[储备池对照](FUJII_RESERVOIR_COMPARISON.md)。复用 [fujii_narma.py](scripts/fujii_narma.py) 的量子演化。短序列另用 64 维密度矩阵逐步核对。不把本地随机实例视作论文使用的同一批系统。

## 总容量和曲线形状

| V | 图 11b | 仿真 | 差值 | 图 11a 符合点数 | 最大绝对差及延迟 |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 5.124909 | 5.254520 | +0.129611 | 69/101 | 0.467666（1 步） |
| 2 | 11.126500 | 11.093457 | -0.033043 | 57/101 | 0.442322（6 步） |
| 5 | 29.133258 | 29.027910 | -0.105348 | 31/101 | 0.337062（23 步） |
| 10 | 53.885097 | 52.949177 | -0.935920 | 41/101 | 0.287594（43 步） |

![四组延迟曲线的论文值与本地仿真](results/fujii-timer-20261215/comparison.png)

例如 V=1、延迟 1 步时，相关系数平方由论文的 0.827875 降至 0.360209，差 −0.467666。延迟增大后，本地曲线的尾部高于原图。各组总容量都随 V 增加，不能据此推断每个延迟下的预测精度都吻合。

[原图坐标](results/fujii-timer-20261215/reference.csv)来自 PDF 第 15 页。图 11a 读四条粗实线，264 个原顶点离整数网格的最大偏差约 0.01241 步。共线段按直线补回中间的整数延迟。图 11b 从误差棒路径末端读取均值折线。没有把细线或误差棒端点当成均值。

## 复跑

在本方向目录用 Python 3.11 运行。仿真使用 NumPy 1.26.4，作图另用 Matplotlib。

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
python3 -m unittest discover -s tests -p 'test_fujii_timer.py'
python3 scripts/fujii_timer.py --output replay/fujii-timer/metrics.json
```

如需独立读图，准备上述版本的 paper.pdf，SHA256 为 `55965c4e2fcfaad29aa2183e31e0e9f0c975105be699d4c39b00c30ac9e40671`。使用 Poppler 26.06 和[读图程序](scripts/read_fujii_timer.py)，与归档比较。用 Matplotlib 运行[绘图程序](scripts/plot_timer_recycling.py)。

```sh
pdftocairo -svg -f 15 -l 15 paper.pdf page.svg
python3 scripts/read_fujii_timer.py page.svg replay/fujii-timer/reference.csv
cmp replay/fujii-timer/reference.csv results/fujii-timer-20261215/reference.csv
python3 scripts/plot_timer_recycling.py replay/fujii-timer/comparison.csv replay/fujii-timer/comparison.png
```
