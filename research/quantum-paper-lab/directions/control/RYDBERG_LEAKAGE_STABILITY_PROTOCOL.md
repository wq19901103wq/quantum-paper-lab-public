# 泄漏改善能否重复：新增种子对照

2026-10-30，运行前固定。只改变学习种子，不调目标、超参数、起点或预算。

- 复用 `rydberg-leakage-20261030` 的种子 0/1，作为发现阶段数据，绝不重训。
- 主要结果为新种子 **2、3、4、5**：两条固定起点 × λ=0/10 × 四种子，共 16 次训练、204,800 步。每次 12,800 步/128 回合/16 更新。两条起点始终来自 `warm-std0.03-seed0/1`，不是新种子对应的脉冲。
- 动力学、Haar 完整门指标、末端泄漏 L、占据代价 P、σ=0.03、IU 残差与零均值末层全部沿用[上轮协议](RYDBERG_LEAKAGE_PROTOCOL.md)。两目标分别为 `R0=-log10(1-F_Haar)-0.1P` 和 `R10=R0-10L(T)`。
- 同起点、同种子两组相同初始化；只用最终确定性策略和完整 Lindblad 重放。第 0/8/32/64/96/128 回合结果只展示过程，不选峰值、不做后选择或假想相位修正。所有失败保留。
- 每一新配对报告 `Δ=λ10−λ0` 的 F、L、P 和相对泄漏降幅。一次“改善且保住门效果”要求 `ΔL < -1e-6`（避免把数值舍入当改善）、`ΔF >= -0.002` 且 `F10 >= F起点-0.002`。另单列严格 F 不下降的计数。只有八个新配对全部满足，才称“在本轮样本中一致重复”；有例外就说明例外，不修改标准。
- 上轮更强目标 `F_final>=F起点-0.002 且 L_final<=L起点/2` 继续逐组报告，不能用配对改善代替减半达标。
- 每起点分别给配对差值的全部数值、均值、中位数、最小/最大值与胜负计数。用现有 SciPy 1.12.0 `binomtest(...).proportion_ci(method='exact')` 给“改善且保住门效果”频率的双侧 95% Clopper–Pearson 区间；前提为固定起点下种子运行独立同分布，四次样本区间会很宽，不作普适成功率保证。
- 两起点同源且共享种子，不把八配对当成八个独立任务做显著性检验或汇总置信区间。旧种子和新增种子合并图表仅为描述性补充，主结论只看新增种子。没有根据结果追加或剔除种子。
- 新训练成本与旧泄漏对照 102,400 步、旧起点训练 102,400 步、旧 CMA 4,096 次评分分开列出；完整重放和作图耗时计入入口耗时。

## 已阅读资料及采用范围

![泄漏改善能否跨学习种子重复？ 保留发现批次，固定原始两条起点和两个目标 → 另选四个种子，每个起点按同种子配对训练 → 重放最终策略，完整 Lindblad 演化，不按中途峰值选取 → 逐对报告，记录泄漏变化及门效果是否同时达标。](figures/rydberg-leakage-stability-protocol.svg)

- [原文 v1](https://arxiv.org/html/2605.04628v1)：复用已有全文笔记并再次查看正文的代码链接，仍未确认作者训练仓库。此处是本地扩展的稳定性研究，不是原论文复现。
- [SB3 v2.7.1 RL tips 源文件](https://github.com/DLR-RM/stable-baselines3/blob/v2.7.1/docs/guide/rl_tips.rst)：按其建议在多个随机种子上重复运行；学习器继续直接调用现有 SB3-Contrib 2.7.1 TRPO。
- [rliable 固定源码](https://github.com/google-research/rliable/blob/3ccd9f4dea577a04d3d2b557f259aac08badbd81/rliable/library.py)，Apache-2.0：读 `StratifiedBootstrap`、`StratifiedIndependentBootstrap` 和 README。采用展示分布和不确定性的原则。其按任务重采样的聚合评估不适合把本地两条相关起点当成独立任务；没有安装、复制或调用 rliable，也没有把本轮配对计数称为其跨运行 probability of improvement。
- [SciPy 1.12.0 proportion_ci](https://docs.scipy.org/doc/scipy-1.12.0/reference/generated/scipy.stats._result_classes.BinomTestResult.proportion_ci.html)：直接调用现有二项比例区间接口，不另写统计算法。

本轮只研究固定仿真条件下的训练随机性，不涵盖硬件漂移、物理参数扰动、独立来源脉冲或权重搜索。
