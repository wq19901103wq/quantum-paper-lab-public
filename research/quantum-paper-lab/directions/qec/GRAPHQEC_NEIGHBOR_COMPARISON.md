# BB72 的 BP+OSD 基线在相邻噪声点上都偏高吗？

**固定作者依赖版本和主种子后，两个点都偏高，且超过按整次采样估计的三倍合并标准误上界。** p=0.0055 新增 80,000 次采样，作者每逻辑位每轮错误率为 1.000352%，本次 1.068118%，高 0.067766 个百分点。该点取自作者发布的数据，论文表 1 的 BB72 行只给出 p=0.005。

[Hu 等，论文表 1](https://arxiv.org/html/2502.19971v2#Sx2.T1) · [作者工程](https://github.com/Fadelis98/graphqec-paper/tree/51c40743d9cb83a468c4512e34752ea807f1ce21) · [发布数据](https://github.com/Fadelis98/graphqec-paper/releases/download/initial_submission/benchmark_result_data.zip) · [比较条件](results/graphqec-neighbor-20261215/protocol.md) · [逐点计数和区间](results/graphqec-neighbor-20261215/comparison.csv) · [汇总](results/graphqec-neighbor-20261215/metrics.json)

## 模型与样本

沿用[低噪声区和表 1 对照](GRAPHQEC_BAND_COMPARISON.md)的 ETHBBCode [[72,12,6]]，Z 检查，5 轮综合征，作者电路级噪声与探测器错误模型。用 Stim 1.15.0 和 ldpc 2.3.6。BP 采用 minimum sum，最多迭代 3000 次，OSD-CS 阶数 10，每批 25 次。8 个随机流分别用种子 424242 到 424249，各取 10,000 次，保留所有流。p=0.005 复用[上次锁定版本主种子的结果](results/graphqec-band-20261215/locked/metrics.json)。p=0.0055 使用同配置[新增采样](results/graphqec-neighbor-20261215/raw/metrics.json)。按发表数据的样本量停止，未复原分布式定时同步和累计失败数停止过程。

令 q 为错误逻辑位数除以总逻辑位数，主指标为 (1−(1−2q)^(1/6))/2。标准误以一次采样为单位，保留同次 12 位的相关性。作者只给出错误块数和位数，用这两项约束每个失败块中错误位数的分布，取可能的最小和最大方差，按原判据计算三倍合并标准误的窄界和宽界。下表单位均为 10⁻³，差值取本次减作者。

| 物理错误率 | 原值出处 | 原值 | 本次 | 差值 | 窄界至宽界 |
| --- | --- | ---: | ---: | ---: | ---: |
| 0.0050 | 论文表 1 | 6.65 ± 0.04 | 7.096571 | +0.446571 | 见下行精确值 |
| 0.0050 | full_acc_results.csv 第 10 行 | 6.646519 | 7.096571 | +0.450052 | 0.374579–0.444074 |
| 0.0055 | 同文件第 11 行 | 10.003523 | 10.681185 | +0.677662 | 0.462751–0.551485 |

新增点作者有 9,036 个失败块、54,814 个错误位，本次分别为 9,594 和 58,330，多 558 块、3,516 位。此前 p=0.005 的另一组种子落在范围内。两组不合并，也不依据结果挑选种子。

## 斜率反映了什么

以两点指标之差除以 0.0005，作者斜率为 6.714008，本次 7.169228，差 +0.455219。对本地 8 个随机流整组有放回重抽，每侧 8⁸ 种有序抽法按 6,435 个多重集及其排列数精确加权。对同一种子配对得到的 2.5% 至 97.5% 分位区间为 [6.606398, 7.634813]，两侧独立抽取为 [6.681817, 7.634783]。

这两个区间都包含作者斜率。两点都偏高时，作差可能抵消部分偏差。相同种子也不能保证两种噪声条件采用了相同样本。区间只反映本地抽样波动，不推断作者的不确定性，逐点结论不变。本次仅检验传统基线，未重训神经解码器，也未覆盖其他码族。

## 复跑

从本方向目录用 Python 3.11 标准库直接复算归档对照。[分析程序](scripts/graphqec_neighbor.py)读取两份计数和版本记录，[测试](tests/test_graphqec_neighbor.py)检查采样条件和加权分位数。

```sh
python3 -m unittest discover -s tests -p 'test_graphqec_neighbor.py'
python3 scripts/graphqec_neighbor.py --output replay/neighbor/metrics.json
```

重新采样需按[既有环境说明](GRAPHQEC_BAND_COMPARISON.md#复跑)准备作者工程 G 和解压后的 full_acc_results.csv 路径 CSV，使用[锁定依赖](results/graphqec-band-20261215/versions.txt)。首次尝试因 OpenMP 无法建立共享内存而停在第一流，未纳入统计。在支持共享内存的 CPU 环境用相同参数完成全部八流。详见[采样配置](results/graphqec-neighbor-20261215/raw/run.json)和[复算记录](results/graphqec-neighbor-20261215/run.json)。

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
D=$(mktemp -d)
python3 scripts/graphqec_bposd_budget.py --upstream "$G" --author-csv "$CSV" --output "$D/raw" --rates .0055 --workers 6
python3 scripts/graphqec_neighbor.py --raw "$D/raw" --output "$D/metrics.json"
```
