# Colmenarez 补图 S4 对应加态读数能否确定错误数是 4 的倍数？

**给定 4000 万次试验和万分之一的相对读图误差，362 个区间中有 105 个只允许 4 的倍数，另外 257 个也允许其他余数。** 全部区间都含有 4 的倍数。这与[原有两种候选预算](COLMENAREZ_COUNTS_COMPARISON.md)相容。把 1000 万次下可行的整数乘 4 就得到 4000 万次下的一个可行值，不能据此反推作者实际用了哪种预算。

采用[预印本](https://arxiv.org/abs/2601.05113)图 5 的加态读数，对应[正式版补图 S4](COLMENAREZ_MIRROR_COMPARISON.md)。从[原有逐点记录](results/colmenarez-exact-20261217/comparison.csv)读取 paper_rate，按相对误差 10⁻⁴ 重算每个整数区间，362 项与归档完全相同。没有合并正式版的 journal_worst，也没有把两幅图当独立样本。

| 可取余数种数 | 1 | 2 | 3 | 4 |
|---|---:|---:|---:|---:|
| 区间数 | 105 | 5 | 15 | 237 |

假设单点内是独立伯努利试验，并用图读数近似真实概率。以二项分布众数或最近的区间端点为起点，向两侧递推，再按区间内总质量归一化。只要区间里仅有一个 4 的倍数且没有其他数，条件概率就是 1，不能当成一次独立检验的发现。

| 布局、编码、码距及索引 | 图读数 | 容许错误数 | 区间内余数为 0 的概率 |
|---|---:|---:|---:|
| 旋转 ME，3，0 | 0.000061599355 | 2464 | 1 |
| 非旋转 UEA，11，14 | 0.4947931841 | 19789749 至 19793706 | 0.24988932 |
| 旋转 ME，11，5 | 0.000001399977 | 56 | 1 |

最后一行的[已有仿真](COLMENAREZ_EXACT_COMPARISON.md)合并追样为 177/6000 万，即 2.95×10⁻⁶，比图读数高 1.55002×10⁻⁶，仍超出原定容差。该点按此前偏差选出。此处没有追加采样、假定跨点独立或更改原判定。

[计算约定](results/colmenarez-residues-20261217/protocol.md) · [逐点余数分布](results/colmenarez-residues-20261217/comparison.csv) · [汇总](results/colmenarez-residues-20261217/metrics.json)

在 qec 目录用 Python 3 标准库复跑。

```sh
python3 -B scripts/colmenarez_residues.py --output results/colmenarez-residues-20261217/metrics.json
python3 -B -m unittest discover -s tests -p test_colmenarez_residues.py
```
