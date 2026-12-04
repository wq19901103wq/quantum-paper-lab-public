# 等待标记的小幅收益是否稳定

2026-11-01，在新增采样之前固定本设置。复用[原模拟设置](DELAYED_LOSS_PROTOCOL.md)、[等待代价设置](WAITING_COST_PROTOCOL.md)及全部旧结果，不改变物理模型或解码器。

## 比较什么

![怎样检验小收益能否重复？ 冻结旧发现批次，保留原模型、解码器和旧样本 → 预先指定新种子，给每组固定预算 → 逐 shot 配对，保留有无标记的两个错误指示 → 分批再汇总，分别分析平均收益、波动与等待损耗。](figures/waiting-stability-protocol.svg)

本地 d=3、四轮重复码 Z memory，X 错和读出错各 0.02；无丢失/r2/r3 中心位丢失概率为 0.9/0.05/0.05，准确 herald，不透露真丢失轮。保留全部有限历史；无标记与有标记均用同模型精确 Bayes。不是 Snowflake、有界滑窗、中性原子硬件或作者完整算法复现，原论文主指标与基线仍见原报告。

主指标沿用每四轮 shot 逻辑错误概率，全部 shots 为分母，不后选择。收益定义为同一 shot 上“无标记错误减有标记错误”，正数表示等待信息改善。原主对照中的 delay>0、hold≥delay 对应有标记；hold<delay 则不能利用标记。到达、提交及同刻先接收的规则不变，interval 未换算成秒。

补充指标沿用下游通道的幸存条件错误 C 和不后选择任务失败 F，分别比较提前释放与共同截止。旧电路已经终测；该通道只是下游未测量状态等反馈的假设。真实 p/l、herald 误差、漂移与反馈截止均未标定，本轮只研究固定模型的采样波动。

## 固定预算与选取

- 旧 seed 101–103、各 20,000 shots，共 60,000，只用于已有结果分析。
- 一次新增 seed **104–113**，各 **20,000 shots**，共 **200,000**。无训练、搜索或解码器拟合，所有种子全部报告。新旧分开；主要新增结论以这 200,000 shots 的合并结果为准，不将旧样本混入主比较，不加样直到出现正结果。
- 直接复用原 `delayed_loss.py`，保留三种 delay、三种 hold 的完整回放、输入、预测、精确表与轨迹。新目录 `results/delayed-loss-stability-20261101`，不覆盖旧运行。旧协议中的默认预算由本协议和显式 CLI 参数替代，其余设置不变。
- 等待通道沿用旧 216 条件全网格。它们共享同批数据，不是 216 份独立重复；不挑最佳条件，不把逐条件区间当同时置信区间。
- 分析目录 `results/waiting-stability-20261101`。只有这一批新物理模拟；模型内重复采样概率由分布计算，不冒充额外实验次数。

## 统计与模型解释

1. 对每个种子及新旧各自合并样本，报告修复 R、破坏 H、净收益 (R−H)/N、配对正态近似 95% 区间。沿用原区间定义，不能用两个独立 LER 区间代替配对差。
2. 用 SciPy 1.16.3 的 `binomtest(R, R+H, p=0.5, alternative='two-sided')` 得到精确 McNemar p 值，检验配对修复/破坏概率相等；没有不一致对时取 p=1。新合并样本是主要比较，逐 seed 仅描述波动，不据此挑选。p 值不是模型为真的概率，也不代表实用收益大小。
3. 从旧 `model.npz` 的隐藏历史×detector×逻辑标签联合分布直接计算修复概率 r、破坏概率 h。N 次独立 shot 的改变数 D~Binomial(N,r+h)，给定 D 后 R~Binomial(D,r/(r+h))，净少错数为 2R−D。固定分析 N=20,000、60,000、200,000 下净改善、持平、退步概率。用 SciPy `binom` 求和，截断两端总概率至多约 10⁻¹²，记录实际遗漏质量；不是从三种子拟合的经验模型，也不是置信区间。
4. 等待通道继续解析边缘化。配对区间只包含量子 shots 的采样波动，假设 p/l 已知。共同截止下收益及区间按 (1−L)(1−2q) 缩放；提前释放则由两方案逐 shot 风险差计算。完整网格同时保留精确期望、新合并样本及各 seed 正负方向。

## 复用的公开实现

- [Clifft 0.7.0](https://unitaryfoundation.github.io/clifft/0.7.0/guide/delayed-loss/) 与 [Stim 1.16.0](https://github.com/quantumlib/Stim/tree/v1.16.0)：原电路采样与精确条件分布，采用范围保持不变。
- [SciPy binomtest](https://docs.scipy.org/doc/scipy-1.16.3/reference/generated/scipy.stats.binomtest.html)、[实现](https://github.com/scipy/scipy/blob/v1.16.3/scipy/stats/_binomtest.py)及 [binom](https://docs.scipy.org/doc/scipy-1.16.3/reference/generated/scipy.stats.binom.html)：直接使用库函数，不另写统计检验器。
- [statsmodels McNemar 说明](https://www.statsmodels.org/stable/generated/statsmodels.stats.contingency_tables.mcnemar.html)：精确方法采用配对不一致项的二项分布；只阅读，不引入该依赖。

保存模拟与分析各自墙钟、CPU、峰值 RSS、版本、输入/协议/脚本摘要和退出码。前置资料搜索及安装总时间未完整计量，不计作在线解码延迟。
