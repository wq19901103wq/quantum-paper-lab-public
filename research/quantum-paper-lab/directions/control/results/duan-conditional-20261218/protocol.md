# 复跑协议：Duan–Kimble 条件偏振前缀分布

## 原文、来源与已有检索

原文：L.-M. Duan、H. J. Kimble, “Efficient Engineering of Multiatom Entanglement through Single-Photon Detections,” Physical Review Letters 90, 253601 (2003)，正式版第 3–4 页式 (5)–(6)，预印本 quant-ph/0301164v1；[DOI](https://doi.org/10.1103/PhysRevLett.90.253601)，[预印本](https://arxiv.org/abs/quant-ph/0301164)。知识索引稳定 ID：duan-comparison、duan-clicks-comparison、duan-ghz-counts-comparison。原文与作者代码检索已记于 [DUAN_COMPARISON.md](../../DUAN_COMPARISON.md)：按题名、DOI、编号及相关关键词检索，未确认作者代码或可直接运行实现。

复用 scripts/duan_clicks.py 和 scripts/duan_dicke.py 的对称子空间集体矩阵元及振幅递推约定，也沿用 DUAN_CLICKS_COMPARISON.md、DUAN_GHZ_COUNTS_COMPARISON.md 的已运行结果。本次只延续逐前缀统计，采用正交 Dicke 基上的对角概率聚合，不重做基础仿真。

## 模型、原值出处与差异

原文初始占据符号为 g，初态 |g>^N；第 m 步状态标记 (N−m,k,m−k)，对应 g、0、1 占据。由式 (5)–(6) 的对称集体跃迁，h、v 矩阵元分别为 sqrt((N−m)(k+1)) 和 sqrt((N−m)(m−k+1))。已知每一步恰有一个成功光子、均匀耦合、无损、无偏振旋转。每个前缀先按两分支总范数归一，然后递推概率。对同一前缀的 h/v 两分支概率比由矩阵元平方给出；对所有记录聚合可得下一个 m,k 分布。其用途是此条件模型内的概率，不是逐步成功率或绝对制备率。

原文比较基线见 [DUAN_PATHS_COMPARISON.md](../../DUAN_PATHS_COMPARISON.md)：条件二项参照 C(N,k)/2^N。该路径计数条件与本模型的逐步单光子成功条件及集体增强矩阵元不同。仅在末步 m=N 对每个 k 输出二项值、本次值和差（定义为本次减论文值）；不得据此称绝对率差。原文该路径对照表已有的数值不被本计算重释为逐前缀原文结果。本地模型自身的解析基线为每个 m 上均匀 1/(m+1)，不冒称论文数值。原文没有逐前缀态保真度、混态纯度或熵数据。

## 指标、预算、选择和容差

全量范围 N=2…10，m=0…N，k=0…m。输出聚合概率、记录数、Dicke 态保真度及绝对误差、每个前缀概率对均匀基线的最大偏差；另列固定 m,k 忘记顺序与固定 m 不读偏振两种粗粒化的纯度和 von Neumann 熵（nats），以及末步二项值和逐 k 差值。结果不挑选。

实现使用 Python 3 标准库，按集体矩阵元平方归一两个分支后递推聚合概率；再用 duan_clicks.forward 枚举全部 2^m 条记录，独立比较每条条件态、范数及同一水平计数的顺序。无旋转时向量仅有一个非零坐标，混合密度矩阵为对角阵，程序按各坐标的模方和计算本征值、纯度与熵；无训练、随机数、参数搜索。绝对容差 1e-10。测试逐记录偏差、保真度绝对误差、均匀分布、纯度、熵、末步二项差。

## 复跑命令

在 research/quantum-paper-lab/directions/control 目录执行；下列 JSON/CSV 只写入 mktemp 创建的系统临时目录，-B 禁止生成 pycache：

```sh
outdir="$(mktemp -d)/duan-conditional"
python3 -B scripts/duan_conditional.py --output "$outdir/metrics.json"
python3 -B -m unittest discover -s tests -p test_duan_conditional.py
```

脚本同步生成同目录 comparison.csv，LF 换行。结果归档入口为 results/duan-conditional-20261218/；本轮输入文件为 DUAN_COMPARISON.md、DUAN_PATHS_COMPARISON.md、DUAN_CLICKS_COMPARISON.md、DUAN_GHZ_COUNTS_COMPARISON.md、scripts/duan_clicks.py、scripts/duan_dicke.py，以及本协议、脚本、单测和中文报告。适用条件仅为以上理想对称条件；真实损耗、探测条件和绝对发生率均未建模。
