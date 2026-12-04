# 编译与调度运行记录

日期：2026-10-28。以下是基线、作者工程部分运行或参考实现；未完整复现论文。
本页是早期运行的选择性记录，不覆盖之后的结果；完整清单与状态见 [PAPERS.md](PAPERS.md)，数字以各次运行的 `metrics.json`/`run.json` 为准。


## PPO/GINE 自适应编译

64 个训练输入、3 个 seed 各 2,048 步；11 种方法共 715 条评估结果。训练后同分布/外推平均去门为 45.47%/37.81%，两步搜索为 50.52%/39.96%，default level 2 为 44.38%/38.34%。最大矩阵误差 4.42×10⁻¹³ 以下；全部模型、输入输出和负去门结果已保留。

限制：本地小任务与短训练，尚未达到原文规模。三个策略分别偏向重复单一 pass，没有显示稳定的自适应优势；单次顺序计时不足以确定加速倍数。无 QPU 实验。

[方法与原文对照](ADAPTIVE_COMPILATION_COMPARISON.md) · [完整结果](results/adaptive-20261028-r2/metrics.json) · [环境与命令](results/adaptive-20261028-r2/run.json)

## tket 优化 pass

3 种 pass × 8 电路；去全局相位后 unitary 误差 < 1e-8。

限制：本条只运行固定 pass，不含策略训练；PPO/GINE 另见上方对照。

[完整结果](results/tket-20261028-shared/metrics.json) · [环境与命令](results/tket-20261028-shared/run.json)

## RLIonS 作者测试

5 个测试文件共 14 项通过，无跳过。

限制：离子阱平台；测试不等于完整策略训练或端到端编译复现。

[完整结果](results/rlions-20261027/metrics.json) · [环境与命令](results/rlions-20261027/run.json)

## 复跑与历史记录

统一入口拒绝覆盖已有结果，复跑需换一个输出目录。每次记录依赖、命令、输入/源码哈希与原始指标；源码后续修改不会回写旧记录。结果中的本机绝对路径仅表示当时运行位置，复跑请使用当前 checkout 路径。

初次失败目录保留（若有）；catalog/runs.json 指向成功重跑的目录，不把失败计为通过。
