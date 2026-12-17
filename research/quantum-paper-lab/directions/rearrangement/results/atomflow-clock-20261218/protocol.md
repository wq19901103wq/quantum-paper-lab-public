# AtomFlow 图 8 共用读包周期反演协议

## 来源与范围

原文为 AtomFlow arXiv:2607.11490v1，第 7–8 页 Fig. 8、式 (1)–(3) 与表 I；本地原文摘录在 `references/atomflow-hls/paper-sec4.txt`。图 8 是单次 16×16、格距 4 μm 示例轨迹；表 I 是十次运行平均，不是本实验目标。方法先查目录 `catalog/knowledge.json` 的 `arxiv:2607.11490` 与 `rearrangement-atomflow-pacing`、`rearrangement-atomflow-arrivals` 条目，并阅读 [AGENT_GUIDE.md](../../../../docs/AGENT_GUIDE.md)。沿用 `ATOMFLOW_PACING_COMPARISON.md`、`ATOMFLOW_ARRIVALS_COMPARISON.md` 与既有脚本的输入定义；本地没有另外取得的原文文件或联网检索。

## 原方法、模型与比较

原文执行时长为 `2*t_transfer + d_move/v`：快模型 `120 μs + d/0.55 μm/μs`，慢模型 `800 μs + d/0.054 μm/μs`。本文继续使用项目已核对的实现参数（对应脚本服务时间表达式中的 transfer 常数）及固定 FIFO：`start_i=max(arrival_i,finish_(i-1))`，`finish_i=start_i+service_i`。生成到达固定首时刻 4.222 ms 和首包 stamp=2，以单个非负统一周期 Δ 表示 `arrival_i=4.222+(stamp_i−2)Δ`。图像横轴由 `inputs.json` 的八个刻度标定。原判据是除首个生成锚点外，所有生成、慢执行、快执行边界均落在原数字化图线 ±1 px 内，共 109 项。不得逐包改时刻。

原始参照 Δ=0.7745 ms 来自先前材料记录的注释值；独立估计则取保存的作者时间记录首尾差除 27。该估计不看图坐标。另剔除首尾两个生成锚点，在相同的 108 个边界上比较三个方案。实际到达基线直接使用同一输入 CSV 的 `shown_ms`。三者分别汇报，均不冒充表 I。没有训练、随机采样或选优；结果选择规则仅为上述全部 109 项同时满足。

## 完整区间算法

对每个 FIFO 边界，将时刻写成 Δ 的仿射函数的最大值。递推 `max(arrival, previous_finish)+service` 保持“若干一次函数最大值”的形式。对于允许窗 `[L,U]`，下界约束 `max(lines)≥L` 的首次可行点是各仿射函数越过 L 的最早点；上界 `max(lines)≤U` 要求每一条仿射函数均不超过 U。逐边界求出区间后取所有下界最大值和上界最小值，即得完整交集；若下界超过上界则报告冲突约束。非负周期域从 0 开始。该解析分段线性方法不作网格扫描。

## 输入、实现与复跑

使用的输入文件名：`results/atomflow-packets-20261217/comparison.csv`、`results/atomflow-timeline-20261215/inputs.json`。前者提供包 stamp 与作者记录到达时间；后者提供图像像素边界、距离及移除标记。实现和单测只依赖 Python 标准库。

在 `research/quantum-paper-lab/directions/rearrangement/` 运行：

```sh
python3 -B scripts/atomflow_clock.py --output results/atomflow-clock-20261218/metrics.json
python3 -B -m unittest discover -s tests -p test_atomflow_clock.py
```

拟合区间是图像坐标约束下的数学反演，不是实测时钟。单条轨迹、像素量化以及 FIFO 模型没有纳入的控制/传输开销限制外推。首尾斜率也只是原作者保存时间序列的粗估，不构成独立重复实验。
