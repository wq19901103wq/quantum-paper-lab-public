# 纠错与神经解码运行记录

日期：2026-11-01。以下是基线、作者工程部分运行或参考实现；未完整复现论文。
本页是早期运行的选择性记录，不覆盖之后的结果；完整清单与状态见 [PAPERS.md](PAPERS.md)，数字以各次运行的 `metrics.json`/`run.json` 为准。

![归档重算与晚到标记实验各能回答什么？ 真实四轮存储归档，按原权重与原输入做离线推理 → 归档曲线，比较 MLE、神经集成和混合解码。另一路从本地丢失模型，逐轮发送事件，按规定时刻给标记 → 提交的代价，比较立即提交与等标记的错误率和等待。](figures/results.svg)

## 中性原子作者归档解码

真实中性原子四轮表面码存储数据，d=3/5、十配置、100 个作者模型；本机推理和原 Notebook 汇总得到的 12 项 LEPR、6 项抑制比均与归档已存输出一致。d=5 的混合解码优于同数据的 MLE 和神经集成，d=3 则略逊于神经集成。

完成范围仅为归档权重推理与分析：MLE 使用作者缓存，未重训、未重建求解器。正式发表版与早期归档的网络及训练配置差异仍保留。

[原指标、基线与结果](NEUTRAL_ATOM_DECODING_COMPARISON.md) · [全部指标](results/neutral-atom-decoding-20261101-r2/metrics.json) · [环境与命令](results/neutral-atom-decoding-20261101-r2/run.json)

## 中性原子解码收益与成本

复用已有预测与作者模型，比较 K=1/2/5/10 固定前缀；沿用原 LEPR，并记录两个成本配置、三种 batch、两遍 CPU 时间及存储。五模型的张量与 checkpoint 约减半，本次单条调用也更快，但 d=5 Hybrid 错误率上升；d=3 的小差异不构成普适优势。批量时间波动与单采样块设置保留在报告中。

本轮为 `local_extension`，未训练；传统 MLE 使用作者缓存，完整混合解码在线成本尚未测量。论文仍为部分复现。

[收益与成本报告](NEUTRAL_ATOM_DECODING_COST_COMPARISON.md) · [全部指标](results/neutral-atom-decoding-cost-20261101-r2/metrics.json) · [环境与命令](results/neutral-atom-decoding-cost-20261101-r2/run.json)

## Snowflake 逐轮解码与 FM(UF)

直接复用作者 localuf 3.4.4，在非旋转表面码 Z memory、电路级 balanced noise 下运行 p=0.005、d=3/5 小网格；每方法每码距三条连续流，每流稳态 10000 组 d 轮。含作者起止边界后，每格分母为 30006 组。

| d | Snowflake 每 d 轮翻转频率 | FM(UF) 每 d 轮翻转频率 | 相对下降 |
| --- | --- | --- | --- |
| 3 | 812/30006 = 0.02706125 | 950/30006 = 0.03166033 | 14.53% |
| 5 | 684/30006 = 0.02279544 | 942/30006 = 0.03139372 | 27.39% |

正式模拟共 202.195 秒，完整命令 226.947 秒，进程累计峰值 RSS 225.9375 MiB；Snowflake 在本机 Python 仿真中更慢。独立短流的 42 次调用产生 7 次非零底层图边输出，仅用检测事件重放也得到一致输出。三个作者集成测试文件的 22 项测试通过。

这是作者代码的小网格运行：连续流频率不是独立 shot 概率，计时含采样和真值统计；未跑全网格或 FM(Macar)，也未接入原子丢失及设备反馈，不能称为中性原子实时复现。UF 跨进程随机性与通信计数说明的差异保留在报告中。

[原指标、基线与结果](SNOWFLAKE_COMPARISON.md) · [全部指标](results/snowflake-stream-20261101/metrics.json) · [环境与命令](results/snowflake-stream-20261101/run.json) · [逐轮输入输出](results/snowflake-stream-20261101/round-trace.jsonl)

## Stim + PyMatching

d=3/5、4 种噪声，共 16,384 shots，记录逻辑错误和 95% 区间。

限制：通用表面码基线，不是 AlphaQubit、元 RL 或神经解码器复现。

[完整结果](results/mwpm-20261027/metrics.json) · [环境与命令](results/mwpm-20261027/run.json)

## 作者 BB72 + BP/OSD

3 个噪声点各 128 shots；p=0.005 时逻辑块错误 19/128。

限制：作者电路和传统解码对照；神经解码依赖 CUDA/Triton，本机未运行。

[完整结果](results/graphqec-20261027-r2/metrics.json) · [环境与命令](results/graphqec-20261027-r2/run.json)

## 神经解码器软件基准

表 19 的均匀噪声 MWPM 已完成十组独立仿真。同表列出了论文的 TCN 直接测试与微调结果。本机已完成两个码距的 TCN 训练测速，原批量的内存需求及未公开的在线轮长仍限制同条件重训。表 9 的神经网络参数量及此前两组小型 MLP 训练结果见同一报告。[论文与本次结果逐项对照](NEURAL_DECODERS_COMPARISON.md) · [表 19 逐种子记录](results/yan-tables-20261211/table19.json) · [TCN 训练测速](results/yan-tcn-capacity-20261211/mps-batch-scaling.json) · [表 9 逐模型计数](results/yan-tables-20261211/table9.json)

早期本地简化网络仅使用 Clifford 门后的噪声，d=3、10 万训练条数、8,000 条测试时 MLP 错误率为 0.61%，匹配基线为 0.76%。该次运行使用不同于论文的噪声和模型，未固定 Stim 种子，数据规模对原模型的作用仍须按原条件比较。[历史指标](results/local-neural-decoders/metrics.json) · [历史运行](results/local-neural-decoders/run.json)

## RL 控制量子纠错

[图 5c 逐门对齐的规模对照](SIVAK_EMBEDDED_COMPARISON.md)把码距 13 嵌入 15，复用大电路的八条训练，按相同的逐门灵敏度、初值和探索扰动重训小电路。控制量增加 34.13%，式 (8) 的学习速度从原图估算下降 5.54%，本地下降 2.64%。删去第 4 组后本地转为上升 1.00%。直接更新条件一致的 467 对门，超额错误率衰减速度下降 0.35%。边界仍会通过邻居影响训练，整码变化方向未定，仍为部分复现。[按种子比较](results/rl-qec-embedded-20261214/changes.png) · [局部范围](results/rl-qec-embedded-20261214/region.png) · [实验方案](results/rl-qec-embedded-20261214/protocol.md)

[图 5c 的训练种子差异与测量波动](SIVAK_DISPERSION_COMPARISON.md)复用端点复测后的全部计数。码距从 13 增至 15，式 (8) 学习速度从原图估算下降 5.54%，本地下降 1.17%。逐次在一个码距去掉一组训练，本地变化为 −3.22% 至 +2.69%。固定 12 个拟合中心，测量标准误约 5.51 个百分点，共享理想参照约占测量方差的 51.45%。每个码距只有四个独立种子，未能分清训练差异和测量起伏，仍为部分复现。[种子对照图](results/rl-qec-dispersion-20261214/dispersion.png) · [更换拟合窗口](results/rl-qec-dispersion-20261214/windows.csv) · [统计方案](results/rl-qec-dispersion-20261214/protocol.md)

[图 5c 的理想参照与差分端点复测](SIVAK_ENDPOINTS_COMPARISON.md)仍为部分复现。沿用 24 条训练，新增约 5.03 亿次十周期存储。码距 13、15 的理想参照区间再缩窄 17.06%、16.08%。码距从 13 增至 15 时，式 (8) 的学习速度在原图下降约 5.54%，本地下降 1.17%。联合重抽测量的中央 95% 范围为 −12.17% 至 +11.50%。去掉首个拟合中心时，本地转为上升 2.67%，变化方向仍不确定。[原图对照](results/rl-qec-endpoints-20261214/matched.png) · [拟合轮次的影响](results/rl-qec-endpoints-20261214/windows.png) · [新增采样方案](results/rl-qec-endpoints-20261214/protocol.md)

[图 5c 三个相近码距的学习速度](SIVAK_MATCHED_COMPARISON.md)仍为部分复现。复用 20 条训练，补足码距 11 的四条，三个码距各有四个种子、两套门灵敏度。新增理想参照后，码距 11、13、15 的参照区间分别缩窄 51.6%、17.6%、18.3%。按式 (8)，原图的 100γ 约为 0.7952、0.8492、0.8022，本地为 0.8388、0.8413、0.8338。13→15 的变化为原图 −5.54%、本地 −0.89%。重抽测量的中央 95% 范围仍为 −13.26% 至 +13.61%，无法确定速度变化的方向。[原图散点与本地结果](results/rl-qec-matched-20261214/matched.png) · [逐组拟合](results/rl-qec-matched-20261214/fits.csv)

[图 5c 的规模效应对训练种子和理想参照有多敏感？](SIVAK_SEEDS_COMPARISON.md) 每个码距用四个训练种子和两套门灵敏度。码距从 13 增至 15，按式 (8) 从图 5b 同轮重算的速度下降 5.54%。固定全部 16 条训练，只换一批理想参照，本地变化从 −1.92% 转为 +3.93%。按约定合并参照后为 +0.97%，与原图相差 6.51 个百分点。直接拟合图 5c 散点，原图 −3.99%，本地 +2.12%。固定训练的联合测量区间仍覆盖 −12.42% 至 +17.19%，无法判定变化方向或确认规模无关。仍为部分复现。[测量波动](results/rl-qec-seeds-20261214/reference/reference.png) · [散点对照](results/rl-qec-seeds-20261214/reference/seeds.png) · [拟合结果](results/rl-qec-seeds-20261214/reference/fits.csv)

[图 5c 局部电路相近时的整套系统对照](SIVAK_PRECISION_COMPARISON.md)仍为部分复现。码距 13 和 15 的门类别分布重叠 94.06%，控制量增加 34.13%。复用码距 11、13、15 的 12 条训练，新增约 9.06 亿次十周期存储解码。第 220–330 轮，码距从 13 增至 15，按式 (8) 从图 5b 重算的学习速度下降 5.54%，本地下降 4.52%。直接拟合图 5c 散点时，原图下降 3.99%，本地同坐标下降 3.11%。式 (8) 的本地变化区间缩窄约 54%，仍覆盖 −21.34% 至 +18.75%，两套门灵敏度下的变化方向相反。区间只含解码抽样误差。[对照图](results/rl-qec-precision-20261214/precision.png) · [计数](results/rl-qec-precision-20261214/counts.csv) · [逐组速度](results/rl-qec-precision-20261214/fits.csv)

[图 5c 换一组门灵敏度后的对照](SIVAK_SIZE_COMPARISON.md)仍为部分复现。七个码距各用两套灵敏度和相同的两个训练种子。接近最优的第 220–330 轮，码距从 3 增至 15，按式 (8) 重算的原图学习速度上升 12.66%，旧组下降 4.51%，新组上升 21.66%。两组均值上升 8.54%，解码抽样的 95% 区间为 −24.46% 至 +47.80%。按相近进度比较则原图下降 26.94%，本地下降 4.58%，仅 3,129/10,000 次抽样保留足够的点。未看到稳定减速，也无法判定速度与规模无关。[对照图](results/rl-qec-size-20261214/size.png) · [逐距系数](results/rl-qec-size-20261214/slopes.csv) · [成对变化](results/rl-qec-size-20261214/trends.csv)

[图 5c 的学习速度与码距](SIVAK_SPEED_COMPARISON.md)仍为部分复现。固定每门 30 个控制量，保留先导组，每个码距再做两次独立训练。按补充材料式 (8)，从 d=3 到 15，第 130–180 轮的收敛系数原图下降 26.8%，本地下降 17.8%。第 220–280 轮原图上升 11.7%，本地上升 5.7%。延长后，[按轮次与按进度比较](results/rl-qec-speed-20261214/matching.png)得出不同方向。第 220–330 轮本地上升 7.1%，按剩余差距 10.24% 至 21.95% 选点则下降 5.8%。后段三次训练的变化方向不一致，且每个码距只有一个物理噪声实例，无法确认近优速度与规模无关。[同纵轴对照图](results/rl-qec-speed-20261214/stages.png) · [中段](results/rl-qec-speed-20261214/trends.csv) · [后段](results/rl-qec-speed-20261214/near/trends.csv)

[图 5b、5c 的奖励基线对照](SIVAK_THRESHOLD_COMPARISON.md)固定每门 30 个控制量，比较两种奖励基线初值。用独立样本估计初值后，七个码距都下穿论文阈值。按门类型分组，交叉位置比论文高 3.82%。在 67 个同码距、同轮次的点上，按倒数公式估计的合并斜率比原图重算值低 2.42%。训练前和理想控制仍没有一个码距同时达到 ±20%。下文 21 组为首批训练。[对照图](results/rl-qec-threshold-20261214/pilot/comparison.png) · [逐组结果](results/rl-qec-threshold-20261214/pilot/metrics.json)

[Stim 对照](SIVAK_STIM_COMPARISON.md)按图 S8 的完整预算跑了 4 个漂移周期、3 档探索。周期 1000 时只有中档通过累计收益和曲线误差要求，低档的收益高于原图。周期 150 时，中档的随机收益为 −0.061，均值收益为 +0.123。[12 组汇总](results/rl-qec-stim-20261213/metrics.json)

[图 5b、5c 对照](SIVAK_SCALING_COMPARISON.md)在 14 条电路上核对控制量与探测器依赖。图 5b 的交叉阈值从原图复算约为 1.795×10⁻³。图 5c 的 315 个配对点与倒数公式更接近，原训练配置仍有缺口。[统计和差值](results/rl-qec-scaling-20261213/metrics.json)

[图 5b、5c 独立训练](SIVAK_STATIC_COMPARISON.md)覆盖 7 个码距、每门 3 档控制量。交叉位置为 2.677×10⁻³，较论文 1.79×10⁻³ 高 49.6%。在可估计的码距上，每门控制量越多，学习越慢。按倒数坐标，三档斜率比原图低 51.0%、69.4%、62.0%。d≥9 最优参照的失败计数不足。[21 组汇总](results/rl-qec-static-20261213/metrics.json) · [单位换算诊断](results/rl-qec-static-20261213/units.png)

[图 5b 第 500 轮与各自理想控制的距离](SIVAK_STATIC_COMPARISON.md#第-500-轮离理想控制还有多远)按补充 VI B 的相对抑制因子比较。P=30 的七个码距，本地同时 95% 上限都低于原图读数。d=15 的理想控制与末轮分别测到 0 和 17 次失败，原图约 93.09%，本地上限 88.99%。单个时刻不用于推断学习速度。[逐组上限](results/rl-qec-paired-20261213/endpoint.csv)

[图 5b 起点和理想控制](SIVAK_STATIC_COMPARISON.md#同一批失败怎样换算每周期错误率)复用已有失败数。按单比特门和 CZ 分组时，两种换算使七个起点落入容差，三个理想点仍仅一个达标。放开底噪比例后，三种分组在给定的本地条件下仍无法同时解释两端。[相对差图](results/rl-qec-paired-20261213/readout.png)

[图 5b 与 5c 共用计数的检验](SIVAK_STATIC_COMPARISON.md#两幅图能否由同一批整数计数得到)覆盖 d=13、15 的 70 个点。假设未平滑、共用计数且每点评估 5 亿次，三种换算都超出设定的读图误差。10 亿次在较宽误差下有两种解释，实际次数仍未知。

[图 5b 重抽初值与独立复测](SIVAK_STATIC_COMPARISON.md#重抽初值能解释图-5b-的偏差吗)按控制通道分组，三套底噪共用 256 组随机输入，d=7 的 1,001 个训练前测试点均偏高。第三套用原图事后选参，理想控制 d=3、5、7 的复测值相对原图分别为 −19.84%、+0.50%、+22.18%。只有 d=5 的同时置信区间完全落在 ±20% 内。[对照图](results/rl-qec-paired-20261213/instances.png) · [复测计数](results/rl-qec-paired-20261213/ideal_confirm.csv)

固定同一门噪声实例，在图 S8 的 4 组重点条件下各补跑两次。[三组采样种子](results/rl-qec-stim-20261213/repeats/summary.csv)均显示周期 1000 时弱探索收益最高，与原图的中档最高不同。周期 150 时中档的净收益均为负。

[12 次追加训练](results/rl-qec-stim-20261213/diagnostics/summary.csv)分别改变学习率和熵权重。强档试错代价偏高，弱档后半周跟踪比原图好。熵权重减半后中档排第一，但强档收益符号与原文相反。[三档收益与弱档跟踪曲线](results/rl-qec-stim-20261213/diagnostics/exploration.png)

[Qiskit 旧对照](QEC_RL_STEERING_COMPARISON.md)使用 qec-rl-lab 1be3efa，在周期 1000、150、75 各测两个种子，只用了一个熵系数。本地曾混用两版策略损失，保留[六组原值](results/qec-rl-steering-20261028/metrics.json)。[公开仓库复查](RL_QEC_LAB_REVIEW.md)重算了唯一完整轨迹，实际收益约 0.132，图 S8a 约 0.797。[图 5b 新对照](SIVAK_STATIC_COMPARISON.md#旧项目的底噪能解释图-5b-吗)显示，移用旧项目两档底噪不能同时解释横轴与逻辑错误率。

## 晚到丢失标记的有限模拟

Clifft 0.7.0 / Stim 1.16.0，d=3、四轮 Z 重复码；三个固定种子共 60,000 shots，无训练或后选择。无 herald 错 878 次（1.463333%），有 herald 错 859 次（1.431667%）；修复 137、破坏 118，配对收益区间跨零，seed 102 退步。模型期望有小幅收益，样本未证明稳定优势。

完整历史下，等待覆盖 herald 延迟的提交值与离线有标记逐条一致；提前提交得到无标记答案，晚到后可修订 255 条但不覆盖原提交。interval 为抽象时间，未运行真实探测、无限流或硬件反馈，`paper_reproduced=false`。

main 墙钟 12.106797 秒、CPU 6.699653 秒，峰值 RSS 48 MiB。六项测试通过。外层 time 因 sysctl 权限返回 1，模拟内部已完成；不补造独立子进程退出码或重复采样。

[完整报告与轨迹](DELAYED_LOSS_COMPARISON.md) · [固定设置](DELAYED_LOSS_PROTOCOL.md) · [指标](results/delayed-loss-20261101/metrics.json) · [运行](results/delayed-loss-20261101/run.json) · [执行说明](results/delayed-loss-20261101/execution-notes.json)

## 等待丢失信息的代价

复用旧样本的解析扫描已完成；四项单元测试通过，命令正常退出。单独增加等待可能抵消小幅解码收益，共同截止则须给双方计入相同存储代价；样本区间仍跨零。新增结果是下游任务的条件错误与丢失或错误概率，没有运行新的物理等待电路，仍为 `paper_reproduced=false`。

公开实验用于解释时间组成，尚不能标定本地有效逻辑通道或实际毫秒上限。[报告与成本](WAITING_COST_COMPARISON.md) · [固定设置](WAITING_COST_PROTOCOL.md) · [指标](results/waiting-cost-20261101/metrics.json) · [运行](results/waiting-cost-20261101/run.json)

## 复跑与历史记录

统一入口拒绝覆盖已有结果，复跑需换一个输出目录。每次记录依赖、命令、输入/源码哈希与原始指标；源码后续修改不会回写旧记录。结果中的本机绝对路径仅表示当时运行位置，复跑请使用当前 checkout 路径。

初次失败目录保留（若有）；catalog/runs.json 指向成功重跑的目录，不把失败计为通过。
