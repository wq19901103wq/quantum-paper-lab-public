# AtomFlow 图 7 的中心图案与外围暂存

**中心 320 格全部吻合。** 从原图的 289 个原子出发，作者排序器发出 38 条指令，填满指定的 120 格，也清空了要求留空的 200 格。外围 256 格有 27 处差异。两个公开版本的指令序列和终态相同。

![按占据数重新绘制的初态、图 7b、模拟终态和差异。橙色为只在论文中占据的 11 格，绿色为只在本次占据的 16 格。](results/atomflow-grid-20261216/comparison.png)

## 从论文源图恢复输入

按论文编号和 AtomFlow 与 rearrangement 的组合搜索公开实现，沿[原文图 7](https://arxiv.org/pdf/2607.11490v1#page=7)和[作者工程](https://github.com/caps-tum/ATOMFLOW/tree/88131bebec39e611aa83d9d8ffd1dfc5eb86986a)回查。原有的[相机与控制器测试](ATOMFLOW_COMPARISON.md)使用另外的目标尺寸，[图 8](ATOMFLOW_TIMELINE_COMPARISON.md)则是 16×16 阵列。从[源包](https://arxiv.org/src/2607.11490v1)的 chapters/evaluation.tex 追到图 7a、7c 各自的 PNG，发现每格正好是 100×100 个同色像素。按图像行列保留初态和中心目标，程序只在仿真结束后读图 7b。图注的 16×20 按宽×高表示。所有格子都经过颜色一致性检查。

## 对照

固定原文的单个算例，四周保留图中原有暂存区，无训练或筛选。沿用作者流式 sortLatticeByRowParallel_HLS，按每条搬运的行列笛卡尔积取原子，先清空全部源位置，再按对应次序落位。仿真记录每条指令的各子步，核查每条的出界标记。Python 独立回放、作者 execute 和排序器内部终态相同。没有模拟途中光镊轨迹、背压或时钟。

| 指标 | 论文图 7 | 本次 | 本次减论文 |
|---|---:|---:|---:|
| 中心应占据的格子 | 120 | 120 | 0 |
| 中心应为空的格子 | 200 | 200 | 0 |
| 中心与目标不同的格数 | 0 | 0 | 0 |
| 外围原子数 | 127 | 132 | +5 |
| 全板剩余原子数 | 247 | 252 | +5 |
| 从初态到终态减少的原子数 | 42 | 37 | −5 |

不搬运时中心与目标有 164 格不同。仿真中的 4 条移除指令共移除 37 个原子。原图与模拟全板逐格相同 549/576，不能用净差 5 代替错位数。检查[已公开的提交](https://github.com/caps-tum/ATOMFLOW/commits/main/)后，将 5 个版本的排序器实现与头文件分别取摘要，只有两套不同内容。补跑[较早版本](https://github.com/caps-tum/ATOMFLOW/tree/aa637b6530bb1b37d54be2f67764eab9a1da2ae9)没有改变这 27 格。暂存策略或更早的作图版本尚未确认。中心功能达标，保留全板差异。表 I 的十次时延与图 9 的资源曲线仍缺少可独立重建的输入。

## 复跑

在本方向目录用 Python 3.11 标准库复算[归档输入和指令](results/atomflow-grid-20261216/reference.json)。重绘另用 Matplotlib 3.7.2。

```sh
python3 -B scripts/atomflow_grid.py --output replay/grid/metrics.json
python3 -B -m unittest discover -s tests -p test_atomflow_grid.py
python3 -B scripts/plot_atomflow_grid.py replay/grid
```

要重新生成指令，分别取上述两个版本到 inputs/main、inputs/early，取 [Xilinx 类型库](https://github.com/Xilinx/HLS_arbitrary_Precision_Types/tree/200a9aecaadf471592558540dc5a88256cbf880f)到 inputs/ap，将源包中三张图放在 inputs/images。源码不随库分发。程序核对源码与图片摘要。本次使用 Pillow 13.0.0 和 Apple clang 21.0.0，复用[无背压 FIFO](scripts/atomflow_cpu/hls_stream.h)。

```sh
python3 -B scripts/atomflow_grid.py --images inputs/images --ap inputs/ap --src inputs/main/sorting-organized-main/src --output replay/main/metrics.json
python3 -B scripts/atomflow_grid.py --images inputs/images --ap inputs/ap --src inputs/early/sorting-organized-main/src --version aa637b6 --output replay/early/metrics.json
cmp replay/main/reference.json replay/early/reference.json
```

[预定条件](results/atomflow-grid-20261216/protocol.md) · [C++ 入口](scripts/atomflow_grid.cpp) · [取数与回放](scripts/atomflow_grid.py) · [测试](tests/test_atomflow_grid.py) · [绘图](scripts/plot_atomflow_grid.py) · [逐格对照](results/atomflow-grid-20261216/comparison.csv) · [指标](results/atomflow-grid-20261216/metrics.json) · [运行记录](results/atomflow-grid-20261216/run.json)
