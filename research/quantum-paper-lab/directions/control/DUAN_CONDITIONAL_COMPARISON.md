# Duan–Kimble 偏振点击逐前缀条件分布

本报告沿用 [DUAN_CLICKS_COMPARISON](DUAN_CLICKS_COMPARISON.md) 与 [DUAN_GHZ_COUNTS_COMPARISON](DUAN_GHZ_COUNTS_COMPARISON.md) 的原文核对和对称集体矩阵元，不重做基础仿真。复跑和模型约定见[协议](results/duan-conditional-20261218/protocol.md)；逐点归档入口为 [comparison.csv](results/duan-conditional-20261218/comparison.csv) 与 [metrics.json](results/duan-conditional-20261218/metrics.json)。

## 模型及不同条件下的论文参照

原文式 (5)–(6) 的初始占据符号为 g。第 m 步占据标记为 (N−m,k,m−k)。h、v 集体矩阵元分别为 sqrt((N−m)(k+1)) 与 sqrt((N−m)(m−k+1))。递推条件是每一步均已成功产生一个光子；每一前缀的两分支按总范数归一。模型取等同原子、均匀耦合、无损、无偏振旋转，不含每步发生率、效率、暗计数、多光子或退相干。

[DUAN_PATHS_COMPARISON](DUAN_PATHS_COMPARISON.md) 中论文条件二项式参照为 C(N,k)/2^N。本报告模型则保留集体增强矩阵元并条件于每步单光子成功，假设不同，不能把两者差异解释成原模型的绝对率差。仅末步 m=N 对照；逐 k 二项值、模型值及“本次减论文值”已逐项列入 CSV。部分数值例子：

| N | 论文二项值（k=0…N） | 本模型值 | 本次减论文值 |
|---:|---|---|---|
| 2 | 1/4, 1/2, 1/4 | 各为 1/3 | 1/12, -1/6, 1/12 |
| 3 | 1/8, 3/8, 3/8, 1/8 | 各为 1/4 | 1/8, -1/8, -1/8, 1/8 |
| 4 | 1/16, 1/4, 3/8, 1/4, 1/16 | 各为 1/5 | 11/80, -1/20, -7/40, -1/20, 11/80 |
| 5 | 1/32, 5/32, 5/16, 5/16, 5/32, 1/32 | 各为 1/6 | 13/96, 1/96, -7/48, -7/48, 1/96, 13/96 |

对 N=6…10 同样逐 k 输出；每项取本模型 1/(N+1) 减论文 C(N,k)/2^N，完整数值见 CSV。原文没有逐前缀的保真度、纯度或熵数值。

## 分布为何不同

固定点击深度 m 及水平数 k，一条记录的范数平方含共同因子 N!/(N−m)! 和集体增强因子 k!(m−k)!。后者乘顺序数 C(m,k) 恰为 m!，于是各 k 等权。若每条顺序等权才会得到二项式。第 m 步的两支范数平方和 (N−m)(m+2) 与 k 无关，所以逐步归一与同一深度统一归一相符。

## 逐记录检验及混态

对 N=2…10 的 282 个 (N,m,k) 组合，先按分支概率递推，再用原有 [duan_clicks.py](scripts/duan_clicks.py) 独立回放 4079 条前缀（包含各自空记录）。记录与对应 Dicke 态及同组首条记录的保真度距 1 的最大绝对偏差为 4.45×10⁻¹⁶ 以下。固定 m,k 的每条记录条件态均为对应 Dicke 态，保真度为 1；每一步先归一 h/v 分支，逐前缀检查 k 分布对 1/(m+1) 的最大偏差，容差 1e-10。保真度误差按绝对值计算。固定 m,k 忘记顺序后纯度为 1、熵为 0；只给定 m 而不读偏振时纯度为 1/(m+1)、熵为 ln(m+1) nats。程序和单测覆盖以上量及末步二项差。

## 限制与复跑

结果限于理想逐步条件成功模型，不能推出绝对点击率，也不解释 DUAN_PATHS_COMPARISON 所述模型差异来源。五原子绝对成功率的论文值 0.00019 与[按正文公式算得的 0.00017442](DUAN_COMPARISON.md)仍差 −0.00001558。

从 control 目录运行：

```sh
outdir="$(mktemp -d)/duan-conditional"
python3 -B scripts/duan_conditional.py --output "$outdir/metrics.json"
python3 -B -m unittest discover -s tests -p test_duan_conditional.py
```

输入文件：DUAN_COMPARISON.md、DUAN_PATHS_COMPARISON.md、DUAN_CLICKS_COMPARISON.md、DUAN_GHZ_COUNTS_COMPARISON.md、scripts/duan_clicks.py、scripts/duan_dicke.py、scripts/duan_conditional.py、tests/test_duan_conditional.py、results/duan-conditional-20261218/protocol.md。
