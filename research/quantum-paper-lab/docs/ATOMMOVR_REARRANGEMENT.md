# atommovr：把重排策略放进相同的时间与损耗模型

[新论文导读](NEW_PAPERS_2026.md) · [光镊、冷却与重排](NEUTRAL_ATOM_TWEEZERS.md) · [跨专题方法选择](METHOD_SELECTION.md)

本文解读 Nikhil K Harle、Bo-Yu Chen、Bob Bao、Hannes Bernien 的 **atommovr: An open-source simulation framework for rearrangement in atomic arrays**。正式版为 *Quantum* **10, 2177**（2026-07-29），[DOI: 10.22331/q-2026-07-29-2177](https://doi.org/10.22331/q-2026-07-29-2177)。实际阅读 [arXiv:2508.02670v2](https://arxiv.org/html/2508.02670v2)（2026-07-21）的摘要、§2–7、附录 A、B1 部分及正文中的双物种算法说明；正式页面指向此版本。未将未细读的其他附录记作全文阅读。

整理于 2026-11-05，2026-11-06 完成选定的 Fig. 4 仿真。已阅读作者源码和 Notebook 配置，从对应 NetCDF 的逐次填充率重算成功率并重画图表；原预算新仿真和最终对照也已完成，主要趋势复现、逐点仍有差异，具体结果以[图 4 对照](../directions/rearrangement/ATOMMOVR_COMPARISON.md)和运行文件为准。整篇论文仍是部分完成。没有执行整个 Notebook 或加载 pickle。来源 ID：`atommovr-v2`、`atommovr-code`。

2026-11-06 的可行性评估按面板整理了仿真条件、预算和结果选取规则，见 §6.1。2026-12-10 已按当时选定的图 5c 设置重跑六种目标规模，并与作者 NetCDF 逐点比较。InsideOut 在每种规模均成功 1,000 次，并行匈牙利基线随规模增大成功率下降。同日完成图 2b，三个轮数的填充率分布均已与论文逐组比较。图 2a 也已按每点 500 次完成，两组曲线均显示寿命越长，50% 概率能填满的目标越大。10,000 秒的阈值超出实测范围。图 5d、5e 已按每个条件 400 次完成。图 5d 的 102 个点，成功率与论文归档平均相差 0.71 个百分点（绝对差）。图 5e 有 72 个点可直接比较成功试次的平均搬运时间，平均绝对差为 0.47 ms。图 3 与表 1 已按每点 100 次完成。三种重排算法的 1,800 次试验均成功，按作者绘图横轴拟合的五个指数与论文最多相差 0.0130。发表批次的下界目标数仍待原始数组确认。[图 3 与表 1 对照](../directions/rearrangement/ATOMMOVR_FIG3_COMPARISON.md) · [图 5d、5e 对照](../directions/rearrangement/ATOMMOVR_FIG5DE_COMPARISON.md) · [图 2a 成功率与阈值](../directions/rearrangement/ATOMMOVR_FIG2A_COMPARISON.md) · [图 2b 分布对照](../directions/rearrangement/ATOMMOVR_FIG2B_COMPARISON.md) · [图 5c 成功次数与曲线](../directions/rearrangement/ATOMMOVR_FIG5C_COMPARISON.md)

![哪种损耗会改变重排算法的排名？ 原子寿命有限，搬运时间越长，失去原子的机会越多 → 时间主导的条件，从图 4 比较 Balance & Compact 的成功率。另一路从交接可能失败，每次拾取和释放都会增加损失机会 → 交接主导的条件，从相同图比较 Hungarian 的成功率。](assets/guide-atommovr-rearrangement.svg)

## 1. 要解决什么问题

重排算法可能分别优化总路程、最长路程、交接次数或并行批次。一个算法在某个几何指标上更好，不一定更容易得到完整目标阵列：原子可能在交接时丢失，也可能在等待和搬运期间丢失。

atommovr 将初始占据、合法运动、时间和随机损耗放在统一 Monte Carlo 框架中，比较这些目标怎样影响最终成功率。它不是用 AI 替代所有重排步骤，而是为匹配、启发式及后续学习方法提供更明确的比较环境。

## 2. 方法和物理模型

主要模型为方格阵列、交叉 AOD 控制的移动光镊。路径拆成水平、竖直或对角的一格移动片段，再施加移动与并行约束。框架区分移动、拾取与放下，允许统计碰撞、交接丢失和有限寿命。

论文比较 Hungarian、BalanceCompact、增加并行步骤的 ParHungarian，并用 LBAP 的 minimax 分配给出时间下界 `Z*`。最小化最长分配距离能限制“最快可能有多快”，但下界没有自动包含可执行调度所需的全部避碰、交接和运动限制。

附录 A 的详细计时使用位点间距 `s=5 μm`、平均速度 `vavg=0.1 m/s`、最大速度 `2vavg`，加速和减速各 `12.5 μs`，单次 transfer 为 `200 μs`。单片段时间写作：

`t = dmax/(2vavg) + s/(4vavg)·(δacc+δdec) + ttransfer·(δpickup+δputdown)`

其中 `dmax` 是该片段同时搬运中的最大物理距离，各 δ 表示该片段是否需要对应过程。简化的 naive 计时不含这些加减速和 transfer 项；两种计时不能跨图混用。

碰撞规则包括 AOD–AOD，以及携带原子的 AOD 与已占据静态光镊的交叉，相关原子按规则确定丢失。寿命和交接损耗另行随机采样。这个离散模型不等于连续波形和所有微观加热机制的完整模拟，共享额外时间的处理也可能偏保守。

## 3. 主要仿真任务分别在比较什么

| 位置 | 条件 | 主问题与指标 |
| --- | --- | --- |
| Fig. 2a | 单物种 BalanceCompact；寿命 10–10,000 秒，改变阵列规模，每点 500 shots | 完整目标成功率，以及 sigmoid 拟合得到的 50% 成功规模；较长寿命下涉及外推 |
| Fig. 2b | Hungarian；`50×50` 储备到 `36×36` 目标，寿命 15 秒，每组 1000 shots，分别允许 1、2、3 轮 | 最终填充率的分布，区别于整阵列成功率；没有计入轮间成像等待 |
| Fig. 3 / Table 1 | 无噪声，50% 装载；方形满填充目标，每点 100 个随机初态 | 物理重排时间随目标位点数 `N` 的拟合 `t(N)=cN^b`；启发式与下界的差距 |
| Fig. 4 | `16×16` 储备阵列到 `12×12` 满目标；60% 装载，每算法每点 400 shots、单轮；寿命 2–200 秒，交接错误参数 0.05–0.5% | Hungarian 与 BalanceCompact 的完整目标成功率；寿命损耗与交接损耗怎样改变选择。初态不足时重采，见 §5 |
| Fig. 5d/e | 无噪声双物种；`20×20` 储备阵列到 `10×10` 的 zones、zebra、checkerboard 目标；每点 400 初态 | InsideOut 与其他策略的避堵成功及成功时的重排时间 |
| Fig. 5c | 无噪声双物种；固定 60% 装载、改变目标规模；Notebook 设置每点 1000 shots | 规模改变时的成功率；不能把 Fig. 5 的所有面板都写成 400 次 |

Fig. 4 的成功率比值等高线使用 Gaussian `σ=1` 平滑，不能把平滑后的视觉分界当成没有统计误差的精确临界条件。

双物种的 InsideOut 从中心 `2×2` 区域向外逐层构建，把阻挡原子推向外层，同时保留已完成内层。它处理的是构建次序与拥堵，不是给噪声模型免费增加寿命；原子数量不足时仍会失败。

## 4. 原文结果怎样使用

Table 1 的时间标度指数如下，括号保留原文的不确定度表示。`N` 是满填充方形目标的位点数，不是边长。

| 方法 | 指数 b | 来源与身份 |
| --- | --- | --- |
| Z* 下界；Z* 网格下界 | 均为 0.45(6) | 本文下界计算，不是完整可执行算法 |
| BalanceCompact | 0.84(2) | 本文实现 |
| ParHungarian | 1.26(1) | 本文实现 |
| Hungarian | 1.45(1) | 本文实现 |
| Tetris | 1.03(7) | 引自文献 [34] |
| Hungarian | 1.6(1) | 引自文献 [34] |

指数刻画所测区间的规模变化，不给出某个小阵列一定谁快，也不是路径规划程序的 CPU 复杂度。prefactor、合法动作与计时模型还会影响具体规模下的结果。

Fig. 4 表明方法选择会随损耗机制变化：交接损耗占主导时，交接少的 Hungarian 更有利；有限寿命占主导时，并行更快的 BalanceCompact 更有利。因而“并行最多”不能单独决定哪个方法更适合实验。

Fig. 5 的接近 1 的成功率属于无噪声避堵任务，不能解释为含丢失条件下的完整存活率；低装载率时 InsideOut 也会失败。Fig. 5e 图注说明省略 ParHungarian 成功次数不超过 10 的点，但 Notebook 还限制了显示范围，不能把它当作唯一选点规则；时间曲线必须和失败概率一起看，具体见 §6.1。

## 5. 源码让统计含义更清楚的地方

阅读固定于 [commit cca2553985bb9d81b19cae9b83074df4816502f9](https://github.com/bernienlab/atommovr/tree/cca2553985bb9d81b19cae9b83074df4816502f9)。仓库含源码、测试、`pyproject.toml`、环境文件、教程、图表 Notebook 和数据；主项目 [LICENSE](https://github.com/bernienlab/atommovr/blob/cca2553985bb9d81b19cae9b83074df4816502f9/LICENSE) 为 MIT。PPSU2023、bottled 等第三方材料的许可需分别读取，不能由主项目许可推定。

| 位置 | 所读行为或资源 | 对使用的影响 |
| --- | --- | --- |
| [benchmarking.py:827–875](https://github.com/bernienlab/atommovr/blob/cca2553985bb9d81b19cae9b83074df4816502f9/atommovr/utils/benchmarking.py#L827-L875) | 只有成功样本才加入 `success_times`；返回 time 是这些值的均值，success 则平均全部 success_flags | time 是**成功条件下的时间**，不是全部初态的平均，也不是规划 CPU 耗时；必须和成功率一起报告 |
| 同一模块的 `check_sufficient_atoms` | 默认 True，Fig. 4 重跑单元未覆盖；不足时最多重采 100 次，达到上限后警告并继续 | 属于初态筛选，不能当作完全无条件的 60% 装载成功率。初始池共享，但重采在各算法/参数调用中进行，不能声称全部 shots 严格配对 |
| 同一模块的 `sufficient_flags`，结合 `AtomArray.py` 和 `core.py:atom_loss` | 动作完成后检查 `initial_config`，但它与动作前的阵列共享存储，可能先受动作原地修改，随后真空损耗才返回新数组 | 返回的 `sufficient_rate` 不是可靠的纯初态数量统计，不能将小于 1 解释为重采达到上限；该字段不参与完整目标成功判断，也不改变成功率分母。详见图 4 对照 |
| [Algorithm_class.py 的成功判断](https://github.com/bernienlab/atommovr/blob/cca2553985bb9d81b19cae9b83074df4816502f9/atommovr/algorithms/Algorithm_class.py#L83-L102) | Fig. 4 沿用 `do_ejection=False`，目标位置全部占据即可，允许目标外剩余原子 | 成功率分母是该比较点全部 shots；不能要求最终全阵列恰好等于目标，也不能以平均填充率代替成功率 |
| [paper_figures.ipynb](https://github.com/bernienlab/atommovr/blob/cca2553985bb9d81b19cae9b83074df4816502f9/paper_figures.ipynb) | Fig. 4 加载 `data/fig4_final_260505.nc`；Fig. 5c 使用 `fig5c_final_260507`、1000 shots；Fig. 5d/e 加载 `fig5de_260513.nc`、400 shots | 提供从面板回到数据与采样设置的入口；存在文件不等于本机已经重算 |
| 同一 Notebook 的 Fig. 3 | loader 请求 `fig3_final_260505.nc`，所读树中对应现有文件名为 `data/fig3_final_260508.nc`；引用的 `fig3_zstar_final_260508.npy` 与 `fig3_zstargrid_final_260508.npy` 也未在该树找到 | 需要明确文件与生成配置的对应，不能自动拿不同日期的数据替换后宣称原图复现 |
| 同一 Notebook 的 Fig. 4 重跑单元 | 原数据绘图设置 `n_shots_4=400`，但重跑单元写成 2；说明文字估计完整 400 次约 7 小时 | 2 次只能是示例预算。作者默认计时机器为 MacBook Pro M1 / 8GB；不能把其耗时估计当作本机测试 |
| [core.py 的随机数入口](https://github.com/bernienlab/atommovr/blob/cca2553985bb9d81b19cae9b83074df4816502f9/atommovr/utils/core.py#L177-L181) | 未传 rng 时新建 `np.random.default_rng()`；Fig. 4 Notebook 未固定 seed | 单独调用 `np.random.seed` 不能控制全部随机性；原始 seed 与生成提交未知，后续重跑需记录实际随机入口 |

2026-11-06 读取 [data/fig4_final_260505.nc](https://github.com/bernienlab/atommovr/blob/cca2553985bb9d81b19cae9b83074df4816502f9/data/fig4_final_260505.nc)：NetCDF3，10,550,668 bytes。`success rate`、`time`、`sufficient rate` 的维度均为 `(2,1,1,400,1,1)`，依次对应 algorithm、target、sys size、error model、physical params、num rounds。两算法为 Hungarian 与 Balance & Compact，系统边长 16、轮数 1。

`filling fraction` 和 `n targets` 是字符串形式的逐 shot 列表；两算法 × 400 个参数记录均为 400 项，所有目标数均为 144。数据文件没有全局属性，损耗坐标仅为重复的 `UniformVacuumTweezerError` 类名，物理参数仅为对象 repr；没有完整初态与 seed。**数据不能单独恢复每点物理参数，必须结合 Notebook 的循环顺序。** 文件 SHA-256 为 `5bc6959de8778bd063c6343e9c6eb761ce0499d62bb85cefd1cedcfcda0910d9`。

这些记录描述当前固定提交及其中的数据。它可能晚于论文生成图表的版本，不能据记录长度吻合就认定配置已全部对应。读取范围还包括 `errormodels.py`、`aod_timing.py`、`core.py`、`AtomArray.py`、`Algorithm_class.py` 及环境文件。随后已运行作者代码的相关测试、试跑，并完成正式图 4 仿真和归档对照；没有反序列化仓库中的 pickle。

## 6. 可以怎样复用

适合沿用的部分是占据与运动表示、时间/损耗模型、共享初态池的比较入口，以及原图数据的分析入口。需要保留不足样本重采造成的非完全配对。比从零编一个总距离评分，更能回答“本平台到底应该少交接，还是更快搬完”。

此前的[仿真选题筛选](NEW_PAPERS_2026.md#仿真课题筛选)优先推荐 **Fig. 4**，当时未扩展到缺少文件映射的 Fig. 3 或尚未深入核对的 Fig. 5。Fig. 4 现已完成；本轮后续评估另列于 §6.1。Fig. 4 精确参数来自 Notebook 重跑单元：

```python
tweezer_errors = np.logspace(-3.301, -2.301, 20)[::-1]
vac_lifetimes = np.logspace(0.301, 2.301, 20)
# 外层遍历 tweezer_errors，内层遍历 vac_lifetimes。
# 每点 pickup_fail_rate = putdown_fail_rate = tw_err / 2。
# pickup_time = putdown_time = 200e-6 秒。
# accel_time = decel_time = 12.5e-6 秒。
# PhysicalParams(AOD_speed=0.2, spacing=5e-6)，默认 loading_prob=0.6。
```

算法为 `Hungarian()` 和 `BCv2()`，单物种、单轮、`MIDDLE_FILL`；默认中间区域生成规则在此设置下给出 `12×12`。正式预算为 `2×20×20×400 = 320,000` 次算法-shot 评估，不是 320,000 个独立初态，也没有模型训练、预训练搜索或 checkpoint 选择。数据源只允许确认当时存下的记录，不能补出未保存的随机配置。

原图以两个成功率及 `rH/rBC` 为主；Fig. 4d 取寿命索引 8（约 13.90 秒）。原图误差条写作 `ratio/√400`，并非标准二项比值的 95% 区间。后续若增加其他不确定性分析，应另列为补充，保留作者原图口径。物理重排时间只平均成功 shots，CPU 总耗时则另记。

用户选定 Fig. 4 后，已加载作者数据还原图表，并按正式预算完成重新采样，离线重算和新仿真结果分开保存。新仿真支持论文关于两类损耗改变算法选择的主要趋势，**不等于逐点一致或已证明统计等价**；原始 seed、生成提交和数据参数序列化缺项仍保留，不能将全部差异归为随机波动。运行入口、最终数字和限制只在[图 4 对照](../directions/rearrangement/ATOMMOVR_COMPARISON.md)维护，不以硬件复现作为条件。

### 6.1 后续仿真可行性评估（2026-11-06）

本轮复用了 v2 正文、固定作者提交、已完成的 Fig. 4 环境和公开归档，未执行新的采样。当前公开 main 仍指向上述提交，Fig. 3 缺失的两个下界文件没有补齐。以下预算来自 Notebook 与归档记录长度；一次“算法-shot”表示一个算法在一个配置下处理一个初态，跨配置共享初态池，因此不能把总次数当成独立随机初态数。这些任务都不涉及训练、模型 API 或 checkpoint 选择。

| 建议次序 | 面板与研究问题 | 原方法、比较对象和模型 | 正式预算与主要输出 | 可行性判断 |
| --- | --- | --- | --- | --- |
| 1 | **Fig. 5c：双物种构建顺序能否避免堵塞** | 本文 InsideOut 对原文双物种 ParHungarian（代码 `NaiveParHung`）；`20×20` 储备、60% 总装载、无噪声、单轮，zones 目标边长 2、4、6、8、10、12 | `2×6×1000=12,000` 算法-shot；全部正确物种目标填满的成功率随 `N` 变化 | 配置与归档齐全，直接覆盖本文新增方法；优先推荐 |
| 2 | **Fig. 2b：多轮重排能补回多少缺口** | 原文 Hungarian；`50×50` 储备、`36×36` 目标，60% 装载、15 秒寿命，1、2、3 轮组间比较；没有另一个算法基线 | `3×1000=3,000` 算法-shot，最多 6,000 轮规划；最终填充率分布 | 与 Fig. 4 共用算法和损耗模型最多；轮间成像及累计时间的范围需说清 |
| 3 | **Fig. 2a：寿命限制下的可构建规模** | 公开 Notebook 的 BCv2 单算法；默认中央满目标、60% 装载，四种寿命和 11 种储备规模；没有跨算法基线 | `4×11×500=22,000` 算法-shot；成功率曲线、sigmoid 的 50% 阈值 | 配置齐全，但阵列更大、计算更重；10,000 秒寿命的阈值依赖外推 |
| 4 | **Fig. 5d/e：装载率和目标布局怎样影响双物种重排** | InsideOut 对 NaiveParHung；`20×20` 储备、`10×10` 目标，3 种布局、17 个装载率；无损耗、保留交接和加减速时间 | `2×3×17×400=40,800` 算法-shot；成功率及成功条件下物理时间 | 可以开展；建议先完成 5c，再处理初态数量字段与原图选点的区别 |
| 暂缓整图 | **Fig. 3 / Table 1：算法时间与下界的标度** | Hungarian、ParHungarian、BCv2 对 `Z*` 和格点 `Z*`；50% 装载、无噪声、简化计时 | 启发式现存归档为 `3×6×100=1,800` 算法-shot；下界代码每规模 100 shots、两种距离；最终拟合指数 `b` | 可分析现存启发式数据，但下界文件及规模映射不足以支持完整原图对照 |

作者 Notebook 给出的耗时参考分别为 Fig. 5c 约 4.5 小时、2b 约 2 小时、2a 约 9 小时、5d/e 约 12 小时，默认机器为 MacBook Pro M1 / 8GB。**本轮没有测速，这些不是本机承诺，也不能按 shot 数直接换算本机耗时。** 前置工作仅为阅读、下载归档和重新计算已有统计，没有候选搜索或隐藏训练预算。

**推荐 Fig. 5c 的具体条件。** Notebook cell 36（本文 cell 均从 0 编号）给出 `InsideOut()` 与 `NaiveParHung()`、`SEPARATE` 目标，目标原子数依次为 4、16、36、64、100、144。未覆盖的参数沿 `Benchmarking` 默认值：`ZeroNoise()`、单轮、`PhysicalParams()` 的 `AOD_speed=0.1 m/s`、间距 `5 μm`、装载概率 0.6，拾取、放下、加减速额外时间为零。不能套用 5d/e 的详细计时；5c 的主指标本身是成功率。

双物种 60% 装载指**两物种合计的占据概率**。`core.py` 先按 `q=1−√(1−p)` 独立生成两个物种通道，再对双占据随机保留一个，最终每物种边际占据为 `p/2`。默认 `check_sufficient_atoms=True` 的重采只检查总原子数，未保证每种物种分别足够。必须沿用原分母保留失败，不能事后删去某物种不足的样本；共享初态池与调用内重采也不保证全部比较严格配对。

作者 `fig5c_final_260507.nc` 的成功率为：

| 目标原子数 N | 4 | 16 | 36 | 64 | 100 | 144 |
| --- | --- | --- | --- | --- | --- | --- |
| InsideOut（作者归档） | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| NaiveParHung（作者归档） | 1.000 | 0.999 | 0.894 | 0.622 | 0.316 | 0.063 |

这些是已存下的每点 1000 shots，不是本机新仿真；全成功不能解释成算法普遍成功概率严格为 1。原图误差条为 `success/√1000`，不是二项 95% 区间。后续实验可沿用 Fig. 4 的固定环境和逐 shot 保存方式，补齐双物种随机入口（含 Python `random`）的记录；成功判断必须逐物种匹配目标。完成标准应为原预算下两条成功率曲线及作者归档对照，失败全部保留，补充区间另列。原始 seed 和生成图表的确切提交仍未知，不能要求逐点完全相等。

**Fig. 2 的条件与选取规则。** 两面板都使用 `AOD_speed=0.2 m/s`、间距 `5 μm`，pickup/putdown 各 `200 μs`、accel/decel 各 `12.5 μs`；操作错误概率为零，只保留有限寿命损耗。默认不足初态最多重采 100 次。

- **2b（cell 10、14）**：每个允许轮数组从共享初态池重新开始，后续轮在上一轮损耗后的阵列上重新规划，不重新装载，成功则提前结束；三组噪声轨迹不是同一条轨迹截取的三个时刻。作者实现没有轮间成像/决策等待及相应损耗，不能当作包含这些过程的完整多轮时间。返回的 `t_total` 还会逐轮覆盖，只保留最后一轮，不能累加含义使用。原主图是填充率直方图，`bins=np.linspace(85,100,25)`、纵轴对数；`bottom=0.5` 只是绘图偏移。归档三组平均填充率约为 90.55%、97.11%、98.26%，仅为补充摘要，**98.26% 不能称作完整阵列成功率**。正式比较应保留每组完整分布。
- **2a（cell 6、14）**：储备边长为 `[8,16,24,32,40,48,56,64,72,80,88]`，归档实际目标数为 `[36,144,324,576,900,1369,1849,2401,3025,3721,4624]`，横轴不能误用储备位点数。寿命为 `[10,100,1000,10000]` 秒；原图 `start_ind=1` 排除最小规模，预算仍应保存全部 22,000 次。沿原 sigmoid `1/(1+exp(b*(N−a)))` 拟合，`a` 是 50% 阈值，inset 再用 `c*log(a*(x−b))` 拟合。10,000 秒寿命在最大目标 `N=4624` 的归档成功率仍为 0.856，因此其 50% 阈值位于采样范围外，不能作为直接观察到的规模上限。原成功率误差条为 `success/√500`。

**Fig. 5d/e 必须保留的失败与显示规则。** cell 40 目标顺序为 checkerboard、水平 zebra、zones；装载率为 `[.1,.2,.225,.25,.275,.3,.4,.5,.6,.7,.8,.85,.9,.925,.95,.975,1]`。`check_sufficient_atoms=False`，原子不足也占分母。计时为 `AOD_speed=0.2 m/s`、默认间距 `5 μm`，交接和加减速参数同 Fig. 2，但 `ZeroNoise` 不产生随机损耗。

- 作者归档中，InsideOut 三种目标在装载率 0.1、0.2、0.225、0.25、0.275、0.3 的成功次数分别为 `0、1、16、98、230、348 / 400`，从 0.4 起的所测点均为 400/400。因此不能将正文概括成“所有装载率始终成功”；低装载率受到原子数量不足限制。
- `sufficient rate` 存在 §5 所述数组共享、动作后检查的问题。本次归档在各算法/目标上的该字段相同，**不能据此断言归档虚线已经算错，也不能恢复真实初态逐物种数量**。后续若开展该实验，可额外保存动作前数量，作者字段与补充统计分列，不静默替换原图。
- 时间只平均成功 shots，零成功时无定义，应记为 null，不能记为 0。cell 44 从 `start_ind=4`（装载率 0.275）开始画所有时间曲线，zones 的 ParHungarian 另用 `end_ind=-4`，末个显示点为 0.9、11 次成功。0.225 和 0.25 下有些 ParHungarian 记录已有 12–98 次成功，仍不显示，说明图注的“省略 ≤10 次”不是完整显示规则。原切片复图与额外全范围图应分开。原误差条分别为 `success/√400`、`time/√成功次数`，都不宜标成 95% 区间。

**Fig. 3 暂缓的是完整对照。** cell 17 请求的 `fig3_final_260505.nc` 不在公开树，实际有 `fig3_final_260508.nc`；`fig3_zstar_final_260508.npy` 和 `fig3_zstargrid_final_260508.npy` 仍缺失。现存 NetCDF 有三种启发式、储备边长 10、14、18、22、26、30、目标数 49、81、144、225、324、441，每点 100 条，均成功。cell 19 又从较旧 `scaling_250203.pkl` 继承配置，并将 `system_size_range` 用作下界的目标边长、另算更大储备；不能直接假定它与启发式的目标数逐点相同。本轮只用 `pickletools` 静态查看旧文件，未反序列化或采用它替代缺失归档。

启发式 `t=cN^b` 拟合使用 `sigma=t/√100`、默认 `absolute_sigma=False`，下界拟合则使用逐 shot 标准差、`absolute_sigma=True`，下界绘图误差又为均值除以 `√100`。后续需先明确文件、目标规模及不同误差定义的对应；不能把三种启发式跑通或引用旧下界文件就算成 Table 1 完成。Fig. 1、5a/b 与附录 S1–S3 是框架/算法示意，不额外列为独立定量仿真任务。

**本轮实际读取的归档。** 下表均来自[固定提交的 data 目录](https://github.com/bernienlab/atommovr/tree/cca2553985bb9d81b19cae9b83074df4816502f9/data)，公开 URL 是持久来源；本地缓存及简短读取记录在 `tmp/atommovr-feasibility-20261106/`（项目根目录）。五份 NetCDF 的逐 shot `filling fraction == 1` 重算值均与存储的成功率一致。这只是可用性与统计读取，不是新仿真或完整面板复现。各文件均没有全局属性，物理参数仅对象 repr、噪声仅类名，必须结合 Notebook，不能从数据文件补出 seed 或具体参数。

| 作者文件 | 字节数 | SHA-256 |
| --- | ---: | --- |
| `fig2a_final_260505.nc` | 816252 | `cc281b73460fa9fad592c09d0c30ca4732bc973dca18a6b0f7ccdac48464be33` |
| `fig2b_final_260505.nc` | 112396 | `e23fc483beb886f598d159a31ca808ebe55ce580fadf92e1ee8f69cd1493d2b1` |
| `fig3_final_260508.nc` | 34332 | `85b0060319e975f1a3f303b0a8bca6f2710aab1b4051e9bb61809852dcd08e90` |
| `fig5c_final_260507.nc` | 383268 | `2656cb1bfcdb25d12f70b0776383fc4c589fc6b2efcf818a88897fe3f1b09c0b` |
| `fig5de_260513.nc` | 820508 | `1b64799d31b4caf2e30ac34aefb4a614c1e4ac91e1f3c058989f260aa44a8314` |

## 7. 与现有研究怎样连接

- [光镊与重排笔记](NEUTRAL_ATOM_TWEEZERS.md)讲随机装载和完整阵列，本文进一步把损耗来源接到算法选择。单原子存活、平均填充与整阵列成功仍是不同指标。
- [本地 minimax 对照](../directions/rearrangement/MINIMAX_COMPARISON.md)与 [Tetris 对照](../directions/rearrangement/TETRIS_COMPARISON.md)可用来理解分配、调度和时间的区别；它们的已有模型与本文并未自动对齐。
- [方法选择](METHOD_SELECTION.md)可加入“先确定占主导的损耗，再比较分配与调度”的路径。即使之后考虑学习策略，也需要同初态、同运动限制、同损耗和同失败统计的传统基线。

主题 `rearrangement`、`neutral-atom-foundations`、`method-selection` 连接本文与已有实现；原实验指标和论文完成状态保持原记录。
