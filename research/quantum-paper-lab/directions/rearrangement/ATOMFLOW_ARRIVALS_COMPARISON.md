# AtomFlow 图 8 到达时刻反演

**固定间隔预测只需改 stamp 14（第 11 包）1.9002 μs，即可让全部 109 个计分边界落入原图 1 px 容差。** 这也是最小统一最大时移：该包的生成结束边界单独给出同样的不可行下界。把其到达调至容差上沿后，快慢 FIFO 与其余生成边界全部通过。可行时刻是从图像约束反演出的数学见证，不代表真实硬件时钟。

## 原文与条件

[AtomFlow 原文 v1 第 7–8 页图 8](https://arxiv.org/pdf/2607.11490v1#page=7) 展示单条 16×16 阵列轨迹。原文式 (1)–(3) 给出搬运服务时间 `2 t_transfer + d/v`。本次沿用本地 [pacing 对照](ATOMFLOW_PACING_COMPARISON.md) 的 22 个动作、包 stamp、图像边界、4 μm 格距，以及快模式 120 μs、0.55 μm/μs 和慢模式 800 μs、0.054 μm/μs。每次服务时长为 `(transfer_us+d_um/speed_um_per_us)/1000` ms，队列按 `start=max(arrival, previous_finish)` 递推。图像以八个 5 ms 刻度标定，容差仍为 1 px。生成首时刻锚点不计分，共 109 个计分边界。

固定参照是作者 README 注释间隔 0.7745 ms、首时刻 4.222 ms 的预测。实际到达基线是作者笔记本保存的 22 个 `shown_ms`，不参与反演。输入路径为 `results/atomflow-packets-20261217/comparison.csv` 和 `results/atomflow-timeline-20261215/inputs.json`。原文、作者代码及本地检索范围见 [timeline 对照](ATOMFLOW_TIMELINE_COMPARISON.md) 与 [pacing 对照](ATOMFLOW_PACING_COMPARISON.md)。本次没有再次运行作者代码，距离总和 668 μm。

## 结果

| 序列 | 1 px 内边界 | 最大时移 | 最大边界误差 | 超差 stamp |
|---|---:|---:|---:|---|
| README 固定间隔预测 | 107/109 | — | 1.025029 px | 14 |
| 最小时移见证 | 109/109 | 1.900217 μs | 1.000000 px | 无 |
| 笔记本实际到达基线 | 109/109 | 与预测无关 | 0.713615 px | 无 |

固定间隔下只有 stamp 14 超差：第 11 包生成结束与快执行开始均为 +1.025029 px。它们共用同一到达时刻，故只需改一个 stamp。固定预测到达为 13.516000 ms。图中生成结束边界为 13.438178 ms，按刻度比例 13.171429 px/ms，1 px 容差上沿为 13.514100 ms。于是任何全通过解都必须把这个到达至少提前 0.001900217 ms。见证仅将 stamp 14 改为 13.514100 ms，其余 21 个到达保持固定预测值，仍有序，并逐边界满足 1 px 标准。该必要下界与可行见证相等，因此是最小统一最大时移。CSV 保留预测、见证和实际基线的逐边界数据。

原文图 8 是曲线图，未给出逐包时刻真值。这里的“差”是本地数字化边界间的像素误差，不是相对作者实测时钟的误差。相比之下，笔记本实际到达基线是独立保存的输入，三组边界都在 1 px 内，与 [既有逐包 pacing 结果](ATOMFLOW_PACING_COMPARISON.md)一致。

## 范围与复跑

这项计算通过的是对图 8 的像素约束诊断，不代表论文真实时序通过，也不新增硬件测量。单条轨迹、像素量化及理想 FIFO 未包含的控制器或传输开销均限制外推。成功做法是先从单个超差边界构造必要下界，再用达到该界的候选时刻通过完整 FIFO 回放证明最优。适用前提是该边界直接约束某个共享到达变量，且候选不会破坏其他约束。

Python 3 标准库复跑：

```sh
python3 -B scripts/atomflow_arrivals.py --output results/atomflow-arrivals-20261217/metrics.json
python3 -B -m unittest discover -s tests -p test_atomflow_arrivals.py
```

[指标](results/atomflow-arrivals-20261217/metrics.json)和 [330 行逐边界对照](results/atomflow-arrivals-20261217/comparison.csv)保留了三个方案的完整结果。协议见 [protocol.md](results/atomflow-arrivals-20261217/protocol.md)，实现见 [atomflow_arrivals.py](scripts/atomflow_arrivals.py)，单测见 [test_atomflow_arrivals.py](tests/test_atomflow_arrivals.py)。5 项单测通过。
