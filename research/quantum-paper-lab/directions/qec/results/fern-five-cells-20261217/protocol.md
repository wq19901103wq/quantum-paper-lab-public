# 从固定预算的分组记录重算已完成格

[事前方案](../fern-five-precision-20261217/protocol.md)固定了全部九格及种子。存档按表 III 第 4 至 7 级、表 IV 第 3 至 7 级的顺序，只包含已完成全部 128 组和直接夹根的连续记录。各次更新保留相同的既有分组。每个格子的表号、层数、种子、每组树数、核心代码摘要、实际网格及加权残差和、权重和、权重平方和均在 batches.json 中。严禁因某格超差而跳过它。

在纠错目录使用 Python 3.11 重算本版本。重新抽样另需 C++17 编译器。

```sh
python3 -B scripts/fern_five_cells.py --output replay/cells/metrics.json
python3 -B -m unittest discover -s tests -p test_fern_five_cells.py
```

用以下命令独立重抽九格。耗时较长，使用同一目录可从完整组续跑。最后一条命令重算全部九格，可能比当前归档多出尚未收录的格子。

```sh
python3 -B scripts/fern_five_precision.py --simulate replay/groups --output replay/all/metrics.json
python3 -B scripts/fern_five_cells.py --batches replay/all/batches.json --output replay/all-checked/metrics.json
```
