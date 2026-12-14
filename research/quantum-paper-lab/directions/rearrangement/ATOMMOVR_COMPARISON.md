# atommovr 图 4：损耗条件下的原子重排

**图 4 的作者归档重算、原预算新仿真及对照已完成（2026-11-06）。** 新仿真复现了主要趋势：寿命损耗占主导时 Balance & Compact 更有利，交接损耗占主导时 Hungarian 更有利。两算法逐点成功率相对作者归档的平均绝对差分别为 2.23、2.35 个百分点，最大差分别为 9.5、10.0 个百分点，不能称为逐点一致或统计等价。

本报告记录 11 月 6 日完成的图 4。原图随机种子、数据生成时的代码和依赖版本未知，这里按公开 Notebook 设置与固定作者实现比较。12 月 10 日另行完成了图 2a 的寿命与目标规模、图 2b 的多轮重排、图 5c 的双物种重排，以及图 5d、5e 的装载率与布局比较。图 3 与表 1 也已重跑。公开下界代码的目标数大于绘图横轴，发表批次缺少可确认规模的逐次数据。[图 3 与表 1 对照](ATOMMOVR_FIG3_COMPARISON.md) · [图 5d、5e 成功率和搬运时间](ATOMMOVR_FIG5DE_COMPARISON.md) · [图 2a 成功率与阈值](ATOMMOVR_FIG2A_COMPARISON.md) · [图 2b 填充率分布](ATOMMOVR_FIG2B_COMPARISON.md) · [图 5c 成功次数与曲线](ATOMMOVR_FIG5C_COMPARISON.md)

[论文阅读](../../docs/ATOMMOVR_REARRANGEMENT.md) · [运行脚本](scripts/run_atommovr_fig4.py) · [来源与许可](THIRD_PARTY.md#atommovr-图-4)

## 原条件与执行范围

![为什么两类损耗下会选不同算法？ 寿命损耗占主导，搬运期间持续损失原子 → Balance & Compact，图 4 条件下完整阵列成功率更有利。另一路从交接损耗占主导，每次拾取与释放都有代价 → Hungarian，图 4 条件下完整阵列成功率更有利。](figures/atommovr-comparison.svg)

| 项目 | 本次采用的原图设置 |
| --- | --- |
| 来源 | arXiv:2508.02670v2；Quantum 10,2177；作者代码 cca2553985bb9d81b19cae9b83074df4816502f9 |
| 物理模型 | 单物种、16×16 储备阵列、中心 12×12 目标、Bernoulli(0.6) 装载；不足 144 原子时按作者默认最多重采 100 次 |
| 方法与原文对照 | 作者 Hungarian() 与 BCv2()，二者均为原图方法；没有新增本地基线或学习策略 |
| 主指标 | 全部 144 目标位点占据的成功率，以及 rH/rBC；允许目标外剩余原子，do_ejection=False |
| 损耗网格 | tweezer_errors=logspace(-3.301,-2.301,20)[::-1]；vac_lifetimes=logspace(.301,2.301,20)，外层交接损耗、内层寿命 |
| 转移与运动 | pickup/putdown 失败概率各 tw_err/2，耗时各 200 μs；加减速各 12.5 μs；AOD_speed=.2 m/s、spacing=5 μm |
| 预算 | 每算法每参数点 400 shots，单轮；2×20×20×400=320,000 次算法评估，无训练和 checkpoint 选择 |
| 统计规则 | 全部 shots 计入成功率；物理时间只平均成功样本；共用初态池，但不足后的重采不保证配对 |
| 绘图 | 比值等高线 Gaussian σ=1；图 4d 寿命索引 8，约 13.90 s；原误差条为 ratio/√400，不称 95% 区间 |

原始数据：`data/fig4_final_260505.nc`，SHA256 `5bc6959de8778bd063c6343e9c6eb761ce0499d62bb85cefd1cedcfcda0910d9`。轴顺序依据同提交的 `paper_figures.ipynb`，数据自身没有完整物理参数。作者重跑示例的 2 shots 只用于演示，本次正式预算恢复为 400。

## 复用与差异

直接调用作者的物理模型、算法和 `_run_benchmark_round`；外层按参数点分任务以保存中间结果。新仿真显式固定并保存初态池和随机流，原作者的 seed 与数据生成提交未知，因此比较统计趋势与成功率曲面，不要求逐点完全相同。环境和实际耗时写入运行目录；作者所写约 7 小时不当作本机测量。

作者数据重算与新仿真分开保存。前置资料搜索已在[阅读笔记](../../docs/ATOMMOVR_REARRANGEMENT.md)和[筛选说明](../../docs/NEW_PAPERS_2026.md#仿真课题筛选)记录；没有模型预训练或参数搜索成本。固定源码副本及逐文件哈希见 `third_party/atommovr/SOURCE.json`，算法文件未修改。

## 作者归档重算

输出在 [atommovr-fig4-author-20261106](results/atommovr-fig4-author-20261106/metrics.json)。由两算法 × 400 参数点 × 400 次的逐样本填充率重新计算 `mean(filling_fraction == 1)`，与文件保存的全部成功率逐点一致；每次目标数均为 144。这是作者数据的离线重算，没有增加仿真样本。

归档的网格最大/最小成功率分别为 Hungarian 0.0025–0.9025、Balance & Compact 0.0475–0.8625。按点估计，Hungarian 在 188 点较高，Balance & Compact 在 208 点较高，4 点相同；这只是曲面描述，不能把所有差异都称为显著优势，也不能把 400 个共享初态池的网格点当作 400 次独立重复实验。

![作者归档数据重画的图 4](results/atommovr-fig4-author-20261106/figure4.png)

矢量 PDF（公开版仅附 PNG） 保留四面板；颜色、字号和布局作本地展示，数据、轴、切片、平滑宽度与原误差条公式保持原口径。NetCDF 缺少具体损耗坐标和完整物理参数，横纵轴根据同提交 Notebook 循环恢复；尚未确认生成数据时的实际提交和依赖版本。

## 新仿真与最终对照

正式运行完成 **400 参数点 × 2 算法 × 400 shots = 320,000 次算法评估**，没有沿用试跑样本或缩短预算。2026-11-06 12:34–13:55（北京时间）运行，6 个进程的本次墙钟耗时为 **4904.93 秒（81.75 分钟）**；这个时间包含仿真及输出，不能与原子的物理重排时间混用。程序退出码为 0。

两边主指标均为完整 144 个目标位点的成功率，下面以百分数显示。每格分别以本组全部 400 shots 为分母，不剔除失败样本。

| 损耗角点 | Hungarian 作者归档 | Hungarian 新仿真 | Balance & Compact 作者归档 | Balance & Compact 新仿真 |
| --- | ---: | ---: | ---: | ---: |
| 交接约 0.5%，寿命约 2 s | 0.50% | 0.75% | 4.75% | 6.00% |
| 交接约 0.5%，寿命约 200 s | 52.75% | 44.75% | 22.50% | 21.00% |
| 交接约 0.05%，寿命约 2 s | 0.50% | 0.75% | 20.75% | 22.25% |
| 交接约 0.05%，寿命约 200 s | 88.50% | 89.75% | 85.75% | 83.00% |

新仿真全网格成功率范围为 Hungarian 0.0025–0.9050、Balance & Compact 0.0525–0.8525。点估计中，Hungarian 在 190 点较高，Balance & Compact 在 210 点较高，没有相同点。新旧两组都非平局的 396 点中，371 点的算法优劣方向一致、25 点相反；另外 4 点在作者归档中是平局。这个计数描述曲面，没有进行全网格显著性检验。

![新采样的图 4](results/atommovr-fig4-20261106/figure4.png)

新图矢量 PDF（公开版仅附 PNG） · [新仿真指标](results/atommovr-fig4-20261106/metrics.json)

以下是补充的曲面差异统计，定义为“新仿真减作者归档”，不替代原成功率和比值指标，也没有事后设定通过阈值。

| 补充描述 | Hungarian | Balance & Compact |
| --- | ---: | ---: |
| 平均有符号差（百分点） | −0.041 | +0.238 |
| 平均绝对差（百分点） | 2.229 | 2.354 |
| 均方根差（百分点） | 2.952 | 2.964 |
| 最大绝对差（百分点） | 9.5 | 10.0 |
| 曲面相关系数 | 0.9942 | 0.9902 |

![新仿真与作者归档之差及图 4d 切片](results/atommovr-fig4-20261106/comparison/comparison.png)

对照矢量 PDF（公开版仅附 PNG） · [完整对照数值](results/atommovr-fig4-20261106/comparison/comparison.json)

图 4d 的寿命约 13.90 秒切片也保留了随交接损耗增大、Hungarian 相对更有利的趋势：低交接端 rH/rBC 为作者 0.661、新仿真 0.699；高交接端为作者 1.181、新仿真 1.623。切片并不逐点吻合或严格单调，临界交叉位置不能据此当作精确值。图中继续使用作者的 ratio/√400 误差条；它不是 95% 置信区间，不能用两条误差条是否重叠来判定复现成功。

这些结果支持论文关于两类损耗影响方法选择的结论，但不足以证明两批曲面统计等价。新采样随机性、共享初态池的具体组成及不足后的重采会造成差异；原始生成版本和依赖又没有确定，当前记录无法把各因素的贡献分开。因此不把全部差距都归因于随机种子，也不从少数点差异认定作者方法错误。

## `sufficient_rate` 的解释限制

固定源码的 `benchmarking.py`（公开版未附） 在动作完成后才对 `initial_config` 计算 sufficient 标记（第 858–871 行）。但该变量与 `AtomArray.matrix` 共享存储：初始化使用 reshape 视图，重采时又直接赋为同一数组。`AtomArray.py`（公开版未附） 的动作与多占据处理会先原地修改它，随后真空损耗通过 `core.py:atom_loss`（公开版未附） 返回新数组。因而标记所读数组不是不可变的初态快照，也不一定是最终阵列。

新仿真 800 个算法×参数单元中，32 个 `sufficient_rate=0.9975`，其余为 1；按返回比例还原共 32 个 false 标记。作者归档有 41 个单元低于 1，对应 46 个 false 标记。**不能将这些数直接叫作“重采 100 次仍未够原子”的次数。** 没有保存逐次重采计数和动作前数量，无法为每个标记追溯原因；归档生成版本也未知。

这个返回字段没有参与最终 `success_flag` 判断，也没有用于筛选本次指标，成功率仍是全部 400 次中完整填充的比例，且与逐次填充率等于 1 的比例一致。本次保留作者行为和原数值，只纠正文档解释；不据此删样、调整分母或将字段改为 1。

## 记录与运行方式

正式输出为 [atommovr-fig4-20261106/run.json](results/atommovr-fig4-20261106/run.json)，每点结果独立写入 `points/NNN.json`，完整 400 点已生成全图与汇总。每算法每点的填充率、未填目标数、最终原子数和目标数均保留 400 项；目标数全为 144，未填目标数与填充率一致。试跑 `atommovr-fig4-pilot-20261106` 使用 5 个点、每算法 8 次，仅用于确认接口和保存逻辑，不参与最终对照。

主种子为 `20261106`：`SeedSequence([master,0])` 生成初态池，`[master,1,point]` 控制不足初态的重采，`[master,2,point]` 控制损耗。同一参数点按作者次序调用 Hungarian、Balance & Compact，共用该点损耗模型的连续随机流；不同参数点使用独立流。初态池有 400 个阵列，其中 41 个初始数量不足、在各算法/参数调用时按作者行为重采；池文件 SHA256 为 `67e06345de0bbe2a23e1383421d969d18940a239c9afe2648ae4f32d9a433ce5`。

以下从研究仓库根目录执行。作者 NetCDF 原件目前位于外层工作区缓存，下载来源与哈希见上文；第二条命令恢复同目录的已完成参数点，不重复计算。若更改代码或配置，需使用新的输出目录。

```sh
directions/rearrangement/.venv-atommovr/bin/python directions/rearrangement/scripts/run_atommovr_fig4.py author-data --source ../../tmp/simulation-screening-20261106/atommovr/data/fig4_final_260505.nc --output directions/rearrangement/results/atommovr-fig4-author-NEW
directions/rearrangement/.venv-atommovr/bin/python directions/rearrangement/scripts/run_atommovr_fig4.py simulate --shots 400 --workers 6 --seed 20261106 --output directions/rearrangement/results/atommovr-fig4-20261106
directions/rearrangement/.venv-atommovr/bin/python directions/rearrangement/scripts/compare_atommovr_fig4.py --author directions/rearrangement/results/atommovr-fig4-author-20261106 --fresh directions/rearrangement/results/atommovr-fig4-20261106 --output directions/rearrangement/results/atommovr-fig4-20261106/comparison-NEW
```

Python 3.11.15，6 个进程，各数值库单线程。环境锁在 [requirements-atommovr.lock.txt](requirements-atommovr.lock.txt)，每次运行另存实际版本。当前脚本 SHA256 为 `cf6d7814ba973bd1b4000af8a89f32f102aee7225fa6d3d94dc382413341bb0e`。

已运行的相关测试合计 **623 passed、2 xfailed**：算法、核心工具、benchmark 与计时 514 passed / 2 xfailed；损耗模型、集成与本地适配对照 109 passed。两项 xfail 来自作者预先标注的 move 与 AOD 指令一致性检测缺项，不是本地新失败。本地测试强制包含不足初态重采，对比直接 `Benchmarking.run` 与拆分调用的七项输出，并确认输入池不变和固定种子可重复。零成功时，成功条件下的时间无定义，在 JSON 中保存为 null，不填成 0。
