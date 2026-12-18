# AtomFlow 图 7 多出的五个原子从哪里来

**固定作者的每行暂存数，即使允许在行内自由选位置，全板至少仍差 5 格。** 多出的原子在第 6、10、13 行，分别多 2、2、1 个。以下行、列从零开始。[原文第 IV 节与图 7](https://arxiv.org/pdf/2607.11490v1#page=7)把中心与目标一致作为功能验证，边缘用于储存。中心图案已完整对上，外围的差异仍保留。

## 原图和本次仿真

按[比较条件](results/atomflow-decisions-20261218/protocol.md)从图 7a 的初态和图 7c 的目标运行作者 88131be。暂存分配前后只在临时源码中增加输出。记录[19 次移除判断和 15 次暂存](results/atomflow-decisions-20261218/trace.json)，全部 38 条动作和终态与[原版回放](ATOMFLOW_GRID_COMPARISON.md)一致。重算每次移除数为 max(可用数−需求−暂存容量,0)，按源码的两端选择次序对照移除起点。每次暂存也核对来源、去向和落点。无训练或选优。

| 图 7 原指标及逐格核对 | 原图 | 作者代码 | 差值 |
|---|---:|---:|---:|
| 中心占据位 | 120 | 120 | 0 |
| 中心空位 | 200 | 200 | 0 |
| 相对图 7b 的全板差格 | 0 | 27 | +27 |
| 全板剩余数 | 247 | 252 | +5 |
| 共移除 | 42 | 37 | −5 |

不搬运时中心错 164 格。现有 4 条移除动作中，最初两条合计移除 25 个，移除判断另在源行 4、20 移除 9、3 个。作者终态与图 7b 一致 549/576，单看占据总数无法定位差异。

## 三个源行的分配

下表沿用原有分配次序，只在各源行末端减去多余数。右列从图 7b 反推，用于解释差异，不进入调度。

| 源行 | 可用 / 当时需求 / 暂存容量 | 实际分配到的行与数量 | 匹配行总数需要暂存 |
|---|---|---|---:|
| 8 | 13 / 0 / 16 | 行 5 放 8，行 6 放 5 | 11 |
| 12 | 16 / 0 / 16 | 行 9 放 8，行 10 放 8 | 14 |
| 16 | 9 / 0 / 19 | 行 12 放 3，行 13 放 6 | 8 |

三次均没有触发移除。对任一行，若两边占据数分别为 a、b，则至少有 |a−b| 格不同。让较小集合包含于较大集合即可取等号。对侧边 8 个位置逐行枚举所有允许的子集也给出总下界 5。[逐行结果](results/atomflow-decisions-20261218/comparison.csv)中，改为内侧优先且奇数多给右边时差 7 格，改给左边仍差 7 格，纠正第 19 行却引入第 3 行的差异。

再对每个源行统一设置 0 至 19 的暂存上限，固定原分配顺序，达到上限后截去该源行的余量。只有上限 12 时全板总数是 247，可第 6、10、13 行仍分别差 +1、−2、+1，至少错 4 格。上限 14 的最小差格下界为 3，剩余数为 250。此处只检验[固定分配的反算](results/atomflow-decisions-20261218/metrics.json)，未重新规划后续路径，不能排除另一套调度。图 7 的作图版本和其他时延算例的完整输入仍未确认。

## 复跑

本目录运行，归档复算只用 Python 3.11 标准库。另读[内侧优先的既有终态](results/atomflow-packets-20261217/inner.json)。

```sh
python3 -B scripts/atomflow_decisions.py --output replay/decisions/metrics.json
python3 -B -m unittest discover -s tests -p test_atomflow_decisions.py
```

重新采集需 C++14、Pillow 11.2.1 和[原版回放说明](ATOMFLOW_GRID_COMPARISON.md)所列作者源码、HLS 头文件及三张原图。程序先核对输入文件摘要，临时编译，不修改作者工程。

```sh
python3 -B scripts/atomflow_decisions.py --src inputs/main/sorting-organized-main/src --ap inputs/ap --images inputs/images --output replay/fresh/metrics.json
cmp replay/fresh/trace.json results/atomflow-decisions-20261218/trace.json
```
