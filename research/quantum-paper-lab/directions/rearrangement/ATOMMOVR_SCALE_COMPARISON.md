# AtomMovr 图 5c：整阵成功率的两批比较

2026-12-16 离线重算已提交两批记录，新增独立仿真 0 次，不升级整篇状态。[先定协议](results/atommovr-scale-20261216/protocol.md)：两批独立、本地批内六档共享初态；作者 `p/√1000` 不是置信区间，只按成功次数检验。

## 来源、复用与样本
沿指南、知识索引 `atommovr-v2`、`atommovr-code`、`atommovr-fig5c-comparison`、`atommovr-pairs-comparison` 及[原图对照](ATOMMOVR_FIG5C_COMPARISON.md)、[逐列对照](ATOMMOVR_PAIRS_COMPARISON.md)的检索记录；沿用原作公开代码和模拟结果。[原文 §6 与图 5c](https://arxiv.org/html/2508.02670v2)，作者提交 `cca2553985bb9d81b19cae9b83074df4816502f9`。

本地从 arrays.npz 逐次重建，与 batches.zip 的 240 个批次核对。两种原子的初态最小供应数均为 93，大于最大目标所需的 72，没有重装。本地每列的初态可跨规模配对。每批有 1,000 个初态，两个算法各测六档。12,000 次算法评估共用了这些初态，两批之间独立。

## 从作者逐次归档补齐图 5c

沿原有运行记录的文件名和 SHA-256 找回[作者原始 NetCDF](https://raw.githubusercontent.com/bernienlab/atommovr/cca2553985bb9d81b19cae9b83074df4816502f9/data/fig5c_final_260507.nc)。原来的摘要只有边际成功次数。打开文件后发现 filling fraction 是 12 个文本列表，每个有 1,000 个数。按原次序展开，逐项核对目标数，各档整阵成功率与归档一致。作者基线在六档中每列的 n atoms 都相等，但该字段记录在移动之后，没有初始位置矩阵，不能由此证实初态完全相同。保留[六档联合计数](results/atommovr-scale-20261216/author_patterns.json)，每一位依次表示 4、16、36、64、100、144 个位点，1 表示成功。

| 相邻规模 | 作者失败转成功 | 本地失败转成功 | 作者成功转失败 | 本地成功转失败 |
|---|---:|---:|---:|---:|
| 4 → 16 | 0 | 1 | 1 | 2 |
| 16 → 36 | 0 | 2 | 105 | 124 |
| 36 → 64 | 63 | 79 | 335 | 327 |
| 64 → 100 | 104 | 109 | 410 | 409 |
| 100 → 144 | 40 | 60 | 293 | 293 |

按归档列，NaiveParHung 有过失败转成功的列为作者 205/1,000、本地 249/1,000。单列可能多次恢复。此项为找到原文件后的描述性补充。InsideOut 两批均无转移。首末比较中作者第一档全部成功，任意排列都给出相同的首末联合表。

## 各规模与首末变化

预设主族 12 项（2 算法×6 档）：每项“成功/失败×本地/作者”2×2 表做精确双侧 Fisher，族内 Holm，FWER=0.05；退化零格不删（p=1）。差为本地−作者（百分点），分母 1000。

| N | InsideOut 原值/本地/差 | Fisher | Holm | NaiveParHung 原值/本地/差 | Fisher | Holm |
|---:|---:|---:|---:|---:|---:|---:|
| 4 | 1000/1000/0.0 | 1.0000 | 1.0000 | 1000/999/−0.1 | 1.0000 | 1.0000 |
| 16 | 1000/1000/0.0 | 1.0000 | 1.0000 | 999/998/−0.1 | 1.0000 | 1.0000 |
| 36 | 1000/1000/0.0 | 1.0000 | 1.0000 | 894/876/−1.8 | 0.2334 | 1.0000 |
| 64 | 1000/1000/0.0 | 1.0000 | 1.0000 | 622/628/+0.6 | 0.8174 | 1.0000 |
| 100 | 1000/1000/0.0 | 1.0000 | 1.0000 | 316/328/+1.2 | 0.5986 | 1.0000 |
| 144 | 1000/1000/0.0 | 1.0000 | 1.0000 | 63/95/+3.2 | 0.00998 | 0.1198 |

12 项均未拒绝。最大点差 N=144 NaiveParHung：双尾 p=0.00998，Holm 0.1198（未校正 p>0.05/12=0.00417）。**不拒绝不等于等价**，不能据此宣称逐点相同或无差异。

## 首末规模差的差
批内按初态配对 `D=Y144−Y4`，批间独立。NaiveParHung 本地联合表 `(n11,n10,n01,n00)=(95,904,0,1)`（唯一 N=4 失败在 N=144 也失败），变化 −90.4 pp。作者 N=4 边际 1000/1000、N=144 为 63/1000，Fréchet 界唯一限定为 `(63,937,0,0)`，变化 −93.7 pp；差之差 **+3.3 pp**。独立两组、组内配对精确双侧置换 p=0.007996（预设两算法端点族 Holm 0.015992<0.05）；InsideOut 全满成功，表 `(1000,0,0,0)`，变化差 0、p=1。端点用批内配对，族不同于逐档 Fisher。

## 误差、限制与复跑
作者 `p/√1000` 不作区间。逐档 Fisher 将每点 1000 初态及两批视为独立同分布；批内跨档相关未入逐档检验（Holm 对任意相关有效）。作者初态、种子及具体运行环境未确认；差异不能只归为抽样波动，作者跨档初态不可逐格核验；跨批置换检验假定零假设下的变化量可交换。未拒绝只表示该假设下无足够证据，不等于等价。

在 rearrangement 目录用 Python 3.11 标准库复跑（脚本/单测各 <30 秒）：

```sh
python3 -B scripts/atommovr_scale.py --output replay/atommovr-scale/metrics.json
python3 -B -m unittest discover -s tests -p test_atommovr_scale.py -v
```

[12 项逐点对照](results/atommovr-scale-20261216/comparison.csv)与[逐列统计及检验](results/atommovr-scale-20261216/metrics.json)可在无网络环境复算。若从原始文件提取联合计数，另需 SciPy（实测 1.12.0），程序先核对原始文件摘要。

```sh
curl -fLsS https://raw.githubusercontent.com/bernienlab/atommovr/cca2553985bb9d81b19cae9b83074df4816502f9/data/fig5c_final_260507.nc -o fig5c.nc
python3 -B scripts/atommovr_scale.py --source fig5c.nc --output replay/source/metrics.json
cmp replay/source/author_patterns.json results/atommovr-scale-20261216/author_patterns.json
```
