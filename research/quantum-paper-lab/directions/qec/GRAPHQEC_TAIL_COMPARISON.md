# Hu 等 BB72 的九个噪声点

**新增 24 万次采样，三个新点中只有 0.60% 在预定范围内。合计 9 点有 5 点符合范围，本地错误率均偏高。**

[计算约定](results/graphqec-tail-20261215/protocol.md) · [逐点差值](results/graphqec-tail-20261215/comparison.csv) · [完整指标](results/graphqec-tail-20261215/metrics.json) · [运行记录](results/graphqec-tail-20261215/run.json) · [程序](scripts/graphqec_tail.py) · [测试](tests/test_graphqec_tail.py)

## 对照条件

[Hu 等表 1](https://arxiv.org/html/2502.19971v2#Sx2.T1) 仅含 p=0.005。逐点参照为作者 [full_acc_results.csv](https://github.com/Fadelis98/graphqec-paper/releases/download/initial_submission/benchmark_result_data.zip) 含表头第 7 至 15 行，SHA256 为 b1cab7acaafb7eb2b128b566cd14d606c5185910c4380b2f17e97974e40028b5。

固定 [[72,12,6]]，Z，5 轮，BP+OSD 上限 3000、阶数 10。新增 p=0.006、0.0065、0.007，每点 8 个种子 424242 至 424249，各 10000 次，批大小 25。不重抽旧点。p=0.005 只取锁定版本主种子组。无神经训练或参数搜索。

令 K 为单次的错误逻辑位数，q=ΣK/(12N)，每逻辑位每轮错误率为 (1−(1−2q)^(1/6))/2。按 K 的样本方差用一阶传播估计标准误。由作者错误块数及位数约束 K² 的总和，得到标准误上下界。沿用前次判据，绝对差小于较窄的三倍合并标准误记为范围内，大于较宽的界记为超差，之间及等号记为未定。只描述各点，不做联合显著性推断。

[原表、代码版本与低噪声对照](GRAPHQEC_BAND_COMPARISON.md) · [相邻两点](GRAPHQEC_NEIGHBOR_COMPARISON.md) · [新增采样计数](results/graphqec-tail-20261215/raw/metrics.json) · [采样配置](results/graphqec-tail-20261215/raw/run.json)

## 九个物理错误率下的每逻辑位每轮错误率

下表的原值来自发布表。论文表 1 将 p=0.005 的值舍入为 0.00665。本次比较采用未舍入的计数。版本 A 为 Stim 1.16.0、ldpc 2.4.1，B 为作者锁定的 1.15.0、2.3.6。

| p | 版本 | 作者 | 本次 | 差值 | 三倍合并标准误范围 | 判定 |
| ---: | --- | ---: | ---: | ---: | ---: | --- |
| 0.0035 | A | 0.00145992 | 0.00151719 | +0.00005727 | 0.00017403 至 0.00020380 | 范围内 |
| 0.0040 | A | 0.00242950 | 0.00263089 | +0.00020140 | 0.00022574 至 0.00026518 | 范围内 |
| 0.0045 | A | 0.00417653 | 0.00440146 | +0.00022493 | 0.00029485 至 0.00034818 | 范围内 |
| 0.0050 | B | 0.00664652 | 0.00709657 | +0.00045005 | 0.00037458 至 0.00044407 | 超差 |
| 0.0055 | B | 0.01000352 | 0.01068118 | +0.00067766 | 0.00046275 至 0.00055148 | 超差 |
| 0.0060 | B | 0.01476709 | 0.01531378 | +0.00054670 | 0.00056255 至 0.00067779 | 范围内 |
| 0.0065 | B | 0.02010476 | 0.02134629 | +0.00124153 | 0.00066858 至 0.00081172 | 超差 |
| 0.0070 | B | 0.02712966 | 0.02812318 | +0.00099351 | 0.00077964 至 0.00096452 | 超差 |
| 0.0075 | A | 0.03594316 | 0.03637779 | +0.00043463 | 0.00090800 至 0.00114798 | 范围内 |

合计 72 万次，包含先前 48 万次。新增三点的错误位数分别比作者多 2,703、5,787、4,307。两组版本覆盖的噪声不同，不能据此分离版本影响。配置内另五个低噪声点需要多批采样，未知各流停止次序。p≥0.008 的发布点超出该配置。未还原分布式同步停止、其他码族或神经解码器训练。

## 复跑

在本方向目录用 Python 3.11 运行。主计算只用标准库。

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
python3 -m unittest discover -s tests -p 'test_graphqec_tail.py'
python3 scripts/graphqec_tail.py --output replay/graphqec-tail/metrics.json
```

重做新增三点需按[作者环境](GRAPHQEC_BAND_COMPARISON.md#复跑)准备 G、CSV 和[锁定依赖](results/graphqec-band-20261215/versions.txt)。旧虚拟环境的解释器不可用，实际在 Python 3.11.15、NumPy 1.26.4 下按版本 B 完成。

```sh
D=$(mktemp -d)
python3 scripts/graphqec_bposd_budget.py --upstream "$G" --author-csv "$CSV" --output "$D/raw" --rates .006 .0065 .007 --workers 6
python3 scripts/graphqec_tail.py --raw "$D/raw" --output "$D/metrics.json"
```
