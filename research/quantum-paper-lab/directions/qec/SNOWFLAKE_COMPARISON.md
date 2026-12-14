# Snowflake 逐轮解码与 FM(UF) 对照

日期：2026-11-01。[运行约定](SNOWFLAKE_PROTOCOL.md) · [逐轮方案研究](../../docs/NEUTRAL_ATOM_STREAMING_DECODING.md) · [原始指标](results/snowflake-stream-20261101/metrics.json) · [环境与命令](results/snowflake-stream-20261101/run.json)

复用 Tim Chan 的作者实现 localuf，在论文的通用表面码模型上完成了两个小码距的连续流运行。p=0.005 时，Snowflake 的每 d 轮逻辑翻转频率在 d=3、5 上分别比原文 FM(UF) 基线低 14.53%、27.39%；本机 Python 仿真耗时更长。短流展示了逐层输入、跨轮状态和非零底层修正输出。

完成范围为 `author_code_small_grid_streaming`，`paper_reproduced=false`。这次结果说明作者逐轮算法可以在本机运行，并在这两个点上得到较低翻转频率；尚未覆盖论文全网格、分布式速度对照或中性原子丢失任务。原中性原子论文仍是 `author_partial`。

## 1. 问题与原文比较对象

![Snowflake 如何连续输出修正？ 输入新一层检测事件，表面码层随时间先后到达 → 更新跨轮状态，在窗口内延续簇和修正信息 → 提交底层修正，较新的层继续保留在窗口 → 统计持续流，与 FM(UF) 比较翻转频率及仿真用时。](figures/snowflake-comparison.svg)

逐轮解码需要保留未完成的推断，在新检测事件到来时继续计算，并提交较早部分的修正。Snowflake 使用 frugal 方案，每次窗口前进一层；FM(UF) 则在带未来缓冲的窗口内运行 Union–Find，再提交旧区。两者都是传统方法，无神经网络训练。

原文 §5.1、Fig. 1 比较 d=3,5,…,17、多档 p，每点采样 10⁴–10⁷ 组 d 轮。主指标是逻辑翻转频率；论文所述寿命平均提高 24.9(5)% 来自完整所测网格，不是“错误率下降 24.9%”。§5.2 的速度比较对象是 FM(Macar)，以分布式通信 timestep 计量，不能用这里的 FM(UF) Python 墙钟替代。[S1]

## 2. 模型、预算与统计方式

| 项目 | 本地设置与原文关系 |
| --- | --- |
| 物理模型 | 作者非旋转 surface code，Z memory，电路级 balanced noise；`(p_M,p_1,p_2)=(8/15,4/5,1)p`，`demolition=False, monolingual=False`，对应原文 Appendix A |
| Snowflake | c=1、b=2 floor(d/2)，本次奇数 d 下窗口高 h=d；`schedule='2:1', merger='slow', unrooter='full'`，保留默认邻居顺序。显式 slow 对应 Appendix D.3 的 syncing 先于 flooding，当前库默认 fast 未采用 |
| 原文准确率基线 | 作者 Forward + UF，c=b=d，`dynamic=False, inclination='default'` |
| 正式预算 | p=0.005、d=3/5，每方法每码距 3 条流，每流稳态 n=10000 组 d 轮，共 12 条流 |
| 选取规则 | 正式预算在运行前固定；全部种子保留，无训练、无挑选最好种子。先导运行仅估计成本，没有按其效果挑配置 |
| 补充测量 | 短流输出、本机墙钟/CPU/RSS、作者返回 timestep；与论文主指标分开 |

主指标沿用作者返回值：

```text
f_hat = logical_flips / (noisy_rounds / d)
      = logical_flips / denominator_d_round_groups
```

`steady_groups=10000` 不是完整分母。保留作者起止边界后，本设置每流分母为 10002 组 d 轮，每格合计 30006 组；Snowflake 的无噪清空轮不加入该分母。每条流是持续演化过程，不能把这些组当成独立 Bernoulli shots，也不能套用已有按 shot 统计的 Wilson 区间。下表 SD 是三个流频率的描述性样本标准差，不是置信区间。分母相同，因此汇总频率也等于三流频率的算术均值。

两方法使用同一模型与预算，但不是相同错误轨迹，不作配对统计。Python `random.seed` 和 `PYTHONHASHSEED=0` 已记录；UF 的对象集合遍历另有跨进程随机性限制，见第 6 节。

## 3. 主指标与全部连续流

| d | 方法 | 翻转数/组数 | 每 d 轮翻转频率 f_hat | 跨流样本 SD |
| --- | --- | --- | --- | --- |
| 3 | Snowflake | 812/30006 | 0.02706125 | 0.00126597 |
| 3 | FM(UF) | 950/30006 | 0.03166033 | 0.00196514 |
| 5 | Snowflake | 684/30006 | 0.02279544 | 0.00104382 |
| 5 | FM(UF) | 942/30006 | 0.03139372 | 0.00190487 |

| d | 频率相对下降 `1−f_SF/f_UF` | 寿命点估计增加 `f_UF/f_SF−1` |
| --- | --- | --- |
| 3 | 14.53% | 17.00% |
| 5 | 27.39% | 37.72% |

两个点上的方向与论文的准确率结论一致，但无法由此推断阈值、全网格平均收益或稳定的普适优势；也没有重现论文的 24.9(5)% 全网格寿命结论。

全部正式流如下；种子标签为 101/102/103，实际种子为 `label + 10000*d + 1000000*method_index`，Snowflake 的 method_index=0，FM(UF)=1。没有丢弃表现差的流。

| d | 方法 | 实际种子 | 翻转数/组数 | 每 d 轮翻转频率 | 模拟墙钟 秒 |
| --- | --- | --- | --- | --- | --- |
| 3 | Snowflake | 30101 | 261/10002 | 0.02609478 | 5.257 |
| 3 | FM(UF) | 1030101 | 327/10002 | 0.03269346 | 1.821 |
| 3 | Snowflake | 30102 | 266/10002 | 0.02659468 | 5.130 |
| 3 | FM(UF) | 1030102 | 294/10002 | 0.02939412 | 2.073 |
| 3 | Snowflake | 30103 | 285/10002 | 0.02849430 | 5.195 |
| 3 | FM(UF) | 1030103 | 329/10002 | 0.03289342 | 1.800 |
| 5 | Snowflake | 50101 | 233/10002 | 0.02329534 | 49.897 |
| 5 | FM(UF) | 1050101 | 325/10002 | 0.03249350 | 9.658 |
| 5 | Snowflake | 50102 | 235/10002 | 0.02349530 | 50.830 |
| 5 | FM(UF) | 1050102 | 292/10002 | 0.02919416 | 9.575 |
| 5 | Snowflake | 50103 | 216/10002 | 0.02159568 | 51.184 |
| 5 | FM(UF) | 1050103 | 325/10002 | 0.03249350 | 9.773 |

完整精度与每流 CPU、内存字段保留在 [records.jsonl](results/snowflake-stream-20261101/records.jsonl) 和 metrics 中。正式运行及先导运行的四种方法/码距组合在零噪声下均为零逻辑翻转。

## 4. 实际逐轮输入与底层输出

短流使用 d=3、p=0.005、seed=4242、稳态 10 组 d 轮，共调用 `decode` 42 次：3 次预热、30 次稳态、3 次末端有噪声、6 次无噪清空。共有 7 次非零底层输出，索引为 5、9、21、23、26、31、34；最终残余缺陷为 0，逻辑翻转数为 0，主指标分母为 12 组。短流用于观察执行过程，不并入正式效果统计。

`floor_bits` 是**本次 drop 时、加载当前输入之前，即将移出窗口的图边修正**。它处理的是较早区域，因此当前 `input_defects=[]` 仍可能输出旧修正；末尾一步输出全零也不表示此前没有修正。位序见 [trace-metadata.json](results/snowflake-stream-20261101/trace-metadata.json) 的 `floor_edge_order`，图边包含时间方向，不能直接解释为装置数据比特的门指令。

下面打印部分实际中间结果，索引从 0 开始：

| 调用索引 | 阶段 | 本轮输入缺陷 | 移出图边修正 floor_bits | all timestep | 调用后残余缺陷 |
| --- | --- | --- | --- | --- | --- |
| 5 | steady | `[]` | `0000000000000000000000000001` | 5 | 0 |
| 21 | steady | `[]` | `0000001000000000000000000000` | 6 | 1 |
| 23 | steady | `[[1,0,2]]` | `0000000000000000000100000000` | 5 | 1 |
| 34 | terminal_noisy | `[]` | `0000000000001000000000000000` | 4 | 0 |
| 41 | cleanse | `[]` | `0000000000000000000000000000` | 4 | 0 |

完整 [round-trace.jsonl](results/snowflake-stream-20261101/round-trace.jsonl) 保存每次调用。仅用已保存检测事件重放时，逐轮 floor_bits 和 timestep 与原流一致。这表明该例的解码输出不需要采样器的错误真值；仿真的 `pairs` 同时混入真实错误，仍不能把它当独立修正接口。`Frugal.advance` 自身还负责随机采样，是仿真推进 API；本轮没有把它包装成设备输入接口。[S2]

## 5. 运行成本与前置开销

| d | 方法 | 三条流模拟墙钟 秒 | 三条流模拟 CPU 秒 |
| --- | --- | --- | --- |
| 3 | Snowflake | 15.582 | 15.569 |
| 3 | FM(UF) | 5.695 | 5.614 |
| 5 | Snowflake | 151.912 | 151.592 |
| 5 | FM(UF) | 29.006 | 28.987 |

正式 12 流模拟共 **202.195 秒墙钟、201.761 秒 CPU**；完整命令墙钟 **226.947 秒**。正式 12 流单独构造共 0.02377 秒，但这不是整命令全部初始化时间：首次零噪声 Snowflake 构造为 23.908 秒，日志同时记录 Matplotlib font cache 提示，不能将该耗时全部归因于算法。完整命令另含启动、零噪声检查、短流及输出。

进程累计峰值 RSS 为 **225.9375 MiB**（236912640 字节）。它包括解释器、依赖和数据，是同一进程的累计峰值，不能拿各条 RSS 相减当作两方法的独占内存。环境为 Python 3.11.15、macOS 26.4.1 ARM64、localuf 3.4.4；依赖版本见 run.json。

模拟计时包括采样、解码、真值统计、预热和清空，不含该流的构造、模块导入或安装。`wall_seconds_per_noisy_round` 只是摊销值；短 trace 的 `decode_wall_seconds` 也只计 Python 调用，两者均不是从读出到反馈的在线响应延迟。Snowflake 在本机更慢，不能据此否定或支持其分布式硬件速度结论。

作者返回的 Snowflake `all` timestep 按稳态每 d 轮汇总，逐流如下。这些是仿真通信步数，不是秒，也未作硬件时钟换算。

| d | 种子 | 每 d 轮计数样本数 | 平均 timestep | 最小–最大 |
| --- | --- | --- | --- | --- |
| 3 | 30101 | 10000 | 15.3886 | 12–42 |
| 3 | 30102 | 10000 | 15.3820 | 12–34 |
| 3 | 30103 | 10000 | 15.3552 | 12–34 |
| 5 | 50101 | 10000 | 37.3984 | 20–89 |
| 5 | 50102 | 10000 | 37.3648 | 20–89 |
| 5 | 50103 | 10000 | 37.1900 | 20–122 |

前置过程单独保留在 [preparation.md](results/snowflake-preflight-20261101/preparation.md)：公开 GitHub/arXiv 获取成功；搜索服务调用失败后直接读取一手来源。检索和下载总墙钟未完整记录。uv 输出 Prepared 45 packages in 11m 59s、Installed 58 packages in 261ms，这些不属于解码成本。独立 `.venv-snowflake` 未替换已有中性原子环境；另生成的 cached-requirements 仅作记录，实际未据其重装。

作者三个集成测试文件覆盖 Frugal、Forward、Snowflake，共 **22 passed、1 warning**（未知 `asyncio_mode` 配置）；pytest 报告 8.84 秒，外层命令 37.048 秒。测试日志（公开版未附）保留输出。先导运行每流 100 组，完整命令 24.661 秒，仅用于估计正式成本约 203 秒；[先导结果](results/snowflake-pilot-20261101/run.json)未并入正式统计。

## 6. 仍有的差异与限制

1. **UF 种子不保证跨进程逐位一致。** 作者 `active_clusters` 为对象 set，`BaseCluster` / `_Cluster` 没有自定义 hash/eq。固定 Python 随机种子和 hash seed 不足以固定这一遍历次序。本轮保留作者算法与全部输出，未为了确定性排序集合，也未完成跨进程重复研究。
2. **计数注释与观测存在差异。** Frugal docstring 描述 2:1 下 all−merging 为每组 3d；本短流实测为每次调用 4。这里保留作者实际返回计数，没有修改算法或将步数解释为硬件周期；对应理论计数与当前版本实现的差别仍需单独厘清。
3. **预算仅覆盖两个点。** 三条流给出描述性波动，不能支持全图、阈值或极端延迟结论；未跑 FM(Macar)，没有论文速度对照。
4. **原子丢失和硬件反馈尚未接入。** 输入是模拟 detector 节点，不是中性原子 0/1/2 测量；延迟丢失、门取消、读出到达时刻和控制器输出仍缺。既有中性原子作者权重推理与本结果分开比较。

## 7. 复跑入口、版本与研究联系

优先直接阅读已有结果，避免覆盖或重复采样。需要另行复跑时，在 QEC 目录准备固定 checkout 与独立环境，再在研究仓库根目录使用尚不存在的输出目录：

```sh
python3 scripts/run_experiment.py qec-snowflake-stream \
  --upstream directions/qec/.upstream/localuf \
  --output directions/qec/results/local-snowflake-stream \
  --timeout 900
```

环境准备见 [README](README.md#环境与运行)。本地包装只直接调用作者 `Surface`、`Snowflake`、`UF`、`Frugal.run`、`Forward.run` 并记录结果，没有重写解码算法。固定脚本与协议哈希保存在 metrics/run 中；后续解释文档不回写历史运行。

- **S1 原文**：Tim Chan，*Snowflake: A Distributed Streaming Decoder*，[arXiv:2406.01701v3](https://arxiv.org/html/2406.01701v3)，2026-03-15；[Quantum 10, 2033](https://doi.org/10.22331/q-2026-03-20-2033)，2026-03-20。采用 §4、§5.1–5.2、Appendix A、D、E 的相关算法、噪声、结果及边界说明；不是整篇逐页或全图复现。
- **S2 作者工程**：[localuf 固定提交](https://github.com/timchan0/localuf/tree/daf81a10ed5d201c0bcaf6a1d5cdc6563a06b96c)，2026-04-15，3.4.4，MIT。checkout 位于本方向 `.upstream/localuf`，已跟踪源码未修改；[本地脚本](scripts/snowflake_stream.py)负责小网格与轨迹输出。

结果通过 `qec-snowflake-stream` 与 `local-snowflake-stream` 数据卡进入[知识索引](../../catalog/knowledge.json)。它为已有[逐轮方案研究](../../docs/NEUTRAL_ATOM_STREAMING_DECODING.md)补上实际运行，也为比较神经路线提供传统流式机制的参考；尚不构成中性原子或 AlphaQubit 的同任务基线，不增加完整复现论文数。
