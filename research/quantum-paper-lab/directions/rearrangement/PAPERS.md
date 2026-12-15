# 原子重排：逐篇实现状态

54 项运行记录；完整复现 0 篇。共享基线运行不代表论文方法已实现。

![原子重排的论文任务与评测路径](figures/papers.svg)

由总仓库 scripts/render_catalog.py 生成；修改 catalog/papers.json 后重新生成。
清单 SHA256：`9a1f1bfcae4a168d8c1a294079e34de5719bd7b0c5f216b1dfa557ea4f4c1840`

## AI-Enabled Rapid Assembly of Thousands of Defect-Free Neutral Atom Arrays with Constant-time-overhead

[论文](https://arxiv.org/abs/2412.14647) · `arxiv:2412.14647`

平台：中性原子二维/三维阵列。材料：正文摘录。收录：参考库。角色：method。

当前状态：**参考实现已运行**。修正WGS、8倍网格裁剪、相位型传播及计时输入后，30epochs训练完成；测试相位误差std为0.3058 rad，原文约0.2 rad；同输入教师0.0367 rad，仍未达到原文效果。旧恒定开销结论已撤回。原图约 0.2 rad，相位型 CNN 为 0.3058 rad，高约 0.1058 rad。投影平均改变 −0.0028 rad，26 个样本的 CNN 误差都高于教师。小网格五组训练的平均相位误差从 0.329 降至 0.172 rad，振幅相对误差从 0.098 增至 0.118。

运行记录：

- [HiPARS 顺序/并行规划](results/smoke-20261027-guarded.json)：14 条：10 次规划成功、2 次已满、2 次原子不足。 限制：只检查最终占据和原子守恒，未验证轨迹碰撞、损耗或硬件。
- [SciPy 最小费用匹配](results/assignment-20261027/metrics.json)：7 个输入 × 2 种距离，保留原子不足输入；穷举小例核对最优费用。 限制：没有碰撞调度、连续波形或 CNN。
- [AI 全息图生成参考实现](results/local-hologram-ai/metrics.json)：历史运行：旧教师没有自适应WGS权重、缺8×裁剪、未按相位型SLM评估；相位1.69 rad仅对应旧实现。不同光镊计时用了同一全零输入，撤回恒定开销结论。 限制：历史结果保留供排查；不能用于判断论文效果或constant-time-overhead。修正流程和新运行见 HOLOGRAM_AI_COMPARISON.md。
- [修正AI全息物理流程训练](results/hologram-ai-corrected-20261102/metrics.json)：8倍扩展/裁剪、WGS教师、相位型评估；相位std为0.3058 rad，仍未重现原效果。 限制：缩小网格和静态数据；作者网络配置与局部位置误差协议未知，计时不代表等质量端到端加速。
- [全息光镊图 3 的相位误差](results/hologram-phase-20261215/metrics.json)：原图约 0.2 rad，相位型 CNN 为 0.3058 rad，高约 0.1058 rad。投影平均改变 −0.0028 rad，26 个样本的 CNN 误差都高于教师。 限制：归档重算仅刻画留出样本波动，无法推断完整网格的训练表现。
- [Lin 等图 3 的训练损失对照](results/lin-complex-20261215/metrics.json)：小网格五组训练的平均相位误差从 0.329 降至 0.172 rad，振幅相对误差从 0.098 增至 0.118。 限制：第三方损失属于扩展，原文规模和训练配置尚未对齐。

可复用源码：

- [HiPARS](https://github.com/caps-tum/HiPARS)（可借用工具；许可：LGPL-2.1）：可参考随机占据到目标阵列的并行重排算法，用于学习论文的组装规划问题；不包含本文 AI 方法、三维实验配置或恒定时间开销的复现。
- [SciPy](https://github.com/scipy/scipy)（可借用工具；许可：BSD-3-Clause）：复用 linear_sum_assignment 作为分配对照；不包含本文网络、调度或硬件。

可实现部分：Fig.3 参考流程已修正：slmsuite 0.4.1 WGS-Leonardo、8×扩展空间/中心裁剪、教师相位编码、CNN、相位型传播评估；修正后运行待完成。

缺少的条件：作者 CNN/数据和网络宽度、训练预算、优化器未取得；当前缩小网格/静态样本与原文重排训练不同；局部位置误差的光学尺度与统计协议仍缺。归档重算仅刻画留出样本波动，无法推断完整网格的训练表现。第三方损失属于扩展，原文规模和训练配置尚未对齐。

比较方式与限制：旧全零输入计时、非 WGS 教师及未投影场的结果不可用于论文结论。修正后分列物理/未投影/教师指标，batch1计时与均摊时间分列；全局像素质心不代替原文局部 nm 误差。

来源与版本：

- [arXiv:2412.14647v1，2024-12-19；19 页归档 PDF，页码按文件页计；同次归档摘要页仅列 v1](https://arxiv.org/pdf/2412.14647)：PDF 第3页 · 匹配与并行原理；PDF 第4页 · 装置与路径匹配
- [arXiv:2412.14647v1，2024-12-19；19 页归档 PDF，页码按文件页计；同次归档摘要页仅列 v1](https://arxiv.org/pdf/2412.14647)：PDF 第5页 · 位置相位连续与传统计算；PDF 第6页 · CNN 架构与监督数据；PDF 第7页 · 推理与并行移动
- [arXiv:2412.14647v1，2024-12-19；19 页归档 PDF，页码按文件页计；同次归档摘要页仅列 v1](https://arxiv.org/pdf/2412.14647)：PDF 第6页 · CNN 架构与监督数据；PDF 第12页 · 图 3 方法图注；PDF 第13页 · 图 3–5 结果图注
- [arXiv:2412.14647v1，2024-12-19；19 页归档 PDF，页码按文件页计；同次归档摘要页仅列 v1](https://arxiv.org/pdf/2412.14647)：PDF 第7页 · 推理与并行移动；PDF 第8页 · 实验填充统计与时序；PDF 第13页 · 图 3–5 结果图注
- [arXiv:2412.14647v1，2024-12-19；19 页归档 PDF，页码按文件页计；同次归档摘要页仅列 v1](https://arxiv.org/pdf/2412.14647)：PDF 第8页 · 实验填充统计与时序；PDF 第13页 · 图 3–5 结果图注；PDF 第14页 · 图 5 时序仿真图注与利益声明
- [arXiv:2412.14647v1，2024-12-19；19 页归档 PDF，页码按文件页计；同次归档摘要页仅列 v1](https://arxiv.org/pdf/2412.14647)：PDF 第9页 · 讨论与扩展；PDF 第14页 · 图 5 时序仿真图注与利益声明
- [归档摘要；未必与正文摘录版本一致](https://arxiv.org/abs/2412.14647)：Abstract（归档文本）

## Towards Real-Time Neutral Atom Array Assembly via Unsupervised Hologram Generation and Path Optimization

[论文](https://ojs.aaai.org/index.php/AAAI/article/view/39967) · `https://ojs.aaai.org/index.php/AAAI/article/view/39967`

平台：中性原子阵列；数值路径与全息图。材料：正文摘录。收录：参考库。角色：method。

当前状态：**参考实现已运行**。MMH分配、同步运动与损耗预测已完成，中大尺度与原文不符。Fourier U-Net及U-Net缩小静态数据200epochs完成，均匀度16.15%/5.05%，同输入WGS30为97.98%；未重现原Table2约97%的网络效果。独立匹配的 60 个最长距离与本地原值全部相同。表 1 三种规模的平均步数为 16.8、15.7、19.2，本次为 15.4、24.4、32.6。60 例的最小平方距离和与原有计算完全相同。60²→45² 时最长距离的均值为 16.290 μm，比表 1 的 9.40 μm 长 6.890 μm。39 个初态可在同费用下缩短最长边。中、大规模最优均值仍比 TDH 长 6.03 和 7.77 μm。

运行记录：

- [HiPARS 顺序/并行规划](results/smoke-20261027-guarded.json)：14 条：10 次规划成功、2 次已满、2 次原子不足。 限制：只检查最终占据和原子守恒，未验证轨迹碰撞、损耗或硬件。
- [SciPy 最小费用匹配](results/assignment-20261027/metrics.json)：7 个输入 × 2 种距离，保留原子不足输入；穷举小例核对最优费用。 限制：没有碰撞调度、连续波形或 CNN。
- [AAAI 2026 MMH 两阶段匹配](results/minimax-20261027/metrics.json)：68 个输入 × 3 种方法：201 条已分配、3 条原子不足；三尺度各 20 个输入，MMH 平均最长距离 7.65/12.13/16.29 μm。 限制：本地 Bernoulli(0.75) 与矩形分配；不是作者初态。最大尺度 MMH 平均 15.32 秒、最慢 110.19 秒，未达到实时性能结论；本次仅分配，无全息网络、碰撞/损耗或硬件。后续间距与损耗预测单列于 rearrangement-minimax-transport。
- [MMH 与距离基线的同步搬运损耗预测](results/minimax-transport-20261027/metrics.json)：复用三尺度 × 20 输入 × 3 方法的 180 条已存分配，5.364 秒完成后处理。MMH 模型存活比例为 87.98%/52.08%/26.04%，原文为 87.51%/91.12%/83.20%；保存逐原子距离、间距和存活预测。 限制：本地 Bernoulli(0.75)、矩形匹配和连续同步直线模型；不包含未选原子。中、大尺度本地 MMH 损失主要来自移动距离和步数项，预计存活数低于欧氏距离和对照。作者初态、TDH 目标与间距采样未对齐；未实现全息网络或硬件，预计存活数不是整阵列全成功概率。
- [Fourier U-Net全息训练与WGS对照](results/fourier-hologram-diagnostic-20261102/metrics.json)：共同静态数据上两网络200epochs完成；均匀度与原文差距大，保留训练失败。 限制：原数据规模、光斑/网络配置未对齐；动态400/900光镊和监督CNN比较尚缺。
- [Yan 等表 1 的原子重排瓶颈](results/mmh-lattice-20261215/metrics.json)：独立匹配的 60 个最长距离与本地原值全部相同。表 1 三种规模的平均步数为 16.8、15.7、19.2，本次为 15.4、24.4、32.6。 限制：没有作者逐次初态。几何可行性未覆盖二次目标、损耗与全息训练。
- [Yan 等 MMH 表 1 的两阶段分配](results/mmh-cost-20261215/metrics.json)：60 例的最小平方距离和与原有计算完全相同。60²→45² 时最长距离的均值为 16.290 μm，比表 1 的 9.40 μm 长 6.890 μm。 限制：平方距离和是补充指标。作者的初态和多余原子处理规则仍未知。
- [Yan 等原子重排表 1 的同费用分配](results/mmh-ties-20261215/metrics.json)：39 个初态可在同费用下缩短最长边。中、大规模最优均值仍比 TDH 长 6.03 和 7.77 μm。 限制：仍缺作者初态和 TDH 实际费用定义。

可复用源码：

- [HiPARS](https://github.com/caps-tum/HiPARS)（可借用工具；许可：LGPL-2.1）：可作为原子搬运规划的参考，比较移动顺序与并行约束；不含本文的最长路径优化方法，比较前需统一目标函数和硬件限制。
- [slmsuite](https://github.com/holodyne/slmsuite)（可借用工具；许可：MIT）：可参考计算全息图的传统算法与示例，帮助理解目标光斑到相位图的任务；不包含本文自监督 Fourier U-Net。
- [SciPy](https://github.com/scipy/scipy)（可借用工具；许可：BSD-3-Clause）：复用 maximum_bipartite_matching 做 MMH 阈值可行性判断、linear_sum_assignment 做第二级费用最小化，pdist/squareform 计算同步直线间距。三种分配共用输入、距离矩阵和论文损耗评分；不含全息网络或硬件。

可实现部分：已按正文实现 MMH 两阶段分配：先最小化最长欧氏距离，再最小化阈值内的平方距离和。复用 SciPy 求解器和既有输入/统计；新增公共同步直线间距与论文移动/交叉损耗预测，直接读取已存分配。HiPARS 与 slmsuite 保留规划、全息对照。

缺少的条件：作者工程未确认；未取得原始装载初态、种子、装载概率、UDG 坐标及多余原子选择规则。正文传统目标存在距离和/平方和表述差异，Table 1 TDH 目标尚未消除歧义；作者步数代码、间距采样与未选原子处理未对齐。Fourier U-Net缩小训练已完成但效果不符；原3000静态/2000动态样本、400/900光镊及同输入监督CNN对照尚缺；作者分辨率、网络宽度/层数/频域模式数、光斑定义未披露。没有作者逐次初态。损耗与全息训练尚未覆盖。平方距离和是补充指标。作者的初态和多余原子处理规则仍未知。仍缺作者初态和 TDH 实际费用定义。

比较方式与限制：三组规模、4 μm 晶格、0.5 μm 每步，补算 180 条已存分配的连续同步间距与论文损耗预测。MMH 本地模型存活比例 87.98%/52.08%/26.04%，原文 87.51%/91.12%/83.20%；本地中、大尺度损失主要来自移动距离和步数项，预计存活数也低于欧氏距离和对照。Bernoulli(0.75) 与矩形匹配是本地约定，未选原子不建模；这些结果不能确定作者差异的唯一原因。Ptotal 是预计存活原子数，不是整阵列全成功概率。详见 directions/rearrangement/MINIMAX_COMPARISON.md。

来源与版本：

- [AAAI 2026 正式出版版](https://ojs.aaai.org/index.php/AAAI/article/download/39967/43928)：PDF 第 3 页 · Methodology
- [AAAI 2026 正式出版版](https://ojs.aaai.org/index.php/AAAI/article/download/39967/43928)：PDF 第 3 页 · Methodology
- [AAAI 2026 正式出版版](https://ojs.aaai.org/index.php/AAAI/article/download/39967/43928)：PDF 第 4 页 · Numerical Experiments
- [AAAI 2026 正式出版版](https://ojs.aaai.org/index.php/AAAI/article/download/39967/43928)：PDF 第 5 页 · Numerical Experiments
- [AAAI 2026 正式出版版](https://ojs.aaai.org/index.php/AAAI/article/download/39967/43928)：PDF 第 2 页 · Methodology
- [AAAI 2026 正式出版版](https://ojs.aaai.org/index.php/AAAI/article/download/39967/43928)：PDF 第 4 页 · Methodology
- [归档摘要；未必与正文摘录版本一致](https://ojs.aaai.org/index.php/AAAI/article/view/39967)：Abstract（归档文本）
- [AAAI 2026 正式出版版；2026-10-27 方法与条件复核](https://ojs.aaai.org/index.php/AAAI/article/download/39967/43928)：pp.27487–27488：Definitions 1–2、MMH 两阶段方法与两点反例；pp.27489–27491：实验设置与 Table 1
- [AAAI 2026 正式出版版；2026-10-27 核对正文及公式页面](https://ojs.aaai.org/index.php/AAAI/article/download/39967/43928)：p.27488 同步直线插值；p.27490 移动/交叉损耗公式与参数；p.27491 Table 1；公式和表格已对照 PDF 第 5–6 页

## An Algorithm for Fast Assembling Large-Scale Defect-Free Atom Arrays

[论文](https://arxiv.org/abs/2604.08669) · `arxiv:2604.08669`

平台：中性原子阵列；计算方案。材料：正文摘录。收录：参考库。角色：method。

当前状态：**配套基线已运行**。已运行最小费用匹配与重排对照。127²→101² 时，独立装载率从 64% 增至 65%，1024 例不重抽且都够用的概率从 5.84×10⁻¹¹ 升到 99.84%。80% 独立装载时平均距离的期望下界为 3.467 格，图 3 的 Hungarian 和 GNN 分别为 0.5112、0.5120。

运行记录：

- [SciPy 最小费用匹配](results/assignment-20261027/metrics.json)：7 个输入 × 2 种距离，保留原子不足输入；穷举小例核对最优费用。 限制：没有碰撞调度、连续波形或 CNN。
- [HiPARS 顺序/并行规划](results/smoke-20261027-guarded.json)：14 条：10 次规划成功、2 次已满、2 次原子不足。 限制：只检查最终占据和原子守恒，未验证轨迹碰撞、损耗或硬件。
- [快速组装图 3 的装载条件](results/fast-loading-20261215/metrics.json)：127²→101² 时，独立装载率从 64% 增至 65%，1024 例不重抽且都够用的概率从 5.84×10⁻¹¹ 升到 99.84%。 限制：同心同格距和独立装载是本地假设，图 3 的装载率及筛样规则未知。
- [快速原子组装图 3 的搬运下界](results/fast-imports-20261215/metrics.json)：80% 独立装载时平均距离的期望下界为 3.467 格，图 3 的 Hungarian 和 GNN 分别为 0.5112、0.5120。 限制：此结论依赖距离单位和目标几何，不能直接归因于算法。

可复用源码：

- [HiPARS](https://github.com/caps-tum/HiPARS)（可借用工具；许可：LGPL-2.1）：可参考原子分配与并行搬运算法，作为学习 GNN 加 auction decoder 时的算法对照；不含本文网络和势场生成代码，耗时需在相同输入与设备上重新测量。
- [SciPy](https://github.com/scipy/scipy)（可借用工具；许可：BSD-3-Clause）：复用 linear_sum_assignment 作为分配对照；不包含本文网络、调度或硬件。

可实现部分：HiPARS 作为非学习基线；优先查 GNN + auction decoder 作者实现和样本生成器。

缺少的条件：已知 6 层 GNN、Hungarian 标签及 P²WGS 流程，但缺完整网络宽度/训练采样、改进 auction 规则、P²WGS 更新及原输入；百万样本与 288 GPU 小时训练未执行。详见 FAST_ASSEMBLY_COMPARISON.md。同心同格距和独立装载是本地假设，图 3 的装载率及筛样规则未知。此结论依赖距离单位和目标几何，不能直接归因于算法。

比较方式与限制：Fig.3 比较最大及平均搬运距离；全息图使用相对强度平均绝对偏差和环绕相位偏差，计算/传输/SLM 时间分别统计。通用匹配不能代替 GNN。

来源与版本：

- [arXiv:2604.08669v1，2026-04-09](https://arxiv.org/html/2604.08669v1)：GNN 问题与匹配
- [arXiv:2604.08669v1，2026-04-09](https://arxiv.org/html/2604.08669v1)：GNN 全息连续性
- [arXiv:2604.08669v1，2026-04-09](https://arxiv.org/html/2604.08669v1)：GNN 时间与资源
- [归档摘要；未必与正文摘录版本一致](https://arxiv.org/abs/2604.08669)：Abstract（归档文本）

## Machine learning-enhanced optical tweezers for defect-free rearrangement

[论文](https://arxiv.org/abs/2401.04893) · `arxiv:2401.04893`

平台：中性原子光镊；PPO 路径。材料：正文摘录。收录：参考库。角色：method。

当前状态：**参考实现已运行**。复用 SB3 与 SciPy；已完成八规模传统对照，并从同一 73,728 步权重分出默认、一步 TD critic、argmax 采集及组合四组，各追加到 90,112 步。共用初态、环境评估与训练记录。50 位点时，论文 PPO 与 A* 分别为 72 和 75 步。最短路径在成功回合平均 71.49 步，失败按零步计时平均 70.40 步。8,000 个初态中 7,968 个有合法最短路，32 个不可达。300 位点时平均移动 2,429.864 次，原表 A* 为 2,452 次，少 22.136 次。N=50 时表 3 的 A* 均值为 75。两种模型均值为 70.397 和 71.486，达到印刷下限的概率上界均小于 0.00301。

运行记录：

- [SB3 PPO 重排参考实现](results/ppo-20261027/metrics.json)：训练 8,192 步；留出 8 例随机策略 8/8 成功，确定性 PPO 0/8，未收敛。 限制：1D 参考环境，奖励未明确处有假设；未完成论文训练预算、2D 或硬件。
- [1D PPO 续训与原文对照](results/ppo-comparison-20261027/metrics.json)：累计 73,728 步；旧/新确定性 PPO 均为 0/1,000；SciPy 定向匹配覆盖 8 规模 × 1,000 初态，成功 7,962/8,000。 限制：独立匹配不是作者 A*；随机选动作的 PPO 与随机策略均 31/32，仅作诊断；奖励语义、论文预算、2D 和硬件仍未补齐。
- [PPO 四组方法与原文对照](results/ppo-method-20261027/metrics.json)：同一 73,728 步权重各追加 16,384 步；默认、一步 TD、argmax、两者结合四组确定性均 0/1,000，随机诊断分别 24/32、25/32、24/32、28/32。 限制：随机小样本只作诊断；原文奖励、软更新和训练细节未确认；各组新增仅 1–4 个完整回合，未完成原文预算、2D 或硬件。
- [一维原子重排表 3 的最短步数](results/ppo-exact-20261215/metrics.json)：50 位点时，论文 PPO 与 A* 分别为 72 和 75 步。最短路径在成功回合平均 71.49 步，失败按零步计时平均 70.40 步。 限制：理论最短值只作参照，未解决原策略的无效动作循环。
- [一维光镊重排表 3 的 A* 基线](results/ppo-astar-20261215/metrics.json)：8,000 个初态中 7,968 个有合法最短路，32 个不可达。300 位点时平均移动 2,429.864 次，原表 A* 为 2,452 次，少 22.136 次。 限制：采用本地精确启发式，不可达时按零次计，未恢复作者的 A* 设定或 PPO 策略。
- [一维重排表 3 的抽样波动](results/ppo-sampling-20261215/metrics.json)：N=50 时表 3 的 A* 均值为 75。两种模型均值为 70.397 和 71.486，达到印刷下限的概率上界均小于 0.00301。 限制：原 A* 规则不明，此检验不适用于学习策略。

可复用源码：

- [HiPARS](https://github.com/caps-tum/HiPARS)（可借用工具；许可：LGPL-2.1）：可参考非学习式原子重排方案，与论文 PPO 路径规划思路对照；不包含该 PPO 策略或其训练环境，移动规则须分别检查。
- [Stable-Baselines3](https://github.com/DLR-RM/stable-baselines3)（可借用工具；许可：MIT）：复用 PPO、Adam 状态与权重存取；四组从同一权重各续训到 90,112 步，确定性均 0/1,000。仅补原文方法差异，尚未达到原文结果。
- [SciPy](https://github.com/scipy/scipy)（可借用工具；许可：BSD-3-Clause）：直接调用 linear_sum_assignment，补论文 1D 定向可达费用及相邻移动调度；已完成 8 规模 × 1,000 初态，是独立传统对照。

可实现部分：SB3 复用 PPO、Adam 状态和权重存取；SciPy 复用最小费用匹配。本地共用初态、1D 动作评估、训练记录及指标，仅另补论文任务、定向调度和方法差异。

缺少的条件：四组确定性均为 0/1,000，未消除无效动作循环；随机诊断仅 32 回合，不能视为性能结论。相加奖励鼓励等待，作者奖励、软更新及部分训练细节尚未确认；每组新增仅 1–4 个完整训练回合，仍缺论文预算、其他规模 PPO及2D。理论最短值只作参照，未解决原策略的无效动作循环。采用本地精确启发式，不可达时按零次计，未恢复作者的 A* 设定或 PPO 策略。原 A* 规则不明，此检验不适用于学习策略。

比较方式与限制：按 arXiv:2401.04893v1 §2–4、Eqs. 3/5/7、Algorithm 2、Tables 1–3 核对：argmax 采集与一步 TD critic 均保留为明确标注约定的分支，Adam 已确认。accuracy 为有效动作比例；Table 3 的 50 位点 PPO 为 72±26 次移动。本地四组确定性全超时，随机成功子集均值 113.21/118.60/114.54/114.54，分母和预算不同，不能认定复现。此前独立匹配 7,962/8,000 成功，不是作者 A*。

来源与版本：

- [arXiv:2401.04893v1，2024-01-10](https://arxiv.org/html/2401.04893v1)：PPO 任务与输入
- [arXiv:2401.04893v1，2024-01-10](https://arxiv.org/html/2401.04893v1)：PPO 网络训练
- [arXiv:2401.04893v1，2024-01-10](https://arxiv.org/html/2401.04893v1)：PPO 基线与失效
- [arXiv:2401.04893v1，2024-01-10](https://arxiv.org/html/2401.04893v1)：PPO 二维与装置
- [归档摘要；未必与正文摘录版本一致](https://arxiv.org/abs/2401.04893)：Abstract（归档文本）

## Rearrangement of Single Atoms by Solving Assignment Problems via Convolutional Neural Network

[论文](https://inspirehep.net/files/27f467c317b229764f23aa7a84dcbae1) · `https://inspirehep.net/files/27f467c317b229764f23aa7a84dcbae1`

平台：中性原子分配问题；计算数据集。材料：正文摘录。收录：参考库。角色：method。

当前状态：**参考实现已运行**。CNN 分配参考实现已运行：SciPy Hungarian 生成最优标签（论文 α=2 代价的等价子矩阵形式），按论文数位拆分编码训练小型 CNN（MSE+Adam）。10×10 单位置准确率 57.62%、13×13 14.36%、21×21 7.95%，CNN 前向较 SciPy 求解快 3.2–3.7 倍。这是可运行的参考实现，尚未复现论文效果；准确率差距原因未确认（数据集规模、训练预算与网络宽度均为候选差异）。10×10 单位置准确率原文 99.63%，本地短训练 57.62%，低 42.01 个百分点。新测 60 个初态全部有多组最优解，三种尺寸最多分别有 32、51、94 个标签不同。

运行记录：

- [SciPy 最小费用匹配](results/assignment-20261027/metrics.json)：7 个输入 × 2 种距离，保留原子不足输入；穷举小例核对最优费用。 限制：没有碰撞调度、连续波形或 CNN。
- [CNN 分配参考实现](results/local-cnn-assignment/metrics.json)：SciPy Hungarian 标签 + 数位拆分编码 + 小型 CNN（MSE/Adam）：10×10 单位置准确率 57.62%、13×13 14.36%、21×21 7.95%；CNN 前向较 SciPy 求解快 3.2–3.7 倍，趋势与原文一致；本地数据集 2k–4k 远小于论文。 限制：数据集规模小 50–500 倍、CPU 训练轮数有限，准确率不可逐点比较；通道数与轮数论文未公布；不覆盖碰撞调度与硬件。
- [原子分配表 1 的最优标签](results/cnn-label-ties-20261215/metrics.json)：10×10 单位置准确率原文 99.63%，本地短训练 57.62%，低 42.01 个百分点。新测 60 个初态全部有多组最优解，三种尺寸最多分别有 32、51、94 个标签不同。 限制：没有作者训练集、同分处理规则和完整训练配置，无法把预测差距归因于标签歧义。

可复用源码：

- [HiPARS](https://github.com/caps-tum/HiPARS)（可借用工具；许可：LGPL-2.1）：可学习从原子占据图到分配和移动方案的传统实现，与本文 CNN 预测 assignment 的思路比较；不含该 CNN 或训练数据集。
- [SciPy](https://github.com/scipy/scipy)（可借用工具；许可：BSD-3-Clause）：复用 linear_sum_assignment 作为分配对照；不包含本文网络、调度或硬件。

可实现部分：已按论文 §2–§4 完成纯软件参考实现（SciPy 匹配 + PyTorch 小 CNN，.venv-rl 已有依赖）；口径与差距见 CNN_COMPARISON.md。

缺少的条件：作者 CNN/数据集未公开（依请求提供）；网络通道数、训练轮数未公布；补齐需等规模数据与 GPU 训练预算；碰撞调度未覆盖。没有作者训练集、同分处理规则和完整训练配置，无法把预测差距归因于标签歧义。

比较方式与限制：单位置准确率与 ≥98%/≥99%/无缺陷样本比例按论文 Table 1 口径统计；计时为 SciPy 求解中位 vs CNN 前向中位（MATLAB 基线已不可得，加速比口径不同）；本地准确率显著低于原文，原因尚未确认；数据集小 50–500 倍、训练预算和网络宽度均为候选差异。详见 CNN_COMPARISON.md。

来源与版本：

- [Applied Sciences 14 (2024) 7877，DOI 10.3390/app14177877，2024-09-04；PDF 含归档封面](https://inspirehep.net/files/27f467c317b229764f23aa7a84dcbae1)：CNN 分配目标与数据
- [Applied Sciences 14 (2024) 7877，DOI 10.3390/app14177877，2024-09-04；PDF 含归档封面](https://inspirehep.net/files/27f467c317b229764f23aa7a84dcbae1)：CNN 编码与划分
- [Applied Sciences 14 (2024) 7877，DOI 10.3390/app14177877，2024-09-04；PDF 含归档封面](https://inspirehep.net/files/27f467c317b229764f23aa7a84dcbae1)：CNN 网络与选模
- [Applied Sciences 14 (2024) 7877，DOI 10.3390/app14177877，2024-09-04；PDF 含归档封面](https://inspirehep.net/files/27f467c317b229764f23aa7a84dcbae1)：CNN 指标和计时
- [Applied Sciences 14 (2024) 7877，DOI 10.3390/app14177877，2024-09-04；PDF 含归档封面](https://inspirehep.net/files/27f467c317b229764f23aa7a84dcbae1)：CNN 结论与资源

## AtomFlow: An End-to-End FPGA-Based Control Architecture for Neutral Atom Quantum Computers

[论文](https://arxiv.org/abs/2607.11490) · `arxiv:2607.11490`

平台：中性原子 FPGA 控制架构。材料：正文摘录。收录：参考库。角色：method。

当前状态：**作者工程部分已运行**。作者11项C++功能测试通过；五组带暂存区图像填满目标，无暂存区16×16为89/96；CPU耗时与论文时序分别记录。图 8 的 88 个执行边界与 22 个输入时刻均在 1 像素内。慢速无等待，快速等待 21 次。

运行记录：

- [HiPARS 顺序/并行规划](results/smoke-20261027-guarded.json)：14 条：10 次规划成功、2 次已满、2 次原子不足。 限制：只检查最终占据和原子守恒，未验证轨迹碰撞、损耗或硬件。
- [CAPS 投影与 C++ 重建](../imaging-readout/results/projection-20261027/metrics.json)：与传统检测同一测试输入：512 位点、0 次误检/漏检。 限制：小型合成数据、已知 PSF/位置；未做自动标定、低间距算法或论文级精度比较。
- [AtomFlow作者控制器功能仿真](results/atomflow-cpu-compatible-20261102/metrics.json)：11项原C++测试通过；五组图像填满目标，保留无暂存区89/96的部分完成案例。 限制：本地FIFO/burst功能适配，无周期时序/背压/资源估计；CPU总时间不与FPGA延迟排名。
- [AtomFlow 图 8 的搬运队列](results/atomflow-timeline-20261215/metrics.json)：图 8 的 88 个执行边界与 22 个输入时刻均在 1 像素内。慢速无等待，快速等待 21 次。 限制：给定单次历史轨迹，未独立生成表 I 的十次平均或图 9 的资源曲线。

可复用源码：

- [AtomFlow](https://github.com/caps-tum/ATOMFLOW)（作者源码；许可：整仓许可未注明）：论文脚注明确给出该仓库，包含 FPGA 图像分析、重排与控制模块。仓库演示使用模拟相机数据，不能视为完整真实原子闭环；整仓许可尚未注明。
- [CAPS Neutral Atom Image Analysis](https://github.com/caps-tum/neutral-atom-image-analysis)（可借用工具；许可：LGPL-3.0（根 LICENSE））：已运行独立软件投影/重建配套模块，未验证本文完整流程或 FPGA 实现。

可实现部分：原控制器、图像分析、重排源码和五组图像测试向量；Xilinx原数值类型，本地FIFO/burst功能接口。

缺少的条件：尚无与原文版本一致的周期时序仿真和资源估计；本地FIFO不限深度、无背压或DDR延迟。固定图像不能替代随机装载统计。整仓许可未声明，源码仅本地克隆使用。给定单次历史轨迹，未独立生成表 I 的十次平均或图 9 的资源曲线。

比较方式与限制：图像处理、首指令延迟、完整输出延迟、FPGA 资源各自计时；模拟相机不等于真实原子。

来源与版本：

- [arXiv 2607.11490，2026-07-13；本次归档 HTML 未保留具体版本号](https://arxiv.org/html/2607.11490)：IV Architecture；IV-A System Overview
- [arXiv 2607.11490，2026-07-13；本次归档 HTML 未保留具体版本号](https://arxiv.org/html/2607.11490)：IV-B FPGA-based Rearrangement Engine；Input validation and data loading；Rearrangement core overview；Atom Classification (S0)；Corridor Clearing (S1)
- [arXiv 2607.11490，2026-07-13；本次归档 HTML 未保留具体版本号](https://arxiv.org/html/2607.11490)：Channel Sorting (S2)；Deficiency Resolution (S3)
- [arXiv 2607.11490，2026-07-13；本次归档 HTML 未保留具体版本号](https://arxiv.org/html/2607.11490)：Streaming output to the AWG
- [arXiv 2607.11490，2026-07-13；本次归档 HTML 未保留具体版本号](https://arxiv.org/html/2607.11490)：V-A Verification
- [arXiv 2607.11490，2026-07-13；本次归档 HTML 未保留具体版本号](https://arxiv.org/html/2607.11490)：V-B Latency
- [arXiv 2607.11490，2026-07-13；本次归档 HTML 未保留具体版本号](https://arxiv.org/html/2607.11490)：V-B Latency
- [arXiv 2607.11490，2026-07-13；本次归档 HTML 未保留具体版本号](https://arxiv.org/html/2607.11490)：V-C Resources
- [arXiv 2607.11490，2026-07-13；本次归档 HTML 未保留具体版本号](https://arxiv.org/html/2607.11490)：V-D Scalability；VI Conclusion
- [归档摘要；未必与正文摘录版本一致](https://arxiv.org/abs/2607.11490)：Abstract（归档文本）

## Accelerating the Assembly of Defect-Free Atomic Arrays with Maximum Parallelisms

[论文](https://doi.org/10.1103/PhysRevApplied.19.054032) · `https://doi.org/10.1103/PhysRevApplied.19.054032`

平台：中性原子 Tetris 规划与 FPGA。材料：正文摘录。收录：参考库。角色：method。

当前状态：**参考实现已运行**。图 3 部分复现。独立仿真的三条位移曲线标度次序与论文一致，28 点中最大均值差为 −98.029 格。另从原图拟合线还原了三条指数。同批紧凑阵列上，按图 2a 行规则修正后仍高 1.245 至 16.805 格，第二份第三方实现采用其优化策略后仍高 2.067 至 14.163 格。图 2a 十步活动行列全相符，整帧 9/10。另有 985 份历史计划的回放、连续间距与运动耗时分析。顺序曲线的指数原文为 1.6(1)，原图散点等权拟合为 1.4701，本地仿真为 1.4801。虚线与原图散点的残差只变号两次，无法满足三参数正权拟合的内点条件。论文全部仿真中有 0.18% 原子不足。图 3 归档为 3,821/280,000（1.3646%），高 1.1846 个百分点，独立装载模型预计 1.3667%。按试次为 1.364643%，按随机流去重为 1.414444%，正文为 0.18%。

运行记录：

- [HiPARS 顺序/并行规划](results/smoke-20261027-guarded.json)：14 条：10 次规划成功、2 次已满、2 次原子不足。 限制：只检查最终占据和原子守恒，未验证轨迹碰撞、损耗或硬件。
- [Tetris 第三方行列并行规划](results/tetris-20261027/metrics.json)：两种图案各五规模、每点 100 输入：985/1,000 计划与选中原子回放成功，15 原子不足；复用同输入 SciPy 顺序距离对照。 限制：第三方参考实现；只回放选中原子，不含多余原子清除、连续碰撞或硬件。采样量与目标选择细节未完全对齐论文。
- [Tetris 连续搬运后处理](results/tetris-transport-20261027/metrics.json)：复用已归档的 985 份计划逐批插值：选中原子彼此最小间距均为 1 格；多余原子保留时 770 份发生零间距、215 份满足本地间距；运动段时间按原文 30 μs/格只换算移动段。 限制：后处理不重新规划；清除全部多余原子仅为软件假设；零间距是几何相交，未模拟碰撞响应或损耗；时间不含斜坡、清除与流水线。
- [Tetris 时间对照](results/tetris-timing-20261027/metrics.json)：复用已归档 985 份计划按原文 §III 常数换算：顺序串行与 Tetris 同价总时间，紧凑 L=32 加速比 5.72、交错 L=32 为 1.89；五点总时间标度 0.622/0.473，原文 Fig.6 为 0.88(6)/0.65(1)。 限制：软件换算非 FPGA 实测；起始开销为求和上限未建模流水线重叠；每移动批次一次 35 μs 转移是本地约定；不含原子损耗与硬件成功率。
- [Wang 等 Tetris 图 3 全部 28 点的搬运位移](results/tetris-fig3-20261211/metrics.json)：28 个原图点各生成 10,000 个初态。紧凑并行的配对结果见同目录 surplus.json。按图 2a 行规则修正后，紧凑并行 8 个均值均更接近原图，仍高 1.245 至 16.805 格。交错并行 13 点和紧凑顺序 7 点均低于原图，顺序 N=289 差 −98.029 格。允许非零截距后，从原图三条虚线读回了论文的标度指数。 限制：原图读到 0.1 格。采用第二份公开实现的优化策略，紧凑均值仍高 2.067 至 14.163 格。交错试验中改变装载数或目标起点仍无法对上均值与标准差。顺序基线改为横纵计分后七点均偏高。作者逐次初态、筛选分母、搬运及匹配细节和拟合设置待确认。
- [Tetris 图 3 的三条虚线](results/tetris-fit-20261215/metrics.json)：顺序曲线的指数原文为 1.6(1)，原图散点等权拟合为 1.4701，本地仿真为 1.4801。虚线与原图散点的残差只变号两次，无法满足三参数正权拟合的内点条件。 限制：尚未获得作者拟合程序。变号判断受拟合函数和原图读数误差范围限制。
- [Wang 等 Tetris 图 3 的初始装载](results/tetris-supply-20261215/metrics.json)：论文全部仿真中有 0.18% 原子不足。图 3 归档为 3,821/280,000（1.3646%），高 1.1846 个百分点，独立装载模型预计 1.3667%。 限制：作者全部仿真的分母和重抽规则不明，不能据此认定论文统计有误。
- [Tetris 图 3 的共享初态](results/tetris-paired-20261215/metrics.json)：按试次为 1.364643%，按随机流去重为 1.414444%，正文为 0.18%。 限制：未确定正文全部仿真的分母。

可复用源码：

- [HiPARS](https://github.com/caps-tum/HiPARS)（可借用工具；许可：LGPL-2.1）：可参考并行原子重排及 AOD 搬运约束，帮助理解本文追求最大并行度的规划任务；不是该论文 FPGA 流水线或多光镊控制系统的实现。
- [aod_vs_ripa Tetris](https://github.com/tim4431/aod_vs_ripa/blob/659a4de322a66cb072fe46df3c7ac2c5fb3f8e9a/src/scheduler/tetris/core.py)（独立示例；许可：MIT）：直接调用固定版本 Tetris 核心并记录行/列批次；这是第三方 MIT 实现，不是作者 FPGA 工程。
- [SciPy](https://github.com/scipy/scipy)（可借用工具；许可：BSD-3-Clause）：复用已有 assignment.py 的输入转换与欧氏距离和最优分配，作为相同成功输入上的独立顺序距离对照；无碰撞调度。

可实现部分：第三方 Tetris 核心、多余原子处理、SciPy 欧氏最优分配与矢量图读数均有入口。图 3 的独立批次覆盖 28 个原图点，每点 10,000 个初态。

缺少的条件：尚缺作者实现、目标锚点和多余原子选择规则、原始数组及具体拟合权重、范围。文中原子不足比例的分母与重抽规则也待确认。尚未获得作者拟合程序。变号判断受拟合函数和原图读数误差范围限制。作者全部仿真的分母和重抽规则不明，不能据此认定论文统计有误。未确定正文全部仿真的分母。

比较方式与限制：并行代价为各批最大位移之和，顺序代价为欧氏位移之和。先逐点比较均值和 SD，再对原图和本次均值统一拟合；软件时间换算另列。详见 TETRIS_COMPARISON.md。

来源与版本：

- [arXiv:2210.10364v2，2023-05-12；对应正式 DOI，未将预印本视为逐字一致的出版版](https://arxiv.org/html/2210.10364v2)：Tetris 管线与硬件
- [arXiv:2210.10364v2，2023-05-12；对应正式 DOI，未将预印本视为逐字一致的出版版](https://arxiv.org/html/2210.10364v2)：Tetris 算法
- [arXiv:2210.10364v2，2023-05-12；对应正式 DOI，未将预印本视为逐字一致的出版版](https://arxiv.org/html/2210.10364v2)：Tetris 蒙特卡洛
- [arXiv:2210.10364v2，2023-05-12；对应正式 DOI，未将预印本视为逐字一致的出版版](https://arxiv.org/html/2210.10364v2)：Tetris 板上验证
- [arXiv:2210.10364v2，2023-05-12；对应正式 DOI，未将预印本视为逐字一致的出版版](https://arxiv.org/html/2210.10364v2)：Tetris 时间与外推
- [aod_vs_ripa 659a4de322a66cb072fe46df3c7ac2c5fb3f8e9a，第三方 MIT 实现，2026-10-27 核对](https://github.com/tim4431/aod_vs_ripa/blob/659a4de322a66cb072fe46df3c7ac2c5fb3f8e9a/src/scheduler/tetris/core.py)：plan_tetris、allow_extra_atoms 选择规则、parallel_displacements 指标；非作者源码

## Design of an FPGA-Based Neutral Atom Rearrangement Accelerator for Quantum Computing

[论文](https://arxiv.org/abs/2411.12401) · `arxiv:2411.12401`

平台：中性原子重排 FPGA 加速。材料：正文摘录。收录：参考库。角色：method。

当前状态：**参考实现已运行**。已完成本地 QRM 移位功能及七规模 700 输入，存在足量但不能填满的固定点；原调度与延迟/资源结果未重现。8×8 阵列按本地固定调度四轮填满的概率为 75.50%，比旧样本的 76% 低 0.50 个百分点。允许改变调度时上界为 94.91%。原文未给出成功率。在四象限可独立调度的本地模型下，8×8 阵列填满中央 4×4 的概率从固定扫描的 75.5024% 升至 89.8461%，提高 14.3437 个百分点。25 个可见位全部吻合，其中 19 位新计算。图注的原最低位解释仍有两处冲突。

运行记录：

- [HiPARS 顺序/并行规划](results/smoke-20261027-guarded.json)：14 条：10 次规划成功、2 次已满、2 次原子不足。 限制：只检查最终占据和原子守恒，未验证轨迹碰撞、损耗或硬件。
- [QRM 四象限移位功能与失败诊断](results/qrm-functional-20261102/metrics.json)：七规模共 700 个输入；大规模填充接近 99% 但无一次完全填满，保留全部移动与失败。 限制：手动启用规则为本地补定；足量失败样本增加到 64 次仍有空位。原 HLS 延迟和资源结果未重现。
- [QRM 图 4 的四轮重排](results/qrm-reachable-20261215/metrics.json)：8×8 阵列按本地固定调度四轮填满的概率为 75.50%，比旧样本的 76% 低 0.50 个百分点。允许改变调度时上界为 94.91%。原文未给出成功率。 限制：未确定作者的使能调度，成功率上界不能替代延迟、资源和加速比。
- [QRM 的并行搬运顺序](results/qrm-parallel-20261215/metrics.json)：在四象限可独立调度的本地模型下，8×8 阵列填满中央 4×4 的概率从固定扫描的 75.5024% 升至 89.8461%，提高 14.3437 个百分点。 限制：原文报告规划延迟和资源，未报告填满概率。缺少原调度时序，不能由阶段数推算加速比。
- [QRM 图 6 的两帧流水线](results/qrm-pipeline-20261215/metrics.json)：25 个可见位全部吻合，其中 19 位新计算。图注的原最低位解释仍有两处冲突。 限制：限于两级功能示意，图 7 延迟和图 8 资源未对齐。

可复用源码：

- [HiPARS](https://github.com/caps-tum/HiPARS)（可借用工具；许可：LGPL-2.1）：可参考运行在 CPU 上的原子重排算法，与本文 FPGA 加速器的输入、输出和约束作比较；不含该加速器 RTL 或 HLS 实现，计算耗时不能直接横比。

可实现部分：已重建四象限移位与独立回放；HiPARS、AtomFlow 另列，不替代本篇。

缺少的条件：未确认作者 HLS 源码、手动 s_en 调度与测试向量；图文方向不一致，本地启用规则有明确补定，周期/资源仿真仍缺。未确定作者的使能调度，成功率上界不能替代延迟、资源和加速比。原文报告规划延迟和资源，未报告填满概率。缺少原调度时序，不能由阶段数推算加速比。限于两级功能示意，图 7 延迟和图 8 资源未对齐。

比较方式与限制：FPGA 规划时间/资源/阵列大小分别记录；不能把微秒规划时间写成原子搬运总时间。

来源与版本：

- [arXiv:2411.12401v1；本次静态归档正文](https://arxiv.org/html/2411.12401v1)：归档段 5、归档段 6、归档段 8、归档段 19
- [arXiv:2411.12401v1；本次静态归档正文](https://arxiv.org/html/2411.12401v1)：归档段 25、归档段 26、归档段 28、归档段 29、归档段 33、归档段 34
- [arXiv:2411.12401v1；本次静态归档正文](https://arxiv.org/html/2411.12401v1)：归档段 37、归档段 38、归档段 43、归档段 44、归档段 46
- [arXiv:2411.12401v1；本次静态归档正文](https://arxiv.org/html/2411.12401v1)：归档段 49、归档段 53、归档段 54、归档段 55
- [arXiv:2411.12401v1；本次静态归档正文](https://arxiv.org/html/2411.12401v1)：归档段 58、归档段 61
- [归档摘要；未必与正文摘录版本一致](https://arxiv.org/abs/2411.12401)：Abstract（归档文本）

## Rapid parallel atomic array assembly method via reduced path-planning algorithm

[论文](https://opg.optica.org/oe/fulltext.cfm?uri=oe-33-24-50034) · `https://opg.optica.org/oe/fulltext.cfm`

平台：中性原子 PPM 路径规划。材料：正文摘录。收录：参考库。角色：method。

当前状态：**参考实现已运行**。PPM 参考实现已运行：reduced 位置匹配（Manhattan 代价+对角罚 L，rect 模式 0.01 沿行系数）、单转角路径规划、轨迹修正级联激活与最远优先同批并行调度；论文条件与归档 Tetris 同输入共 2,985 条。交错小阵列装配率 96/100（L=4）随密度下降，L≥24 为 0；成功子集步数/位移与原文拟合同量级。旧调度成功 34/500，新调度成功 493/500，其余 7 例供给不足。另做 1,000 次 32×32 重排，正文 35 步，本次平均 39.04 步，多 4.04 步。方形源完成数从 35/500 增至 499/500，余下 1 例原子不足。N=1024 时平均 132.31 批，原拟合 63.36，多 68.95 批。10,000 例中 9,924 例完成，76 例原子不足。矩形源 N=1,024 时为 38.528 步，较正文 35 步多 3.528 步。两种调度都完成 4,928 例。1,024 位点下，平均步数由 38.528 降至 33.499，正文为 35。

运行记录：

- [HiPARS 顺序/并行规划](results/smoke-20261027-guarded.json)：14 条：10 次规划成功、2 次已满、2 次原子不足。 限制：只检查最终占据和原子守恒，未验证轨迹碰撞、损耗或硬件。
- [SciPy 最小费用匹配](results/assignment-20261027/metrics.json)：7 个输入 × 2 种距离，保留原子不足输入；穷举小例核对最优费用。 限制：没有碰撞调度、连续波形或 CNN。
- [PPM 参考实现蒙特卡洛](results/ppm-20261028/metrics.json)：按论文 §2 实现 PPM（reduced 匹配+对角罚、单转角规划、轨迹修正激活、最远优先同批调度）：交错 L=4 装配 96/100、L=8 65/97、L=16 12/99；紧凑与论文条件组仅 L=4 部分成功；成功子集步数/位移与原文拟合同量级。 限制：作者 PPM 源码未公开；轨迹修正与并行调度为本地明确约定，密度升高时成功率降至 0；不模拟连续波形、损耗与多余原子物理清除。
- [Li 等图 5 的矩形阵列重排](results/ppm-rectangular-20261215/metrics.json)：旧调度成功 34/500，新调度成功 493/500，其余 7 例供给不足。另做 1,000 次 32×32 重排，正文 35 步，本次平均 39.04 步，多 4.04 步。 限制：新调度替换了匹配和轨迹修正规则，未确认作者的计分与调度细则。
- [Li 等图 5 的方形源重排](results/ppm-square-20261215/metrics.json)：方形源完成数从 35/500 增至 499/500，余下 1 例原子不足。N=1024 时平均 132.31 批，原拟合 63.36，多 68.95 批。 限制：本地三阶段构造未恢复作者匹配与修正规则，单点样本量为原文的十分之一。
- [Li 等图 5 每个尺寸 1,000 次的重排](results/ppm-budget-20261215/metrics.json)：10,000 例中 9,924 例完成，76 例原子不足。矩形源 N=1,024 时为 38.528 步，较正文 35 步多 3.528 步。 限制：试次已经补齐。匹配、轨迹修正和位移计分仍与原实现有差异。
- [Li 等的矩形阵列调度](results/ppm-columns-20261215/metrics.json)：两种调度都完成 4,928 例。1,024 位点下，平均步数由 38.528 降至 33.499，正文为 35。 限制：改进的是本地调度。原文约简匹配和轨迹修正规则未完全恢复。

可复用源码：

- [HiPARS](https://github.com/caps-tum/HiPARS)（可借用工具；许可：LGPL-2.1）：本轮固定版 CPU 规划基线；不包含本篇学习策略/FPGA/PPM 实现。
- [SciPy](https://github.com/scipy/scipy)（可借用工具；许可：BSD-3-Clause）：复用 linear_sum_assignment 作为分配对照；不包含本文网络、调度或硬件。

可实现部分：已按论文 §2 完成纯软件参考实现（SciPy 匹配复用公共依赖）；同输入 Tetris/SciPy 对照与失败口径见 PPM_COMPARISON.md。

缺少的条件：作者 PPM 源码、原始输入与 Fig.2/4/5 原始点未公开；论文轨迹修正与并行调度细则未给出，旧调度在高密度下成功率不足，连续波形、损耗与多余原子物理清除未覆盖。新调度替换了匹配和轨迹修正规则，未确认作者的计分与调度细则。本地三阶段构造已从每点 100 次补到原文的 1,000 次。匹配、轨迹修正和位移计分仍与原实现有差异。改进的是本地调度。原文约简匹配和轨迹修正规则未完全恢复。

比较方式与限制：步数/总位移/并行位移/最长路径/装配成功率按组记录；成功子集与原文 a·N^b 拟合并列；失败（deadlock/unreachable_target/insufficient_atoms）保留在分母；调度口径与作者未公开实现不同，不能直接当复现。详见 PPM_COMPARISON.md。

来源与版本：

- [Optics Express 正式出版版 · 作者所在机构公开存档](https://laserspec.sxu.edu.cn/docs/2025-11/62a7770cc09f411e885f7f02d7d3b3d2.pdf)：PDF 第 2 页 · 2.   PPM algorithm
- [Optics Express 正式出版版 · 作者所在机构公开存档](https://laserspec.sxu.edu.cn/docs/2025-11/62a7770cc09f411e885f7f02d7d3b3d2.pdf)：PDF 第 7 页 · 3.2.    Performance of the PPM algorithm
- [Optics Express 正式出版版 · 作者所在机构公开存档](https://laserspec.sxu.edu.cn/docs/2025-11/62a7770cc09f411e885f7f02d7d3b3d2.pdf)：PDF 第 6 页 · 3.2.    Performance of the PPM algorithm
- [Optics Express 正式出版版 · 作者所在机构公开存档](https://laserspec.sxu.edu.cn/docs/2025-11/62a7770cc09f411e885f7f02d7d3b3d2.pdf)：PDF 第 2 页 · 2.   PPM algorithm
- [Optics Express 正式出版版 · 作者所在机构公开存档](https://laserspec.sxu.edu.cn/docs/2025-11/62a7770cc09f411e885f7f02d7d3b3d2.pdf)：PDF 第 3 页 · 2.   PPM algorithm

## atommovr: An open-source simulation framework for rearrangement in atomic arrays

[论文](https://doi.org/10.22331/q-2026-07-29-2177) · `arxiv:2508.02670`

平台：光镊阵列。图 2a、2b 和 4 为单物种有损重排，图 5c、5d、5e 为铯、铷双物种无噪声单轮重排。图 3 和表 1 为单物种无噪声重排与理论时间下界。。材料：正文摘录。收录：参考库。角色：method。

当前状态：**作者工程部分已运行**。图 2a、2b、4、5c、5d 和 5e 均完成作者数据重算和原预算新仿真。图 2a 中寿命为 10、100、1,000、10,000 秒时，50% 成功率对应的目标位点数按作者归档拟合为 242.6、887.4、3137.1、7225.0，本次为 247.1、892.8、3100.3、7013.7，差值为 +4.5、+5.4、-36.8、-211.3 个位点。10,000 秒的两项阈值均超出实测范围。图 2b 的 1、2、3 轮平均填充率在作者归档为 90.548%、97.105%、98.264%，本次为 90.557%、97.222%、98.434%，相差 +0.009、+0.117、+0.170 个百分点。三轮组峰值均在 98.750% 至 99.375%，论文 465 次，本次 469 次。图 4 复现损耗条件改变算法排名的趋势。图 5c 中 InsideOut 在六种规模均填满目标，并行匈牙利基线的成功率随规模下降。图 5d 的 102 个点，成功率与论文归档平均相差 0.71 个百分点（绝对差）。图 5e 有 72 个点可直接比较成功试次的平均搬运时间，平均绝对差为 0.47 ms。图 3 与表 1 已按每点 100 次完成。三种重排算法的 1,800 次试验均成功，按作者绘图横轴拟合的五个指数与论文最多相差 0.0130。正文定量图均有仿真对照。下界原始目标规模仍待发表批次的数据确认。图 5d 在 30% 装载、分区布局下，InsideOut 成功次数从论文 348/400 变为 338/400。差值 −2.50 个百分点中，−2.25 来自数量不足，−0.25 来自足量后失败。棋盘交叉点从作者数据的 90.249% 移至本地 90.208%，低 0.041 个百分点。水平条纹第二次交叉从 63.876% 移至 72.451%，高 8.575 个百分点。

运行记录：

- [atommovr 图 4：作者归档成功率重算](results/atommovr-fig4-author-20261106/metrics.json)：从逐次填充率重算成功率并按原图定义重绘，数值和运行信息从原文件读取。 限制：作者数据离线重算，没有新采样；原始 seed、生成提交与完整参数序列化仍缺失。
- [atommovr 图 4：原预算新仿真与作者归档对照](results/atommovr-fig4-20261106/metrics.json)：固定作者代码，完成图 4 全网格采样和最终对照；主要趋势复现，逐点差异从原结果与报告读取。 限制：只完成选定的图 4；原始 seed、生成版本与依赖未知，不能称逐点一致或统计等价。共享初态且重采导致不完全配对；sufficient_rate 不能作为纯初态数量统计。
- [atommovr 图 5c 的作者归档成功率](results/atommovr-fig5c-author-20261106/metrics.json)：从作者 NetCDF 的逐次填充率重算两种双物种算法在六种规模上的整阵列成功率。 限制：使用已发表仿真样本，原始初态和随机种子未公开。
- [atommovr 图 5c 的双物种重排仿真](results/atommovr-fig5c-20261210/metrics.json)：按公开设置重新生成初态，比较 InsideOut 与 NaiveParHung 在六种目标规模上的成功率。 限制：限于双物种分区目标、60% 总装载、无噪声、单轮。作者归档的生成版本与随机种子未知。
- [atommovr 图 2b 的论文填充率分布](results/atommovr-fig2b-author-20261210/metrics.json)：由作者公开的 3,000 次仿真记录，按原图 24 个区间重算直方图。 限制：作者归档未记录逐次初态和随机种子。
- [atommovr 图 2b 的多轮重排仿真](results/atommovr-fig2b-20261210/metrics.json)：同一批初态分别允许 1、2、3 轮，每组重新模拟 1,000 次，对照论文分布。图 2b 的 1、2、3 轮平均填充率在作者归档为 90.548%、97.105%、98.264%，本次为 90.557%、97.222%、98.434%，相差 +0.009、+0.117、+0.170 个百分点。三轮组峰值均在 98.750% 至 99.375%，论文 465 次，本次 469 次。 限制：固定寿命 15 秒，使用作者的轮间无成像等待模型。
- [atommovr 图 2a 的论文成功率曲线与阈值](results/atommovr-fig2a-author-20261210/metrics.json)：以作者公开的 22,000 条填充率记录重建四种寿命下的 44 个成功率；沿原图取其中 40 个点拟合阈值。 限制：归档未保存原始初态、随机种子和生成时的代码版本。
- [atommovr 图 2a 的寿命与无缺陷阵列规模](results/atommovr-fig2a-20261210/metrics.json)：四种寿命、十一种目标规模各重新运行 500 次单轮重排。图 2a 中寿命为 10、100、1,000、10,000 秒时，50% 成功率对应的目标位点数按作者归档拟合为 242.6、887.4、3137.1、7225.0，本次为 247.1、892.8、3100.3、7013.7，差值为 +4.5、+5.4、-36.8、-211.3 个位点。10,000 秒的两项阈值均超出实测范围。 限制：使用公开 Notebook 的 BCv2，按原图从第二个规模起拟合。最长寿命的 50% 阈值超过最大目标 4,624 位点。
- [atommovr 图 5d、5e 的作者归档结果](results/atommovr-fig5de-author-20261210/metrics.json)：从作者归档的 40,800 条逐次填充率重算成功次数，并提取原图使用的成功试次平均搬运时间。 限制：归档缺少原始初态和逐次搬运时间。
- [atommovr 图 5d、5e 的装载率和布局仿真](results/atommovr-fig5de-20261210/metrics.json)：17 个装载率、三种布局和两种算法，每组 400 次。图 5d 的 102 个点，成功率与论文归档平均相差 0.71 个百分点（绝对差）。图 5e 有 72 个点可直接比较成功试次的平均搬运时间，平均绝对差为 0.47 ms。 限制：无损耗单轮双物种重排。以新种子生成初态，零成功时没有条件均时。
- [atommovr 图 3 原图时间与表 1 指数](results/atommovr-fig3-author-20261210/metrics.json)：从作者 NetCDF 恢复 18 个均时，从发表 SVG 读取 12 个理论下界均时，并对照表 1 的五个本研究指数。 限制：发表图误差条不足以还原下界的逐次标准差。
- [atommovr 图 3 与表 1 的重排时间标度](results/atommovr-fig3-20261210/metrics.json)：图 3 与表 1 已按每点 100 次完成。三种重排算法的 1,800 次试验均成功，按作者绘图横轴拟合的五个指数与论文最多相差 0.0130。 限制：两套下界规模使用不同随机初态。公开 Notebook 下界的实际目标数为 100–900，绘图横轴为 49–441。发表批次的两份逐次下界数据未找到，其实际目标规模仍无法独立确认。
- [AtomMovr 图 5d 的装载与重排](results/atommovr-supply-20261215/metrics.json)：图 5d 在 30% 装载、分区布局下，InsideOut 成功次数从论文 348/400 变为 338/400。差值 −2.50 个百分点中，−2.25 来自数量不足，−0.25 来自足量后失败。 限制：未取得作者逐次初态，短缺分解只依据归档汇总数据。
- [AtomMovr 图 5e 的重排时间](results/atommovr-time-20261215/metrics.json)：棋盘交叉点从作者数据的 90.249% 移至本地 90.208%，低 0.041 个百分点。水平条纹第二次交叉从 63.876% 移至 72.451%，高 8.575 个百分点。 限制：成功条件均时无法说明失败试次的耗时。交叉点取自相邻装载率的线性插值。

可复用源码：

- [atommovr](https://github.com/bernienlab/atommovr/tree/cca2553985bb9d81b19cae9b83074df4816502f9)（作者源码；许可：主工程 MIT。图 3 调用的 PPSU2023 子项目按其自身许可使用。）：图 2a、2b、4、5c、5d 和 5e 均直接使用固定作者实现，按公开 Notebook 设置重新采样，并与各自的逐次归档比较。图 3 和表 1 另用作者的并行 Hungarian、瓶颈匹配及拟合代码，对照归档与发表曲线。

可实现部分：作者的 Hungarian、BCv2、InsideOut、NaiveParHung、Benchmarking、运动和损耗模型，以及图 2a、2b、4、5c、5d 和 5e 的 Notebook 与 NetCDF。图 3 还使用并行 Hungarian、PPSU 求解器及时间归档。

缺少的条件：作者原始种子、初态和生成环境未知。图 5e 只归档了成功条件均时，缺少逐次时间。公开 Notebook 下界的实际目标数为 100–900，绘图横轴为 49–441。发表批次的两份逐次下界数据未找到，其实际目标规模仍无法独立确认。未取得作者逐次初态，短缺分解只依据归档汇总数据。成功条件均时无法说明失败试次的耗时。交叉点取自相邻装载率的线性插值。

比较方式与限制：图 2a 比较四种寿命的成功率曲线和 50% 阈值，最长寿命的阈值来自外推。新仿真沿用公开 Notebook 的 BCv2，归档生成时的算法版本未知。图 2b 按原图分箱对照最终填充率分布，1、2、3 轮组共用初态，各自模拟损耗。图 4 比较完整阵列成功率与 rH/rBC，时间只平均成功样本，sufficient_rate 受动作后检查和数组共享影响。图 5c 要求每个目标位点物种正确，两种算法使用同一批初态。图 5d 的成功率包含全部初态，图 5e 按公开 Notebook 的范围比较成功试次的均时。本次 InsideOut 在 30% 装载、分区布局中有一次原子数足够但仅填对 64/100 个位点。各图均按原预算保留全部失败。图 3 逐点比较成功试次均时和两种距离下界，以六点拟合表 1 指数。另按与算法相同的目标数重跑下界。

来源与版本：

- [arXiv v2，2026-07-21；Quantum 10,2177，2026-07-29](https://arxiv.org/html/2508.02670v2)：§2–7、附录 A、B1 部分。本地新仿真覆盖图 2a、2b、4、5c、5d 和 5e。图 3、表 1 已按发表曲线、印刷指数与本地新仿真对照。
- [cca2553985bb9d81b19cae9b83074df4816502f9](https://github.com/bernienlab/atommovr/tree/cca2553985bb9d81b19cae9b83074df4816502f9)：paper_figures.ipynb、data/fig2a_final_260505.nc、data/fig2b_final_260505.nc、data/fig3_final_260508.nc、data/fig4_final_260505.nc、data/fig5c_final_260507.nc、data/fig5de_260513.nc，以及相应的算法、基准程序和测试，以及 PPSU2023 下界求解器。
