# AtomMovr 图 5c：规模、逐次列与失败来源

2026-12-15，复用已提交的图 5c 初态和逐次结果，补跑 6,000 次基线以记录终态，未增加独立样本。NaiveParHung 的总体成功率随规模降低，但单个初态有例外。**1,000 个本地初态中，249 个在小规模失败后能在更大规模成功。** 作者与本地两批初态彼此独立。

[论文 §6、图5](https://arxiv.org/html/2508.02670v2) · [固定作者 Notebook](https://github.com/bernienlab/atommovr/blob/cca2553985bb9d81b19cae9b83074df4816502f9/paper_figures.ipynb) · [作者原始归档](https://raw.githubusercontent.com/bernienlab/atommovr/cca2553985bb9d81b19cae9b83074df4816502f9/data/fig5c_final_260507.nc) · [既有图5c报告](ATOMMOVR_FIG5C_COMPARISON.md) · [先行约定](results/atommovr-pairs-20261215/protocol.md)

## 原指标与原图对照

每个点每算法 1000 次，任一目标位点未正确填充即失败。InsideOut 六点在本地和作者归档均为 1000/1000，差值全部为零。下表为 NaiveParHung；作者数字来自已归档 metrics.json，是原始 NetCDF 的重算值，并非从图像近似读数。

| 目标位点 | 本地成功次数 | 作者成功次数 | 本地−作者（百分点） |
| ---: | ---: | ---: | ---: |
| 4 | 999 | 1000 | −0.1 |
| 16 | 998 | 999 | −0.1 |
| 36 | 876 | 894 | −1.8 |
| 64 | 628 | 622 | +0.6 |
| 100 | 328 | 316 | +1.2 |
| 144 | 95 | 63 | +3.2 |

本地两端成功率从 99.9% 到 9.5%，变化 −90.4 个百分点；作者从 100% 到 6.3%，变化 −93.7 个百分点。两端变化之差为 +3.3 个百分点。InsideOut 与 NaiveParHung 的成功率差距本地从 0.1 扩至 90.5 个百分点，作者从 0 扩至 93.7 个百分点。这支持原图的总体规模效应；不能把总体趋势改写成每个初态的单调规律。[原有曲线与误差条说明](results/atommovr-fig5c-20261210/comparison.png)

## 列顺序与配对限制

发现方法：逐段阅读 scripts/run_atommovr_fig5c.py 的 simulate、simulate_point 与 aggregate。任务按 point、batch、lo、hi 建立，传入 pool[lo:hi]；合并按任务列表和 point 过滤连接，未按完成时间排列。脚本逐一核对全部 240 批的 shot_start、shot_stop、目标规模及四个逐次字段，确认无重复或遗漏，且每列与 arrays.npz 完全相同。

随后沿固定版本的 [benchmarking.py 第 773–855 行](https://github.com/bernienlab/atommovr/blob/cca2553985bb9d81b19cae9b83074df4816502f9/atommovr/utils/benchmarking.py#L773-L855) 追到真正调用算法的位置。每次用 copy 从初态池取一个阵列。只有总数不足才会重装，本地池每种物种至少 93 个，合计至少 186 个，超过最大目标 144。故同一列在本地对应同一个初态，但目标区域随规模改变。回放同时核对进入算法前的矩阵与保存池逐项相同。

InsideOut 的 atoms_in_array 与保存池总数不等的次数依次为 11、158、450、743、907、991，NaiveParHung 六点均为零。该字段在执行移动后记录，不能作为算法输入。逐物种供应也从原始池另算，以免使用已被修改的数组。

## 相邻规模恢复与新增失败

“恢复”指前一规模失败、后一规模成功；“新增失败”反之。次数分母均为 1000。表中的实测转移来自同一初态。区间是任意配对、给定边际成功次数时可达到的精确界限，不是统计置信区间。

| 位点变化 | 同列恢复 | 同列新增失败 | 恢复可证界 | 新增失败可证界 |
| --- | ---: | ---: | ---: | ---: |
| 4→16 | 1 | 2 | 0–1 | 1–2 |
| 16→36 | 2 | 124 | 0–2 | 122–124 |
| 36→64 | 79 | 327 | 0–124 | 248–372 |
| 64→100 | 109 | 409 | 0–328 | 300–628 |
| 100→144 | 60 | 293 | 0–95 | 233–328 |

InsideOut 的所有转移和界限均为零。NaiveParHung 恢复总次数 251，涉及 249 个不同列，不能把次数当成不同初态数。对成功次数 s、t 和样本数 M，恢复界为 [max(0,t−s), min(M−s,t)]，新增失败界为 [max(0,s−t), min(s,M−t)]。由于每对的恢复下界均为零，且边际成功次数递减，存在成功集合逐层嵌套的配对，也存在有恢复的配对；**这些边际数据不足以判定同初态失败是否单调**。

## 供应与错误位点/空位

保存初态池形状为 (1000,20,20,2)，逐格核对二值、无双占据。两物种供应范围分别为 93–155 和 93–150。各目标每种需 N/2 个，故六个规模保存池中任一物种供应不足的次数均为零。NaiveParHung 的失败数依次为 1、2、124、372、672、905；均对应供应充足的保存池索引。

按 d=round(N×(1−filling_fraction)) 还原未正确填充位点，容差 1e-8。全部 12000 次中 d 与 wrong_places 完全相等。InsideOut 的 d 总数全部为零；NaiveParHung 如下。

| 目标位点 | 失败次数 | 未正确填充位点总数 D | 错物种位点总数界 | 目标空位总数界 |
| ---: | ---: | ---: | ---: | ---: |
| 4 | 1 | 1 | 0–1 | 0–1 |
| 16 | 2 | 4 | 0–4 | 0–4 |
| 36 | 124 | 289 | 0–289 | 0–289 |
| 64 | 372 | 987 | 0–987 | 0–987 |
| 100 | 672 | 2447 | 0–2447 | 0–2447 |
| 144 | 905 | 4951 | 0–4951 | 0–4951 |

固定版本的 [core.py 第 158–166 行](https://github.com/bernienlab/atommovr/blob/cca2553985bb9d81b19cae9b83074df4816502f9/atommovr/utils/core.py#L158-L166) 解释了两项为什么相同。关闭驱逐时，wrong_places 统计目标物种没有到位的格子，合并了空位与错物种。上表只给旧归档允许的范围。

## 记录回放终态后能分开的两种错误

在 [回放程序](scripts/replay_atommovr_pairs.py) 中沿用原始算法和目标。读取初态后直接回放基线，对每个终态先检查无双占，再按目标位点上是否有另一种原子分类。6,000 次的目标数、填充率、未正确填充位点数和全阵列原子总数均与归档完全一致。下表来自回放，旧归档没有保留能逐格比对的终态矩阵。

| 目标位点 | 失败次数 | 仅空位 | 仅错物种 | 两种兼有 | 空位总数 | 错物种位点总数 |
|---:|---:|---:|---:|---:|---:|---:|
|4|1|1|0|0|1|0|
|16|2|0|0|2|2|2|
|36|124|0|5|119|135|154|
|64|372|1|7|364|472|515|
|100|672|2|4|666|1190|1257|
|144|905|16|3|886|2481|2470|

在 144 个位点的 905 次失败里，97.9% 同时有这两种问题。原图只给成功率，不能把这个比例归给作者样本。部分批次无成功记录，作者代码计算成功条件下的时间均值时发出空切片警告。本项不使用耗时。

## 模型、预算与复算

原模型为 20×20 双物种光镊阵列，总装载概率 0.6；中央方形目标两半各为一种物种。InsideOut 为原论文方法，NaiveParHung 为原文基线。ZeroNoise、一次重排、无驱逐，速度 0.1 m/s、格距 5 μm、额外时间零。沿用 20261210 种子 20261107 的 1000 个保存初态，各算法各规模全部纳入，共 12000 次既有评估；另做原基线回放，训练、搜索均为零。没有本地替代方法或扩展算法。作者与本地是独立样本，总体差值不设置事后通过容差。

仅用 Python3 标准库的 zipfile、struct、ast 读取四个必要 NPY 成员及初态池；对象 dtype 被拒绝，不使用 pickle。输出包含输入 SHA256、每点分解、逐次列变化和边际界限，CSV 为 12 行原指标对照。使用随库 batches.zip，无需预先解压。

在本报告目录执行：

```sh
python3 -B scripts/atommovr_pairs.py --output replay/pairs/metrics.json
python3 -B -m unittest discover -s tests -p test_atommovr_pairs.py -v
```

要重新记录终态，在[原图环境](ATOMMOVR_FIG5C_COMPARISON.md)准备作者工程，固定提交 cca2553985bb9d81b19cae9b83074df4816502f9。使用 Python 3.11、NumPy 2.4.6、SciPy 1.17.1。

```sh
PYTHONPATH="third_party/atommovr:.venv-atommovr/lib/python3.11/site-packages" python3.11 -B scripts/replay_atommovr_pairs.py --output replay/pairs/endpoints.csv --workers 5
cmp replay/pairs/endpoints.csv results/atommovr-pairs-20261215/endpoints.csv
```

[逐次回放](results/atommovr-pairs-20261215/endpoints.csv) · [逐规模数值](results/atommovr-pairs-20261215/comparison.csv) · [指标](results/atommovr-pairs-20261215/metrics.json) · [运行记录](results/atommovr-pairs-20261215/run.json)
