# 图 5c 中，给并行匈牙利基线更多规划轮数能挽回多少失败？

**2,076 次失败只挽回 19 次。** 144 个目标位点时，作者基线成功率 6.3%，原预算本地 9.5%，给失败样本追加 30 轮后为 11.1%。原图与本地差距增大。延长规划没有消除规模增大时的成功率下降。

[论文 §6、图 5](https://arxiv.org/html/2508.02670v2) · [作者 Notebook](https://github.com/bernienlab/atommovr/blob/cca2553985bb9d81b19cae9b83074df4816502f9/paper_figures.ipynb) · [原预算与原图对照](ATOMMOVR_FIG5C_COMPARISON.md) · [逐次终态](ATOMMOVR_PAIRS_COMPARISON.md) · [事先约定](results/atommovr-rounds-20261216/protocol.md)

## 每个规模各 1,000 次

表中为 NaiveParHung。差值是 30 轮本地成功率减作者成功率。最后一列为追加后仍失败的次数。InsideOut 沿用原预算，六个规模都是作者及本地 1,000 次全部成功，差值 0。

| 位点 | 作者成功率 | 本地 30 轮 | 差值（百分点） | 新增成功次数 | 原成功保留并延长失败样本 | 有配对但无路径 |
|---:|---:|---:|---:|---:|---:|---:|
| 4 | 100% | 99.9% | −0.1 | 0 | 99.9% | 1 |
| 16 | 99.9% | 99.8% | −0.1 | 0 | 99.8% | 2 |
| 36 | 89.4% | 87.6% | −1.8 | 0 | 87.6% | 124 |
| 64 | 62.2% | 62.8% | +0.6 | 1 | 62.9% | 371 |
| 100 | 31.6% | 32.8% | +1.2 | 2 | 33.0% | 670 |
| 144 | 6.3% | 9.5% | +3.2 | 16 | 11.1% | 889 |

## 失败停在哪一环

之前[自由直达分配](ATOMMOVR_TRANSPORT_COMPARISON.md)在 6,000 个条件下均有解。这次从[基线入口](https://github.com/bernienlab/atommovr/blob/cca2553985bb9d81b19cae9b83074df4816502f9/atommovr/algorithms/dual_species.py#L54)追到[具体规划循环](https://github.com/bernienlab/atommovr/blob/cca2553985bb9d81b19cae9b83074df4816502f9/atommovr/algorithms/source/naive_parallel_Hung.py#L28-L74)。一次外层重排包含 30 轮内部规划，每轮先配对，再在八邻域找路径，最后从路径中取不冲突的移动。这解释了为什么只看外层次数或几何分配无法区分两种限制。已比对本地与指定提交的规划文件，SHA-256 相同。

对[保存的同一批初态](results/atommovr-fig5c-20261210/initial-pool.npy)，只重跑全部失败的初态与规模组合。记录 124,560 轮。每次调用内把两个物种的完整二值矩阵编码，完全相同的矩阵复用同一编号，编号 0 是初态。第 30 轮的空位和错放数逐项与旧记录相同。所有轨迹都在 60 轮内进入不再变化的阵列，未见周期往返。

19 次新增成功最迟在第 43 轮到达终态。余下 2,057 次在不变状态仍生成配对，但没有生成任何非空移动路径。这个结论只针对当轮选定的起终点及作者路径规则，无法排除其他配对或调度可以成功。相邻规模中有 251 次从失败恢复成功。小规模的 250 次即使加时仍没有路径，只有 1 次可以靠加时成功。规模改变时目标区域也改变。作者没有公开可对应到每次试验的初态，不能逐次解释两批差异。

## 复算

[逐轮数据](results/atommovr-rounds-20261216/trace.csv.gz)依次保存规模、初态列号和六组序列。每组 60 个数，分别为阵列编号、空位、错放、配对、非空路径和并行移动组数。[汇总](scripts/atommovr_rounds.py) · [测试](tests/test_atommovr_rounds.py) · [逐规模比较](results/atommovr-rounds-20261216/comparison.csv) · [指标](results/atommovr-rounds-20261216/metrics.json) · [运行记录](results/atommovr-rounds-20261216/run.json)

在本方向使用 Python 3.11 标准库复算归档。最后两行用于从作者实现[重新生成轨迹](scripts/replay_atommovr_rounds.py)。按[原环境](ATOMMOVR_FIG5C_COMPARISON.md)准备固定提交 cca2553985bb9d81b19cae9b83074df4816502f9、NumPy 2.4.6、SciPy 1.17.1。

```sh
python3.11 -B scripts/atommovr_rounds.py --output replay/rounds/metrics.json
python3.11 -B -m unittest discover -s tests -p test_atommovr_rounds.py
PYTHONPATH=third_party/atommovr .venv-atommovr/bin/python -B scripts/replay_atommovr_rounds.py --output replay/rounds/trace.csv --workers 5
gzip -dc results/atommovr-rounds-20261216/trace.csv.gz | cmp - replay/rounds/trace.csv
```
