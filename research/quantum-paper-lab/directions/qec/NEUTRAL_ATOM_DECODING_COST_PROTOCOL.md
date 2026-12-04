# 中性原子解码收益与成本：运行前约定

日期：2026-11-01。承接[作者归档重算](NEUTRAL_ATOM_DECODING_COMPARISON.md)，本轮是固定权重的本地集成规模研究。论文复现状态仍为部分完成。

## 问题与比较条件

![怎样避免事后挑出表现最好的子集？ 预定模型编号，始终取编号零到 K−1 → 固定集成规模，分别取 1、2、5 和 10 个模型 → 重算相同样本，沿用原阈值与组合权重 → 分开计量，整组报告错误率，在指定配置计时。](figures/neutral-atom-decoding-cost-protocol.svg)

减少神经模型数量能节省多少计算，是否损失解码效果？沿用作者四轮、d=3/5、X/Z 与四象限真实存储数据，以及原文 LEPR、阈值和等权聚合。原文模型、训练预算、基线和正式版/归档差异见[原协议](NEUTRAL_ATOM_DECODING_PROTOCOL.md)。传统 MLE 使用作者缓存；十模型 ML、Hybrid 为已重算参照。新训练步数为 0，不把少加载模型说成训练成本已经降低。

在读取新结果前固定：各配置用编号 **0 到 K−1** 的 checkpoint，K=1、2、5、10；不挑测试效果最好的模型。复用 `neutral-atom-decoding-20261101-r2` 全部十配置逐模型预测，重算 ML、Hybrid 与 bare 补充结果。Hybrid 权重仍为 1:0.4。主指标为 %/轮的 LEPR 和作者标准误；同时保存每组错误数、相对十模型丢掉/新增的正确记录。K=10 应还原已有结果。单个固定前缀不能代表所有子集或随机重复。

## 成本测量

预先选 d5-X、d3-X-ll 两个配置作为运行成本样例。每个 K 仅加载所需模型，独立子进程；两遍顺序相反，不并行计时。每遍 batch=1、64、1024，固定读取原数据前 batch 条，CPU 4 线程、float32 模型、eval/inference_mode，与旧运行一致。模型输出转 float64 再几何平均，保留作者运算。

采用 [PyTorch benchmark.Timer](https://docs.pytorch.org/docs/stable/benchmark_utils.html) 的 `blocked_autorange(min_run_time=0.2)`，显式 `num_threads=4`，自动预热和重复测量。保存中位数、IQR、每块重复次数与所有块耗时；两遍中位数分别保留，不挑最快一遍。以下计时区域独立测量，不能直接相加冒充端到端实测：

1. `preprocess`：内存中的原测量 → 作者 detector → 作者特征；包含原实现每次构建 Stim 转换器的开销。
2. `forward_ensemble`：已准备特征 → K 个模型顺序前向 → 几何集成。
3. `cached_mle_fusion`：已在内存的 ML、MLE 分数 → 原加权几何融合，不含 MLE 求解、磁盘读取。
4. `neural_pipeline`：内存中的原测量 → 预处理 → 神经集成；不含 MLE 求解、文件读写、模型加载、硬件通信与反馈。

报告 batch 总延迟及其除以 batch 的摊销时间。batch=1 也只是热模型的一次软件调用，尚非真实反馈闭环。记录实际参数与 buffer 字节数、checkpoint 文件大小、加载时间和进程峰值 RSS；RSS 包括 Python/依赖/数据/临时张量，不能代替模型内存。对计时输入的输出与旧整批结果比较数值差和分类；这不等于检查所有样本的所有分批方式。

## 来源、预算与限制

- 作者 [Zenodo 15685795](https://zenodo.org/records/15685795)：直接复用 `DenseDecoder`、`Preprocess`、`MemorySimulator`，不改作者源码。归档许可 CC-BY 4.0。
- 正式[论文 Methods / Decoding](https://pmc.ncbi.nlm.nih.gov/articles/PMC12727508/)：每模型 2 亿模拟训练、2000 万验证记录；特定配置单独训练。报告的 A100、batch 约 10⁴、0.33 μs/shot 是批量摊销时间；正文另写约 1 μs/shot。本机 CPU 测量与其条件不同，不作设备或算法速度排名。
- 计时方法参考 [PyTorch 官方教程](https://docs.pytorch.org/tutorials/recipes/recipes/benchmark.html)与[Timer 源码](https://github.com/pytorch/pytorch/blob/main/torch/utils/benchmark/utils/timer.py)。使用本地已装版本，不为本轮升级依赖。
- 16 个独立工作进程、每进程 3 个 batch × 4 个区域；固定计时最低采样预算约 38.4 秒，预热/加载另计，统一入口超时 900 秒。运行失败保留目录，续跑另建目录。
- 前置搜索、约 1 GB 归档下载和权重训练是既有投入，不计入热推理耗时。旧下载阶段约 676 秒，并非本轮训练成本。
- **缺少重新运行 MLE 求解器的成本，不能比较完整 MLE/Hybrid 在线速度。** 不调整混合权重、阈值或模型，不扩展到长轮数和大码距。

复跑（研究仓库根目录，输出选新目录）：

```sh
python3 scripts/run_experiment.py qec-neutral-atom-decoding-cost --output directions/qec/results/local-decoding-cost --timeout 900
```

脚本先写 `accuracy.json`，随后逐配置/K/遍数保存成本文件和中间打印，最后生成 `metrics.json`；输入文件哈希、协议哈希、实际硬件与包版本随运行保留。
