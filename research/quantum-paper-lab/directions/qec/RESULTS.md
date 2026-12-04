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

[原指标、基线与结果](SNOWFLAKE_COMPARISON.md) · [全部指标](results/snowflake-stream-20261101/metrics.json) · [环境与命令](results/snowflake-stream-20261101/run.json) · 逐轮输入输出（公开版未附）

## Stim + PyMatching

d=3/5、4 种噪声，共 16,384 shots，记录逻辑错误和 95% 区间。

限制：通用表面码基线，不是 AlphaQubit、元 RL 或神经解码器复现。

[完整结果](results/mwpm-20261027/metrics.json) · [环境与命令](results/mwpm-20261027/run.json)

## 作者 BB72 + BP/OSD

3 个噪声点各 128 shots；p=0.005 时逻辑块错误 19/128。

限制：作者电路和传统解码对照；神经解码依赖 CUDA/Triton，本机未运行。

[完整结果](results/graphqec-20261027-r2/metrics.json) · [环境与命令](results/graphqec-20261027-r2/run.json)

## 神经解码器软件基准

Stim rotated_memory_z（d=3 主扫描、d=5 扩展，SD 噪声 p=0.005，轮数=d）上训练 MLP/3D-CNN/TCN/Transformer 四类神经解码器，训练集 3e3/3e4/1e5，8,000 shot 固定测试集，每 shot LER 与 Wilson 区间；MWPM 在由体积还原的同一探测事件上对照。

d=3 测试 LER：MLP 5.55%→0.83%→0.61%（1e5 样本低于 MWPM 0.76%），data-first 方向验证；3D-CNN 2.59%、TCN 4.86%、Transformer 4.32%（100k）未收敛，低于 MWPM。d=5（3e4、20 轮）：TCN/CNN 约 15.3% vs MWPM 0.43%，预算不足。W8/W4 权重 PTQ 对未收敛模型无判别力。本次未向 Stim 采样器传 seed，使用 OS 熵。统一入口退出码 0、用时 1,975 s（`--timeout 3000`）；3 项必要单测通过。

[方法、口径与原文对照](NEURAL_DECODERS_COMPARISON.md) · [完整指标](results/local-neural-decoders/metrics.json) · [环境与命令](results/local-neural-decoders/run.json)

## RL 控制量子纠错（正式对照）

独立 qec-rl-lab 以子模块归入（`third_party/qec-rl-lab`，钉 `1be3efa`；实现审查见 RL_QEC_LAB_REVIEW.md）。用其组件在论文 Fig S8 披露的全文预算（1000 epoch × 50 候选 × 36,000 周期 = 1.8×10⁹ 周期/运行）跑漂移频率对照：周期 {1000, 150, 75} × 熵 0.01 × seed {17, 29}，归一化改进 (采样−固定)/(oracle−固定)。

结果：周期 1000 为 +0.132/+0.131（引导稳定优于固定，向 oracle 收敛约 13%）；周期 150 为 −0.281/−0.304；周期 75 为 −0.893/−0.894（引导失效）。定性复现论文 Fig 5a“存在临界漂移频率”的结论；本地临界值位于 1/1000 与 1/150 之间，低于论文报告的 ~1/150——模型学习常数不可对齐，位置不逐点对照。运行须 `OMP_NUM_THREADS=1`（否则 Aer/OMP 导入时段错误）。

[方法、结果与原文对照](QEC_RL_STEERING_COMPARISON.md) · [汇总指标](results/qec-rl-steering-20261028/metrics.json) · [运行凭证（本地保留）](../../../../SYNC_SCOPE.md#未包含的已引用文件)

## 晚到丢失标记的有限模拟

Clifft 0.7.0 / Stim 1.16.0，d=3、四轮 Z 重复码；三个固定种子共 60,000 shots，无训练或后选择。无 herald 错 878 次（1.463333%），有 herald 错 859 次（1.431667%）；修复 137、破坏 118，配对收益区间跨零，seed 102 退步。模型期望有小幅收益，样本未证明稳定优势。

完整历史下，等待覆盖 herald 延迟的提交值与离线有标记逐条一致；提前提交得到无标记答案，晚到后可修订 255 条但不覆盖原提交。interval 为抽象时间，未运行真实探测、无限流或硬件反馈，`paper_reproduced=false`。

main 墙钟 12.106797 秒、CPU 6.699653 秒，峰值 RSS 48 MiB。六项测试通过。外层 time 因 sysctl 权限返回 1，模拟内部已完成；不补造独立子进程退出码或重复采样。

[完整报告与轨迹](DELAYED_LOSS_COMPARISON.md) · [固定设置](DELAYED_LOSS_PROTOCOL.md) · [指标](results/delayed-loss-20261101/metrics.json) · [运行](results/delayed-loss-20261101/run.json) · 执行说明（公开版未附）

## 等待丢失信息的代价

复用旧样本的解析扫描已完成；四项单元测试通过，命令正常退出。单独增加等待可能抵消小幅解码收益，共同截止则须给双方计入相同存储代价；样本区间仍跨零。新增结果是下游任务的条件错误与丢失或错误概率，没有运行新的物理等待电路，仍为 `paper_reproduced=false`。

公开实验用于解释时间组成，尚不能标定本地有效逻辑通道或实际毫秒上限。[报告与成本](WAITING_COST_COMPARISON.md) · [固定设置](WAITING_COST_PROTOCOL.md) · [指标](results/waiting-cost-20261101/metrics.json) · [运行](results/waiting-cost-20261101/run.json)

## 复跑与历史记录

统一入口拒绝覆盖已有结果，复跑需换一个输出目录。每次记录依赖、命令、输入/源码哈希与原始指标；源码后续修改不会回写旧记录。结果中的本机绝对路径仅表示当时运行位置，复跑请使用当前 checkout 路径。

初次失败目录保留（若有）；catalog/runs.json 指向成功重跑的目录，不把失败计为通过。
