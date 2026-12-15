# AtomFlow 图 8 的 22 次搬运

**给定作者保存的生成时刻和轨迹，快慢两个执行模型都重现了图 8。** 慢速时队列没有等下一条指令，快速时出现 21 次等待，合计 17.221 ms。两种模型共 88 个执行边界都在原图 1 像素内。另有 22 个生成时刻也吻合，这些时刻来自作者记录，是输入核对。

![原图时间线和仿真对照](results/atomflow-timeline-20261215/timeline.png)

## 先找到对应的那一次运行

[论文 v1 第 7–8 页图 8 和式 (1)–(3)](https://arxiv.org/pdf/2607.11490v1#page=7)展示一次 16×16 阵列的搬运。按 `"2607.11490" in:readme` 查 GitHub 没有命中。沿论文的代码链接找到[作者工程](https://github.com/caps-tum/ATOMFLOW/tree/88131bebec39e611aa83d9d8ffd1dfc5eb86986a)。该版本 README 写的是 26 次搬运、总计 7.2 ms，与这组输入不同。[先前的 CPU 仿真](ATOMFLOW_COMPARISON.md)也得到 26 次搬运。

逐一检查同名笔记本，在[根目录笔记本](https://github.com/caps-tum/ATOMFLOW/blob/88131bebec39e611aa83d9d8ffd1dfc5eb86986a/atomflow_control.ipynb)的第 28 号单元（从零计）找到了保存的输出。单元代码已经变更，输出仍有清洗前 29 次、清洗后 22 次的记录，列出每次到达时间和各子步的行列坐标。只读取保存的文本，不执行笔记本。另从[同版源包](https://arxiv.org/src/2607.11490v1)的 `images/moveArrivalAndExecutionTimeBar.png` 读取刻度和色条。两个输入都按 SHA-256 固定版本。

## 如何计算

格距 4 μm。每个子步内同时移动的光镊取最长位移，各子步距离相加。22 次搬运共 668 μm，含 5 次出界移除。开始时刻取本条到达与上条结束的较大值。位移为 d μm 时，慢速耗时 800 + d/0.054 μs，快速耗时 120 + d/0.55 μs。不调参，不筛选动作。按 0 和 35 ms 两个刻度定标，1 像素约 0.0759 ms。图中末时刻是色条边界换算值，表中差值为本次减原图。

| 对照项 | 图 8 末时刻 (ms) | 本次 (ms) | 差值 (ms) | 边界通过 | 最大绝对差 (像素) |
| --- | ---: | ---: | ---: | ---: | ---: |
| 生成结束，输入核对 | 25.13015 | 25.11900 | −0.01115 | 22/22 | 0.610 |
| 慢速执行 | 34.24078 | 34.19237 | −0.04841 | 44/44 | 0.714 |
| 快速执行 | 25.28200 | 25.29718 | +0.01519 | 44/44 | 0.610 |

三行各 22 个移除或保留标记都与原图一致。慢速和快速的等待位置逐个吻合。若改成所有动作都生成后才执行，两种末时刻分别为 55.08937 和 28.97355 ms。这一串行参照用于说明边生成边执行节省的时间。

**整篇仍为部分复现。** 执行时刻由模型算出，生成时刻并未从图像和控制器时钟独立求出。单次轨迹不代表表 I 的十次平均，图 9 的规模与资源曲线也未由本次仿真产生。

## 复跑

在本方向目录用 Python 3.11 标准库读取[归档输入](results/atomflow-timeline-20261215/inputs.json)，其中只保留到达时间、距离、移除标记、刻度与像素区间。

```sh
python3 -B scripts/atomflow_timeline.py --outdir replay/atomflow-timeline
python3 -B -m unittest discover -s tests -p test_atomflow_timeline.py
```

从上述版本下载根目录笔记本，解开论文源包，把两份输入放在下列相对路径。提取图像需 Pillow，绘图需 Matplotlib。本次用 Python 3.10.9、Pillow 12.1.1 和 Matplotlib 3.7.0。

```sh
python3 -B scripts/atomflow_timeline.py --notebook atomflow_control.ipynb \
  --figure images/moveArrivalAndExecutionTimeBar.png --outdir replay/from-sources --plot
```

[预定规则](results/atomflow-timeline-20261215/protocol.md) · [逐边界差值](results/atomflow-timeline-20261215/comparison.csv) · [指标](results/atomflow-timeline-20261215/metrics.json)

[运行记录](results/atomflow-timeline-20261215/run.json) · [程序](scripts/atomflow_timeline.py) · [测试](tests/test_atomflow_timeline.py)
