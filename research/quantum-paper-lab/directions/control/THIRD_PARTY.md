# 实验控制与自动优化：第三方来源与许可

优先直接调用固定版库或作者 checkout；不复制上游实现到自有模块。下列版本分别对应各实验环境，不能混用；本地依赖记录不代表作者锁文件。

![怎样追到控制实验实际采用的代码？ 冷原子磁光阱，作者发布的模拟器、查找表和成像网络 → 本地兼容移植，按发布配置训练与评估 DDPG。另一路从自旋自动调参，作者公开的分析 Notebook 和测量数据库 → 归档分析，复用拟合与计时代码，记录数据所对应的运行。](figures/third-party.svg)

## 自旋全自动调参：Rabi 分析、拟合与归档计时

2026-11-06 复用 [fully-autonomous-tuning](https://github.com/oxquantum-repo/fully-autonomous-tuning/tree/ea95449327b9e1843d349753211549865055b3e9) 的固定提交 `ea95449327b9e1843d349753211549865055b3e9`，主许可 MIT。原样执行 `demonstrations/Rabi chevron analysis.ipynb` 的 cell 1–2，PCA 直接导入作者 `data_visualisation/utils.py`；入口 cell 改为本地临时数据库和 Agg 绘图，不运行设备流水线。追加批次按 `All qubits found.ipynb` 的固定 cell 直接复用 `PCA`、`fit_rabi_oscillations`、`rabi_oscillations`，按 `Tuning times and locations.ipynb` 复用 `get_grouped_times` 与 `get_total_time`，未执行完整 Notebook。

测量数据来自 [Zenodo 17745220](https://zenodo.org/records/17745220)，CC-BY-4.0。归档下载后核对大小和 MD5，提取数据库并读取指定运行状态；[SOURCE.json](data/spin-tuning-zenodo-17745220/SOURCE.json)保存来源与数据库哈希。NumPy、Matplotlib 做了 Python 3.11 兼容适配，QCoDeS 采用本地固定版本，详见[依赖](requirements-spin.txt)和[重算报告](SPIN_TUNING_COMPARISON.md)。第一批共振定位与缓存一致，实际采样轴另列；追加拟合保留缓存差值、非有限协方差与警告，计时与缓存统计一致但不同于正式论文。受限归档读取用惰性 `Candidate`，计时专用模式跳过无关 torch storage/tensor，不执行嵌套反序列化；首次读取失败记录保留。QCoDeS 使用临时副本，原数据库未改动。

## k-agents 合成结果判断

2026-11-05 直接运行以下固定源码中的合成模型、拟合、绘图与判断提示构造。当前只生成输入并捕获请求，未调用模型；范围和失败记录见[实验报告](K_AGENTS_SYNTHETIC_COMPARISON.md)。

| 源码 | 固定 commit | 许可与采用范围 |
| --- | --- | --- |
| [LeeQ](https://github.com/ShuxiangCao/LeeQ/tree/84947834a02bb2edecf9217b366041d1c0382497) | `84947834a02bb2edecf9217b366041d1c0382497` | Patterns 论文归档；LICENSE 为 BSD-3-Clause、pyproject 声明 MIT，保留冲突。直接调用 inspection 四任务及实验 `run_simulated` |
| [k_agents](https://github.com/EvoEvolver/k_agents/tree/50f7bf603906b785a3053dda090d18dd709ae8da) | `50f7bf603906b785a3053dda090d18dd709ae8da` | Patterns 论文归档；所读根目录未见 LICENSE/COPYING/NOTICE，许可未确认。复用视觉提示、示例图、汇总和图像转换 |
| [MinimalLLM](https://github.com/EvoEvolver/MinimalLLM/tree/0b6665e431e7d8f03dd8f2f85cbccff868464005) | `0b6665e431e7d8f03dd8f2f85cbccff868464005` | 所读根目录未见 LICENSE，许可未确认。复用消息组织与配置，实际 `Chat.complete` 被本地捕获函数替换，底层调用禁用 |
| [LabChronicle](https://github.com/ShuxiangCao/LabChronicle/tree/d6d1d280355afedd47295a1f5c0aaf92c83a1c12) | `d6d1d280355afedd47295a1f5c0aaf92c83a1c12` | MIT；复用实验记录及绘图装饰器，使用 memory handler |
| [Fibers](https://github.com/EvoEvolver/Fibers/tree/705cbdadd95ed49608e3acabbe61d6a502c6c380) | `705cbdadd95ed49608e3acabbe61d6a502c6c380` | MIT；LeeQ 的依赖 |

后三个版本按截至 2025-06-04 UTC 的最后提交重建，不能称为作者固定依赖。压缩包来源、hash 和安装版本见[run.json](results/k-agents-synthetic-20261105/run.json)及各 checkout 的 `UPSTREAM.json`；完整包版本见[本地环境清单](results/k-agents-synthetic-20261105/requirements-environment.txt)。本环境主要使用 NumPy 1.26.0、SciPy 1.15.3、Matplotlib 3.10.3、Plotly 5.24.1、Kaleido 0.2.1、scikit-learn 1.6.1、QuTiP 5.1.1。

本地 [k_agents_synthetic.py](scripts/k_agents_synthetic.py) 保存数组、图像和请求模板，省去需要真实 `success` 的 GUI 着色显示，保留作者提取顺序。未修改上游合成模型、标签或拟合函数；共振拟合异常原样保留，接口缺口与先导失败另列。省去真实调用及重试的随机消耗，不能保证恢复历史逐位输入。

## 既有控制与优化实验

- [单原子腔冷却作者实现](https://github.com/math2peters/deep_RL_cavity_feedback_cooling)：MIT；版本 `ad938ca8c7643891f7e21e0e93caba17471b89c9`。已运行作者冻结控制器：13 组各 2 个仿真回合。
- [Pulser](https://github.com/pasqal-io/Pulser)：Apache-2.0；版本 `见 requirements.lock 与 run.json`。单/双原子理想仿真与脉冲优化已运行。
- [RL coach for MOT](https://github.com/MPI-IS/RL-coach-for-MOT)：Apache-2.0；版本 `f2ba16c5e97fbd3dad724815a82908116dfba8bf`。已阅读原 Python 3.7 / TensorFlow 1 实现并兼容移植到 PyTorch，复用作者查表环境和 H5 生成器；短运行与恢复一致性完成，完整预算训练进行中。
- [SciPy](https://github.com/scipy/scipy)：BSD-3-Clause；版本 `1.12.0 / 1.13.1`。匹配、脉冲优化与通用优化器基线已运行。
- [pycma](https://github.com/CMA-ES/pycma)：BSD-3-Clause；版本 `4.4.0`。统一调用预算的 CMA-ES 合成函数对照，以及同模型里德堡平滑脉冲的两目标搜索。通过既有 `optimization.py` 调用，不另写 CMA-ES；该搜索不是论文 IU 策略。
- [PySwarms](https://github.com/ljvmiranda921/pyswarms)：MIT；版本 `1.3.0`。统一调用预算的 PSO 合成函数对照已运行。
- [BayesianOptimization](https://github.com/bayesian-optimization/BayesianOptimization)：MIT；版本 `2.0.4`。统一调用预算的贝叶斯优化合成函数对照已运行。
- [scikit-learn](https://github.com/scikit-learn/scikit-learn)：BSD-3-Clause；版本 `1.9.1`。本地 EI 对照直接复用 GaussianProcessRegressor 和 Matérn 核，未手写 GP/似然/核。
- [threadpoolctl](https://github.com/joblib/threadpoolctl)：BSD-3-Clause；版本 `3.7.0`。对照中将 BLAS 限为单线程，减少数值线程调度开销。
- [QuTiP](https://github.com/qutip/qutip)：BSD-3-Clause；版本 `5.3.1`。直接构造四能级里德堡哈密顿量、衰减算符和 Lindblad 生成元；矩阵指数与本征分解调用 SciPy 1.12.0。
- [Stable-Baselines3](https://github.com/DLR-RM/stable-baselines3)：MIT；版本 `2.7.1`。复用策略网络、Gymnasium 接口、回调、日志和模型存取；通过现有 `log_std_init` 配置进行初始探索尺度对照。
- [SB3-Contrib](https://github.com/Stable-Baselines-Team/stable-baselines3-contrib)：MIT；版本 `2.7.1`。直接复用 TRPO，完成里德堡 IU/TU、初值、去惩罚、探索尺度和新旧终点目标的两种子短训练，未另写优化器。

带噪对照共用 `optimization.py` 的 SciPy 1.12.0、pycma 4.4.0、PySwarms 1.3.0 与 BayesianOptimization 2.0.4。后者属于论文所称的 FMFN 开源工程，但本地使用独立的 EI 计算配置，不等同于原文完整设置；原有默认贝叶斯基线保留。`optimizer_benchmark.py` 补独立合成目标和事后真值评分，`run_optimizer_benchmark.py` 补配对种子、预算矩阵与逐调用归档。没有复制 LILDE、AX 或 JCM 实现。

里德堡论文作者代码未确认。`rydberg_control.py` 补论文模型、IU/TU 动作映射、奖励和固定脉冲评分；`run_rydberg_control.py` 补共同训练预算与归档。未复制作者策略或另写 TRPO，也未把旧 Pulser 二能级基线作为本文四能级模型。QuTiP、SB3 和 SB3-Contrib 许可证均可在固定版本安装包中查看。

探索对照依据 [SB3 RL Tips](https://stable-baselines3.readthedocs.io/en/v2.7.0/guide/rl_tips.html) 和实际安装的 2.7.1 源码：阅读 `on_policy_algorithm.py`、`buffers.py`、`trpo.py`，确认环境执行裁剪后的动作、策略更新使用原始 Gaussian 样本。新增脚本只拆分首批 surrogate 梯度并调整初始标准差，TRPO 更新仍由原库执行。检索到的 [RLfD](https://github.com/cyrus-baker/RlfdQcontrol)、[RydOpt](https://github.com/dflocher/rydopt) 和 [Krotov](https://github.com/qucontrol/krotov) 未接入；采用范围与模型差异见 [里德堡对照](RYDBERG_CONTROL_COMPARISON.md)。

完整门分析继续调用 QuTiP 5.3.1 的 `to_choi` 与 unitary-target `process_fidelity`，不复制通道工具。保留泄漏的 Haar 公式依据 [Pedersen et al.](https://arxiv.org/html/quant-ph/0701138v1) 式 (1)、(3)、(5)，本地另实现物理矩阵单位传播和解析相位诊断；没有直接套用 `average_gate_fidelity` 的保迹公式。

新目标训练参考 [Krotov 1.3.0 的 F_avg 文档](https://qucontrol.github.io/krotov/v1.3.0/API/krotov.functionals.html)和[固定版本源码](https://raw.githubusercontent.com/qucontrol/krotov/v1.3.0/src/krotov/functionals.py)中的耗散门公式与 d² 矩阵单位传播方式；未安装或复制 Krotov 实现，也未采用其优化器。Krotov 的 i·d+j 排序与本地 QuTiP 列堆叠不同，本地沿用 i+4j。其 F_avg 为评估函数，没有对应终端梯度接口；本次 TRPO 只使用标量奖励，沿用现有 SB3-Contrib 2.7.1。新 Haar 目标保留存活项和原占据惩罚，原 IU 模型直接复用归档。

实际补偿研究复用 pycma 4.4.0、现有 `optimization.py` 和完整四能级 Lindblad 传播器，仅增加受限尾段参数化。查阅 [Sola et al. arXiv:2601.01521v1](https://arxiv.org/html/2601.01521v1)（2026-01-04）的双光子光移与门相位分析，未采用其绝热消除、强阻塞模型或三脉冲 SOP；v2 HTML 返回 404，本地引用限 v1。查阅 [Pulser 1.6.1](https://pulser.readthedocs.io/en/v1.6.1/tutorials/phase_shifts_vz_gates.html) 的虚拟 Z 文档，明确参考系更新不能代替本次要求的实际末端补偿。另检索到 [2015 CNOT 实验](https://arxiv.org/abs/1506.06416)（DOI:10.1103/PhysRevA.92.022336），只取得摘要/搜索片段，没有完整阅读 PDF，不将其具体实验设置写成本地方案。没有新增或复制第三方代码。

缩短修正段时进一步阅读以下固定源码；两个项目均未安装、运行或复制到本仓库。实际优化继续直接调用 pycma 4.4.0。

- [RydOpt](https://github.com/dflocher/rydopt/tree/ca98defe313fd2e67e09009ce07a591539da0912)：MIT，commit `ca98defe313fd2e67e09009ce07a591539da0912`（2026-08-05）。阅读 `src/rydopt/simulation/rydberg_time.py` 的占据时间积分、`src/rydopt/optimization/optimize.py` 的误差容限筛选与最短时长选择，以及 `docs/examples/two_photon.ipynb`。本地采用“先满足门效果、再比较时长”的选择顺序，并沿用已有四态线性占据积分。该双光子 CZ 示例使用有限相互作用，先无衰减优化、再加入中间态衰减评分；本地保持非对称四能级 CNOT、固定失谐与全过程 Lindblad 传播，没有移植其哈密顿量、损失函数或 JAX 求导。
- [SchusterLab quantum-optimal-control](https://github.com/SchusterLab/quantum-optimal-control/blob/7d6ce923673e0e625bdc943cd052f4e7d3934e6b/quantum_optimal_control/core/regularization_functions.py)：commit `7d6ce923673e0e625bdc943cd052f4e7d3934e6b`（2021-03-31），该 checkout 未找到许可文件，许可未确认。阅读 forbidden-state、幅度与导数正则项，只参考中途占据可进入目标的思路。其 `tf.nn.l2_loss(forbidden_state_pop)` 为占据概率平方和的一半，本地使用原线性占据积分；新增泄漏权重 1、占据惩罚权重 0.002 是本地预设，不是该项目推荐值，也没有复制 TensorFlow 实现。

训练取舍研究（2026-10-30）进一步参考 [RL4qcWpc](https://github.com/jan-o-e/RL4qcWpc/tree/0ead12b89d551eaa5c1455652c76c82685054f4e)，固定 commit `0ead12b89d551eaa5c1455652c76c82685054f4e`。对应 Ernst et al., [Reinforcement Learning for Quantum Control under Physical Constraints](https://proceedings.mlr.press/v267/ernst25a.html)，ICML 2025，PMLR 267:15463–15489；阅读范围为 [arXiv:2501.14372v2](https://arxiv.org/html/2501.14372v2)（2025-05-27）的 §4.2 与式 (2)、README、`rl_working/envs/single_rydberg_env.py` 490–608 行及 `rl_working/env_configs/configs.py` 86–110 行。该 checkout 未找到 LICENSE/COPYING，许可未确认；未安装、执行或复制代码。

采用范围是“对数保真度收益与占据等代价分别加权”。上游 `fid_factor*fid_reward-x_penalty*(x_pop1+x_pop2+x_pop3)-area_penalty-smoothness_penalty` 使用不同的目标态、CZ 模型及 PPO/JAX；`log_fidelity` 为自然对数，部分正则项相对参考脉冲归一化，CZ 配置 `fid_reward=4`、`x_penalty=1`、`t_total=0.25` 不能直接映射到本地。本地仍为完整 CNOT Haar 指标、log10、原四态线性占据积分与 SB3-Contrib TRPO，仅预设权重 0、0.1、0.3、1；没有移植作者实现，物理衰减未改变。


从好方案起步的训练（2026-10-30）先检索并阅读下列公开实现，实际学习器继续调用 SB3-Contrib 2.7.1 TRPO；两个上游均未安装、运行或复制。

- [Residual Policy Learning](https://arxiv.org/abs/1812.06298) / [固定源码](https://github.com/k-r-allen/residual-policy-learning/tree/ab330ee425463459f1dd7daa4b571104ae449118)。阅读 `tensorflow/experiment/models/actor_critic_last_zeros.py`、`models/utils.py` 的 `nn_last_zero`，以及 `rpl_environments/rpl_environments/envs/residual_mpc_push_env.py` 56–85 行。采用“固定控制器与策略动作相加、随后裁剪，均值输出末层置零”的结构。本地固定控制器是已归档脉冲的 IU 增量，残差系数为 1；上游环境使用系数 2，学习器为 DDPG/HER，并有 critic warmup，本地均未采用。未确认仓库级许可证，素材许可证不视作代码许可。
- [RlfdQcontrol 固定源码](https://github.com/cyrus-baker/RlfdQcontrol/tree/e08c5cd2347de0d02d9dfdeda3612631c205ed16)，对应 [Robust quantum control using reinforcement learning from demonstration](https://doi.org/10.1038/s41534-025-01065-2)。阅读 README、`RLfD/PPOfd.py` 156–275 行及双量子比特、玻色编码示范脚本，确认使用示范观测/动作的负对数似然预训练，再做 PPO；不是简单把策略权重载入。本次 DOI 全文访问未成功，不将仓库阅读写成论文全文阅读。未确认仓库级许可；本轮未采用行为克隆，避免单条轨迹的拟合误差混入起点比较。
- [imitation 的 BC 文档](https://imitation.readthedocs.io/en/stable/algorithms/bc.html)只作为示范学习接口参考，未安装或调用。

本地 `run_rydberg_warm_start.py` 复用原动力学、完整门评分、TRPO 和训练记录，仅补脉冲转增量、残差环境与配对运行。所有组统一增加时间坐标并将 actor 均值末层置零；因此旧 24 维、随机末层训练仅作历史背景。公开实现没有提供本地的标准差 0.03/1、权重 0.1 或 128 回合预算，这些都是事先固定的本地设置。原里德堡论文作者训练源码仍未确认。

降低末端泄漏的对照（2026-10-30）再次查阅原论文及源码线索，仍未确认作者训练仓库；在训练前阅读以下两处公开实现。实际动力学和学习器继续复用 QuTiP、SciPy 与 SB3-Contrib，没有新增依赖。

- [qopt 固定源码](https://github.com/qutech/qopt/blob/448c78863d394c775f5d4eb60d9139f163dc1411/qopt/cost_functions.py#L1629)，commit `448c78863d394c775f5d4eb60d9139f163dc1411`，GPL-3.0-or-later。阅读 `LeakageError` 1629–1668 行及[官方源码文档](https://qopt.readthedocs.io/en/latest/_modules/qopt/cost_functions.html)：以末端投影传播子 V 定义 `1-Tr(V†V)/d`。本地使用已有开放系统通道对应的 `1-Tr E_logical(I)/4`，作为每回合一次的末端扣分。仅参考数学定义，未复制、安装或运行 qopt；λ=10 是本地预设，非上游建议。
- [Q-CTRL Rydberg CZ 教程](https://docs.q-ctrl.com/boulder-opal/toolkit/apply/rydberg-atom-quantum-computing/design-robust-rydberg-blockade-two-qubit-gates-in-cold-atoms)，2026-10-30 阅读 `optimize_cz_gate`、r 占据求和及 decay 解释。其占据积分（rr 计两个激发）用于优化时近似衰减，与末端泄漏概率不同。本地保留原占据代价和全过程真实 Lindblad 衰减，没有移植三能级 CZ 模型、自由相位参数或其 `log(infidelity+penalty*decay_cost)` 目标，也没有调用商业服务。

`run_rydberg_leakage.py` 只补显式末端泄漏项、固定八组配对运行及末态布居分解。末端泄漏按含 e、不含 r；含 r、不含 e；同时含 e/r 三类互斥统计，rr 只计一次。完整门 Haar 指标本已包含泄漏，新项只是提高其权重，不能保证最终满足容差；训练前设置见 [协议](RYDBERG_LEAKAGE_PROTOCOL.md)。

泄漏改善的种子重复实验（2026-10-30）沿用上述模型与学习器，先阅读以下公开资料，再固定[新增种子协议](RYDBERG_LEAKAGE_STABILITY_PROTOCOL.md)。原文 v1 的正文链接仍未提供已确认的作者训练仓库。

- [SB3 v2.7.1 RL tips 源文件](https://github.com/DLR-RM/stable-baselines3/blob/v2.7.1/docs/guide/rl_tips.rst)，MIT：采用多随机种子重复运行的建议。每次仍直接调用 SB3-Contrib 2.7.1 TRPO；未改训练算法或选择中途最好模型。
- [rliable 固定源码](https://github.com/google-research/rliable/blob/3ccd9f4dea577a04d3d2b557f259aac08badbd81/rliable/library.py)，commit `3ccd9f4dea577a04d3d2b557f259aac08badbd81`（2024-08-12），Apache-2.0：阅读 README、`StratifiedBootstrap` 与 `StratifiedIndependentBootstrap`。参考展示全部运行分布和不确定性的原则；本地两条相关起点不作为独立任务做聚合推断。未安装、复制或运行 rliable，本轮同种子配对胜率也不是其跨运行 probability of improvement。
- [SciPy 1.12.0 proportion_ci](https://docs.scipy.org/doc/scipy-1.12.0/reference/generated/scipy.stats._result_classes.BinomTestResult.proportion_ci.html)及[固定源码](https://github.com/scipy/scipy/blob/v1.12.0/scipy/stats/_binomtest.py)，BSD-3-Clause：直接调用现有 `binomtest(...).proportion_ci(method='exact')`，分别计算每个起点四个新种子的双侧 95% Clopper–Pearson 区间。区间依赖固定起点下种子运行独立同分布的假设，不用于外推硬件表现或其他起点；没有新增统计依赖。

`run_rydberg_leakage_stability.py` 只负责新增种子的入口、按起点和种子配对及作图；训练复用 `run_rydberg_leakage.run`，旧种子 0/1 只读复用，主要结果限定为预先固定的新种子 2–5。

避免门效果退步（2026-10-31）复用 [SB3-Contrib v2.7.1 TRPO 源码](https://github.com/Stable-Baselines-Team/stable-baselines3-contrib/blob/v2.7.1/sb3_contrib/trpo/trpo.py)的标准更新，新增 `FidelityGuardTRPO` 子类在其后评估完整确定性脉冲。F 下降时恢复全部 actor（含 `log_std`），保留独立 critic。没有复制或重写自然梯度、KL 回溯和价值学习；`train/*` 日志描述候选，`guard/*` 与逐更新 JSON 描述实际保留策略。

方法参考 [Achiam et al., Constrained Policy Optimization（ICML 2017）摘要](https://proceedings.mlr.press/v70/achiam17a.html)及[作者约束优化器](https://github.com/jachiam/cpo/blob/5c83925a84bc21dfc9f8bceb82f85daf2937e595/optimizers/conjugate_constraint_optimizer.py)，固定 commit `5c83925a84bc21dfc9f8bceb82f85daf2937e595`，阅读约 612–748 行的约束接受、回溯与失败恢复。只借鉴检查和恢复思路，未复制、安装或运行；仓库根未找到许可文件。未实现其约束梯度、可行恢复或理论保证，不能称为 CPO。原文 v1 与 GitHub 仓库搜索 `2605.04628`、`Rydberg TRPO` 已再次查看，在该检索范围内仍未确认里德堡论文作者训练仓库。


测量反馈实现改编 [PureJaxRL recurrent PPO](https://github.com/luchris429/purejaxrl/blob/31756b197773a52db763fdbe6d635e4b46522a73/purejaxrl/ppo_rnn.py)，commit `31756b197773a52db763fdbe6d635e4b46522a73`，Apache-2.0，许可全文见 [licenses/PureJaxRL-APACHE-2.0.txt](licenses/PureJaxRL-APACHE-2.0.txt)。保留完整序列小批、GAE、PPO裁剪更新结构，改为连续高斯动作、论文GRU128/双MLP256–128、有限回合终端奖励及物理环境；解析高斯概率代替Distrax。物理模型按CPL补充材料重建，未取得作者策略代码。原六项测试覆盖传播、测量、奖励期望、BHM谱、GAE及循环网络/训练断点；精确Born测量及反馈探索下限使当前测试增至九项。

2026-11-04 的GHZ探索恢复研究继续复用上述PPO，只增加反馈动作标准差下限，并保持采样与概率计算一致。查阅 [Spinning Up PPO 的探索说明](https://spinningup.openai.com/en/latest/algorithms/ppo.html#exploration-vs-exploitation)及 [Huang等（2022）的PPO实现说明](https://iclr-blog-track.github.io/2022/03/25/ppo-implementation-details/)，参考连续高斯策略和执行裁剪前动作的概率计算；未复制新上游代码，也未增加entropy奖励。下限0.3及有限续训方案为本地预设，不是论文或这些参考资料给出的GHZ配置。

同日的[早期探索对照](results/measurement-ghz4-early-exploration-20261104/study.json)沿用同一标准差下限实现，从相同随机初始化完成单次20,000更新训练，正常组复用旧完整训练。再次阅读Spinning Up的探索说明仅作为研究动机，没有引入新上游代码、参数建议或训练算法；新增入口参数与逐更新记录用于执行既定方案，最终评估继续复用现有闭环回放和末态统计。[最终交叉比较](results/measurement-ghz4-early-exploration-20261104/final-comparison/comparison.json)复用6,000条已有测试、新增6,000条闭环测试，各组来源保存在[分析记录](results/measurement-ghz4-early-exploration-20261104/final-comparison/run.json)。

## Braunstein 与 Kimble 的连续变量传态

[图 2 和保真度对照](BRAUNSTEIN_KIMBLE_COMPARISON.md)使用 [QuTiP 5.3.1](https://github.com/qutip/qutip/tree/v5.3.1)（BSD-3-Clause）的 `coherent`、`wigner` 构造奇猫态，在论文的相空间单位下取 `g=2`。SciPy 用于卷积、插值和轮廓距离，Poppler 的 pdfimages 提取同版原图。第三方传态示例只用于检查相位及损耗约定，未复制代码。传态噪声、保真度与投影按原文独立实现，未确认作者作图程序。

## Cirac 等的双腔量子态传输

[式 (10) 与图 2 对照](CIRAC_TRANSFER_COMPARISON.md)复用 [SciPy 1.12.0](https://github.com/scipy/scipy/tree/v1.12.0)（BSD-3-Clause）的 solve_ivp / DOP853。双腔方程与脉冲独立实现。[预印本 v1 源包](https://arxiv.org/src/quant-ph/9611017v1)的 distfig2.ps 仅用于读取图上坐标。未复制第三方协议代码，未确认作者仿真程序。

## Birnbaum 等的光子阻塞

[对照报告](BIRNBAUM_BLOCKADE_COMPARISON.md)中使用 [QuTiP 5.3.1](https://github.com/qutip/qutip/tree/v5.3.1) 构造跃迁系数、算符和主方程，用 [SciPy 1.12.0](https://github.com/scipy/scipy/tree/v1.12.0) 解稀疏线性系统，两者均为 BSD-3-Clause。Poppler 的 pdftocairo 作为外部命令读取作者补充图。未引入他人仿真代码，模型和截断由本地脚本实现。

## 随附许可和作图数据

磁光阱环境移植及单原子腔冷却的许可见 [RL coach for MOT](licenses/RL-coach-for-MOT-Apache-2.0.txt) 和 [Peters 等的腔冷却实现](licenses/Peters-MIT.txt)。

[少激发关联态对照](results/jaworowski-laughlin/README.md)采用 Błażej Jaworowski 与 Darrick Chang 的[作者数据与代码 v1.1.0](https://doi.org/10.5281/zenodo.17209638)，按 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 使用。这里汇总逐点数值、比较差值并重绘驱动曲线。

## 量子干涉分类器与 Iris

[Schuld 等表 I、II](SCHULD_IRIS_COMPARISON.md)采用 [Mark Fingerhuth 的作者工程](https://github.com/markf94/earliest_qml_implementation_on_qpu/tree/ccc5ed1da1106ec70e416e8acac7a13c4c5e1dea)中的两条 QASM，MIT，© 2017 Mark Fingerhuth。通过外部 checkout 运行表 I，未复制上游代码。表 II 采用本地理想干涉计算，未取得作者的表 II 程序。

[iris23.csv](results/schuld-iris-20261223/iris23.csv) 取自 R. A. Fisher, Iris (1936), UCI Machine Learning Repository，[DOI 10.24432/C56C76](https://doi.org/10.24432/C56C76)，按 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 提供。从[原压缩包](https://archive.ics.uci.edu/static/public/53/iris.zip)的 `iris.data` 仅选原表第 51–150 行，加列名和原表行号，保留原始四维数值、物种标签和顺序。
