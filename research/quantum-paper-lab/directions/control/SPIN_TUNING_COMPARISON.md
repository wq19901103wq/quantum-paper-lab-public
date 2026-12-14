# 自旋自动调参：Rabi 拟合、运行计时与论文对照

[论文精读](../../docs/AUTONOMOUS_SPIN_TUNING.md) · [课题筛选](../../docs/AUTONOMOUS_EXPERIMENTS_FEASIBILITY.md)

更新：2026-11-06。复用 *Fully autonomous tuning of a spin qubit* 的公开测量归档和固定作者实现，已完成单个 chevron 共振定位、13 组重复振荡拟合、2 组作者指定的替代拟合，以及全部 13 次归档运行的计时重算。训练和外部模型调用均为零。

**本批离线重算完成，但不能称为论文仿真已复现。** 成功运行计时与作者 Notebook 缓存一致，均值为 **40.20 h**，正式论文报告 **38 h**；两组重复振荡拟合的协方差无法估计，作者缓存也有相同问题。正式 Table 1 与归档的频率、栅压、耗时尚不能逐行对齐，不能只靠数字接近指定对应关系。2026-11-06 补查正式全文附件、补充 S5、作者当前主分支和最新数据版本后，仍未找到可对应 ED5 上排的生成模型、完整参数与原始数组。公开条件不足以完成该图的同条件仿真，`paper_reproduced=false` 保留；本次资料补查没有新增计算或改动原结果。

## 第一批：固定 chevron 示例

![从公开归档能重算哪些自旋调参结果？ 公开振荡数据，先从 chevron 定位共振 → 振荡频率，重复拟合并保留协方差异常。另一路从作者运行归档，保留每次实验的阶段与时间 → 调参耗时，逐次重算，再对照论文和 Notebook。](figures/spin-tuning-comparison.svg)

| 项目 | 本轮约定 |
| --- | --- |
| 论文版本 | Nature Electronics 9, 304–313 (2026)，DOI 10.1038/s41928-025-01562-4 |
| 原文主指标 | 13 次完整调参中的成功/失败、运行时间和各工作点的 Rabi 拟合频率；不报告量子门保真度 |
| 本轮主输出 | 作者 chevron 示例的共振磁场（T）和非零 FFT 峰频率（Hz）；不把 FFT 格点估计当作 Table 1 的拟合值及误差 |
| 数据与模型 | 作者 Ge–Si 空穴双量子点测量数据库；固定 GUID `43c93b19-0000-0000-0000-018bb04dc88b`，沿磁场与脉冲时长的 LIX/LIY 数据，无另造器件模拟 |
| 原方法 | 作者 `PCA(LIX, LIY)` 后逐磁场沿时间轴做 rFFT，去掉直流项，在全部磁场与非零频点上取功率最大位置；保留作者 `sample_rate=N/t[-1]` 频率轴 |
| 对照 | 同一固定提交的 `demonstrations/Rabi chevron analysis.ipynb` 缓存输出；这是原程序一致性对照，没有引入另一种优化算法作为基线 |
| 预算与选取 | 一个预先指定的示例、全部记录，不按结果选样；无训练、无外部模型调用、无新测量。下载与环境准备属于前置成本，不计为实验耗时 |
| 补充分析 | 用实际相邻时间间隔定义 FFT 轴，单列差异；只解释频率约定，不静默替换原结果 |
| 第一批未涵盖 | 重复振荡拟合和运行计时由下文追加批次单列；完整分类/BO 流程未运行，示例 GUID 与正式图的对应尚未确认 |

固定作者提交：[`ea95449327b9e1843d349753211549865055b3e9`](https://github.com/oxquantum-repo/fully-autonomous-tuning/tree/ea95449327b9e1843d349753211549865055b3e9)，主许可 MIT。数据：[Zenodo 17745220](https://zenodo.org/records/17745220)，归档 `FullyAutonomousTuningData.zip`，314,431,765 bytes，MD5 `b6f4305ef279f841d9a7489d0ca702bd`。

## 算法怎样读

LIX 和 LIY 是同一测量的两个读出通道。作者先对它们一起做 PCA，把主要变化投影到一条信号上，再对每个磁场下随脉冲时长变化的曲线做傅里叶变换。去掉直流项后，在整个“磁场 × 频率”矩阵里选择功率最大的格点。它给后续精细振荡测量提供候选磁场；本步骤没有执行正弦拟合、估计衰减时间或计算门保真度。

正式版 Extended Data Fig. 5 说明了 chevron 与逐磁场傅里叶分析，上排是仿真、下排是实测；目前尚未将该图与这个示例 GUID 一一对应。本轮实际沿用的 Notebook 和 `pipelines/spin_physics_stages.py` 的 `determine_candidates` 都按全局最大功率取点，没有另加“频率最小”的筛选。不能把正文中的物理图像擅自补成代码中不存在的步骤。

FFT 横轴依赖采样约定。作者用 `N/t[-1]` 定义采样率，标准均匀采样轴则用相邻点间隔 `dt`，即 `f[k]=k/(N×dt)`。两者是否相同取决于实际起止时刻；只有看到本例时间坐标后才能判断。补充分析保持 PCA、功率矩阵和峰格点不变，只重新标注频率，不把它当作新方法的性能提升。

## 原样重算结果

| 输出 | 作者 Notebook 缓存 | 本地原样重算 | 差值 |
| --- | ---: | ---: | ---: |
| 共振候选磁场 | 86.4222309990149 mT | 86.4222309990149 mT | 0 |
| 非零 FFT 峰频率 | 66.66666666666666 MHz | 66.66666666666666 MHz | 0 |

数据库中的 `run_id=42`，两个电流通道均为 **40 个磁场 × 45 个时间点**，每通道 1,800 个点，均无非有限值。磁场范围约 84.014913–94.446626 mT，步长约 0.267480 mT；时间范围 0–45 ns。选中磁场的零基索引为 9，包含直流项的频率格点索引为 3。表中多位小数用于检查程序一致性，不代表测量精度或磁场估计误差。

![作者数据的 PCA chevron、FFT 功率与选定磁场时间曲线](results/spin-rabi-chevron-20261106/rabi-chevron.png)

左图虚线为选中磁场，中图红色十字为全局峰，右图为该磁场下的 PCA 曲线。图使用实际坐标中心绘制；作者 Notebook 原 `imshow` 的磁场下界用了数组第二个点，本图修正的只是显示范围，数值选择完全沿用原程序。PCA 信号以 pA 表示，中图除以全局最大功率，仅用于显示。

## 补充：采样间隔改变了多少频率标注

实际时间坐标是包含两端的 45 个均匀点，因此 `dt=45/44 ns≈1.022727 ns`；作者 `N/t[-1]` 对应的有效间隔是 1 ns。

| 频率轴约定 | FFT 格点间隔 | 同一峰的频率 |
| --- | ---: | ---: |
| 作者 `f[k]=k/t[-1]` | 22.222222 MHz | 66.666667 MHz |
| 实际间隔 `f[k]=k/(N×dt)` | 21.728395 MHz | 65.185185 MHz |

本例两轴相差因子 `44/45`，同一峰降低 **1.481481 MHz（2.222222%）**。这解释了频率数字的一项小幅系统差异：PCA、FFT 功率、峰格点与共振磁场都未改变。它不是新优化器的收益，也不能解释为保真度变化。FFT 格点间隔约 22 MHz，不能当作拟合误差或置信区间；第一批只做 FFT 分析；下文的振荡拟合使用原始时间坐标，不能用这项 FFT 重标去改动其结果。

## 追加批次：固定拟合与计时规则

计算前已固定以下范围，完成后沿用，不按结果挑选或重新搜索拟合初值。Notebook 的 cell 均从零编号。

| 项目 | 方法和比较范围 |
| --- | --- |
| 原文主指标 | 全流程成功/失败、运行耗时、Rabi 拟合频率及误差；g 因子误差来自峰宽。没有门保真度指标 |
| 物理模型与输入 | Ge–Si 空穴双量子点实测电流、脉冲时长、磁场及归档状态；不是新生成的器件仿真 |
| 重复振荡 | `All qubits found.ipynb` cell 4/7/10/14/21/23/26/31/33/36/45/47/50；每组 5 次分别 PCA，再平均、Gaussian 平滑、调用作者拟合；仅 cell 50 的 sigma=3，其余 1 |
| 替代拟合 | 同 Notebook cell 41/53，分别读取 cell 36/50 关联 chevron，PCA 后沿磁场平均再拟合；与三组后期补测分别列出，不覆盖原失败 |
| 拟合与选取 | 原 `fit_rabi_oscillations` 的固定初值，无 bounds，`curve_fit(maxfev=10000)`；不搜索更好初值，不按接近论文数值挑解 |
| 时间定义 | `Tuning times and locations.ipynb` cell 12 指定 10 次成功、3 次失败，沿 cell 13 的 `get_grouped_times`、`get_total_time` 累加测量和分析时间 |
| 对照身份 | 原程序与同版本 Notebook 缓存的一致性；正式 Table 1 另列。论文无已确认的同条件人工/随机全流程基线；本地未新增替代优化器 |
| 预算 | 使用全部指定记录，无训练、无新测量、无模型服务调用；成功标签继承作者清单，不是本机重新取得 10/13 成功率 |

### 振荡拟合结果

下表单位为 MHz，保留四位小数仅便于检查重算。误差沿作者拟合协方差计算，不是门保真度误差；“有限”只表示协方差元素有限，**不表示拟合质量已经合格**。

| cell | 归档组（目录前缀） | 本地频率 ± 拟合误差 | 说明 |
| ---: | --- | ---: | --- |
| 4 | 20230901 | 25.3877 ± 0.7955 | 重复振荡 |
| 7 | 20230903 | 49.5158 ± 0.4943 | 重复振荡 |
| 10 | 20230905 | 80.4440 ± 1.5105 | 有限协方差，但图中残差明显 |
| 14 | 20230909 | 98.5347 ± 1.6019 | 有 sqrt 警告 |
| 21 | 20231020 | 108.3359 ± 0.8348 | 重复振荡 |
| 23 | 20231029 | 55.6169 ± 0.8921 | 不能据数值接近对应正式表的 56 MHz |
| 26 | 20231031 | 115.3170 ± 3.9605 | 有 sqrt 警告，图中残差明显 |
| 31 | 20231116 | 48.6664 ± 0.4953 | 重复振荡 |
| 33 | 20231124 | 96.8351 ± 1.8362 | 重复振荡 |
| 36 | 20231125 | 0.1153 ± ∞ | 协方差无法估计，不采纳为可信频率 |
| 45 | 20231226 first 补测 | 50.8474 ± 0.4562 | 后期补测 |
| 47 | 20231226 second 补测 | 46.1301 ± 0.2762 | 后期补测，有 sqrt 警告 |
| 50 | 20231227 fourth 补测 | 16.2096 ± ∞ | 协方差无法估计，不采纳为可信频率 |
| 41 | 20231125 chevron 平均 | 114.5260 ± 2.9368 | 作者指定的替代拟合 |
| 53 | fourth 补测 chevron 平均 | 90.4125 ± 0.9657 | 作者指定的替代拟合 |

作者缓存中 cell 36/50 同样给出无限误差；cell 40 的说明明确最后一组重复振荡不能估计频率，因此改用 chevron。替代拟合改变了输入聚合方式，不代表原重复拟合成功，也不能据此推导门保真度。JSON 将非有限值写为 `null`，须同时读 `covariance_finite` 与 `warnings`，不能当成零误差或普通缺值。

多数有限拟合的频率非常接近作者缓存，但不是逐位完全一致。最大有限频率差出现在 cell 26，为 +0.001900 MHz，其误差差为 −0.070656 MHz；cell 14 分别为 +0.000129 MHz、−0.009520 MHz。cell 36 缓存为 0.123557 MHz ± ∞，本地为 0.115334 MHz ± ∞。本地依赖小版本差异或拟合病态可能与差值有关，目前未证明原因；没有为贴近缓存而调参。

![全部指定拟合，含失败与补测](results/spin-summary-20261106-v2/rabi-fits.png)

图中点为作者平滑后信号的归一化值，曲线为原拟合模型；未沿用出版图的纵向平移。完整参数、数组、警告、GUID 与缓存差值见[本批指标](results/spin-summary-20261106-v2/metrics.json)和[拟合数组](results/spin-summary-20261106-v2/fit-arrays.npz)。

### 全部运行的计时

目录名是作者归档标识，不保证等于实际测量日期。以下标签沿用作者清单；小时数是记录中的测量时间与分析时间之和，不是本地重算用时。

| 归档组 | 作者标签 | 重算耗时（h） |
| --- | --- | ---: |
| 20230901 | 成功 | 33.2814 |
| 20230903 | 成功 | 31.9753 |
| 20230905 | 成功 | 22.7917 |
| 20230909 | 成功 | 34.3502 |
| 20231020 | 成功 | 34.6979 |
| 20231029 | 成功 | 34.4693 |
| 20231031 | 成功 | 85.4642 |
| 20231116 | 成功 | 56.5307 |
| 20231124 | 成功 | 30.6832 |
| 20231125 | 成功 | 37.7718 |
| 20230916 | 失败 | 55.9740 |
| 20231021 | 失败 | 94.9204 |
| 20231026 | 失败 | 75.0940 |

| 指标 | 正式论文 | 作者 Notebook 缓存 | 本地重算 |
| --- | ---: | ---: | ---: |
| 成功/总运行 | 10/13 | 清单为 10/13 | 继承该清单，未独立重新判定 |
| 成功均值（h） | 38 | 40.20 | 40.201568 |
| 成功中位（h） | 34 | 34.41 | 34.409735 |
| 成功总体标准差（h） | 本对照未取得 | 17.11 | 17.111109 |
| 成功范围（h） | 22.8–79.2 | — | 22.791672–85.464202 |
| 失败范围（h） | 56.0–94.9 | — | 55.973956–94.920379 |

成功统计与缓存到显示精度一致；失败范围舍入后与正式正文一致。成功均值比正式报告约高 2.20 h，最大值约高 6.26 h，尚未恢复正式版使用的逐次计时选择。失败组的均值 75.329446 h、中位 75.094004 h 和总体标准差 15.900682 h 为补充统计，不冒充正文报告值。

Notebook cell 21 提到旧 arXiv 位置图包含找到量子比特后的额外 PSB 点、后来删除；该说明针对位置图，**不能直接用来解释计时差异**。没有足够材料断定是正式版筛选、计时边界还是归档版本差异。

### 为什么尚不能逐行复现正式 Table 1

以下是正式版 Table 1 的原行序，不按本地结果重排。频率误差来自振荡拟合，g 因子误差来自峰宽；本批未重算 g。

| 正式行 | 时间（h） | Rabi（MHz） | g | V_L（V） | V_M（V） | V_R（V） |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 22.8 | 31 ± 1 | 1.52 ± 0.07 | 1.34 | 0.69 | 0.91 |
| 2 | 24.5 | 97 ± 2 | 0.72 ± 0.05 | 1.34 | 0.81 | 1.02 |
| 3 | 28.5 | 109 ± 1 | 0.70 ± 0.05 | 1.34 | 0.79 | 0.95 |
| 4 | 32.0 | 47 ± 1 | 2.20 ± 0.12 | 1.37 | 0.80 | 1.01 |
| 5 | 33.3 | 51 ± 1 | 2.74 ± 0.22 | 1.36 | 0.69 | 1.04 |
| 6 | 34.4 | 90 ± 1 | 0.73 ± 0.04 | 1.35 | 0.78 | 0.94 |
| 7 | 34.5 | 56 ± 1 | 2.31 ± 0.14 | 1.35 | 0.79 | 0.95 |
| 8 | 37.8 | 115 ± 3 | 0.67 ± 0.08 | 1.32 | 0.77 | 0.89 |
| 9 | 56.5 | 49 ± 1 | 2.12 ± 0.14 | 1.35 | 0.65 | 1.00 |
| 10 | 79.2 | 63 ± 1 | 0.74 ± 0.03 | 1.38 | 0.71 | 1.02 |

本批为每组保存了测量 GUID、数据库 run_id、snapshot 的三个栅压，以及归档状态中的磁场和驱动频率，未仅凭日期或频率配对。例如：

- cell 23 为 **55.6169 MHz**，看似接近正式行 7 的 56 MHz；但 snapshot 栅压为 **1.377950 / 0.710634 / 1.019458 V**，舍入后却对应行 10 的栅压，而行 10 的频率是 63 MHz。该组与第一批 chevron 位于同一归档路径，祖先 Wdscn 状态和数据库栅压一致；实际测量在 2023-11-08，不能把目录 `20231029` 当成测量日。
- cell 10 的栅压舍入后对应行 1，重复拟合却为 80.4440 MHz；cell 33 的栅压舍入后对应行 8，重复拟合却为 96.8351 MHz。栅压粗略相同也不足以确认最终选取的是哪次测量。
- cell 45 的补测得到 50.8474 MHz、栅压接近正式行 5，cell 47 补测得到 46.1301 MHz、栅压接近行 4；这些是候选关联，不能据此自动补齐其余行。cell 41/53 则是整张 chevron 的平均，归档初始磁场不能当作该拟合的单一磁场。

**此前将 55.62 MHz 直接对应正式 56 MHz 的说法撤回。** 当前缺少“正式表行 → 最终测量 GUID、补测选择与计时边界”的明确映射。正式表与作者 Notebook 不是可直接互换的结果来源；本批既不能宣称 Table 1 复现成功，也不能据此断言正式表有错。

## 公开资料能补齐哪些仿真条件

截至 2026-11-06，已沿正式论文的数据与代码声明补查下列材料。目标是确认 ED5 上排的仿真能否原样生成，以及它是否支持全流程指标比较。

| 材料 | 已取得的信息 | 仍不能确定的部分 |
| --- | --- | --- |
| 正式正文、ED5 与 [PMC 全文附件](https://pmc.ncbi.nlm.nih.gov/articles/PMC13035472/) | ED5 明确上排为 simulation、下排为 experimental data；按磁场逐列做频谱分析。附件列表仅列 Supplementary Information（S1–S8、Figs. 1–7），数据和代码声明指向下列归档与仓库 | 未列独立 Source Data，也未找到上排的生成方程、参数集或数组入口 |
| 补充 S5 Stage 4d/4e | chevron 与重复振荡的测量网格、等待时间和重复次数，见下表 | 这些是测量设置，未说明它们就是 ED5 上排的全部仿真设置 |
| 作者仓库的 [branches](https://api.github.com/repos/oxquantum-repo/fully-autonomous-tuning/branches) 与 [releases](https://api.github.com/repos/oxquantum-repo/fully-autonomous-tuning/releases) | 仅返回 main，提交仍为本地固定的 `ea95449327b9e1843d349753211549865055b3e9`；release 列表为空。已搜索 Python、Notebook 源代码单元与说明文件 | Rabi 演示读取实测 GUID；拟合函数、mock 曲线和 OPX 波形模拟均不能确定为 ED5 生成实现 |
| Zenodo [版本列表](https://zenodo.org/api/records/17745220/versions)与[最新版本](https://zenodo.org/api/records/17745220/versions/latest) | 版本列表仅 1 项，latest 仍为 17745220；唯一 ZIP 的大小、MD5 与已下载文件相同 | 没有另一个公开版本补上缺项；正式表到最终测量、补测及计时选择的映射仍未恢复 |
| 已下载 ZIP 的文件目录 | 排除目录和 `__MACOSX` 后有 1,510 个文件，无 `.py` 或 `.ipynb`；包含测量数据库、归档状态、分类模型/训练数据、运行时间与栅压数组、图片 | 文件目录和已读对象中未找到可对应 ED5 的模拟数组及说明；未逐个解析所有归档对象，不能断言其中绝无相关数据 |

正文和补充实际能补齐的是以下**测量配置**，不能将它们直接升级为器件模拟器：

| 项目 | S5 Stage 4d：Rabi chevron | S5 Stage 4e：Rabi oscillations |
| --- | --- | --- |
| 磁场采样 | `n_px_magnet=40`；窗口为前序共振确认峰宽 × `magnetic_field_window_multiplier=2` | 重复同一振荡测量，不给出新的磁场网格 |
| 脉冲时长 | `min_burst_time=0`、`max_burst_time=45e-9 s`、`resolution_burst_time=1e-9 s` | 0–60 ns，标称分辨率 0.5 ns |
| 测量等待 | `dead_burst_time=10e-9 s`；慢轴额外等待 6 s、快轴等待 2.5 s；`lockin_tc=2 s` | `dead_burst_time=10e-9 s`、`lockin_tc=2 s` |
| 重复次数 | 此处未另列重复次数 | `n_repetitions=5` |

这里保留“标称分辨率”的说法：已有固定实测例用 45 个点覆盖 0–45 ns，实际间隔并非恰好 1 ns，见前面的频率轴分析。因此连采样数组也应以原图输入为准，不能只凭参数表重新猜出。

要完成 ED5 上排同条件仿真，仍需明确其**器件响应方程或生成代码、完整参数与采样输入、输出数组到图的对应关系**。具体包括磁场到失谐的映射、驱动设置，以及是否包含弛豫、退相干、噪声和读出映射的约定；这不是断言原图一定含这些项。`data_visualisation/utils.py` 的振荡拟合模型没有被标注为 ED5 生成模型。`qcodes-addons/notebooks/Demo_EDSR_Rabi.ipynb` 的 `simulate_OPX` 模拟并绘制 OPX/QUA 控制波形；`mock_data.py` 与 dummy 流程生成预设曲线，均不足以补上上述对应关系。

**本轮结论：公开资料补齐了分析方法与部分测量条件，没有补齐可直接运行的原图器件仿真。** ED5 图中约 330–360 mT 的示例也不能用本批约 86 mT 实测数据代替。论文的 10/13 成功与小时级耗时来自实际器件运行，未找到可一一对齐的端到端仿真目标；不能用通用 Rabi 模型重跑这些成绩。保留“作者数据离线重算完成、ED5 仿真未完成、正式 Table 1 映射未完成”的结论。本轮没有再做相同拟合或计时，也没有以缺少硬件作为未完成理由。

## 环境、复用范围与运行

下载归档大小及 MD5 均与 Zenodo 元数据一致，第一批只提取 `Data Fully Tuning Paper/GeSiNW_fully_autonomous_tuning.db`，62,541,824 bytes。[数据来源记录](data/spin-tuning-zenodo-17745220/SOURCE.json)保存首批范围、归档位置、CC-BY-4.0 许可和数据库 SHA256；追加归档状态读取范围见下述入口和各次运行文件。QCoDeS 在临时副本上读取，计算前后原数据库哈希相同。

[本地入口](scripts/recompute_spin_rabi.py)执行固定作者 Notebook 的 cell 1–2 原文，PCA 直接从作者 `data_visualisation/utils.py` 导入。只替换 cell 0 的数据库路径与无界面绘图设置，另保存数组和补充图；未调用设备初始化、训练或模型服务。Notebook 的两条 `plt.show()` 在 Agg 后端提示不能弹窗，分析与保存正常，进程退出码为 0。

本地 Python 3.11.15，NumPy 1.23.5、SciPy 1.9.3、Matplotlib 3.6.3、QCoDeS 0.39.0。作者 NumPy 1.23.3 / Matplotlib 3.5.2 为兼容本地 Python 做了小版本适配；QCoDeS 作者未锁版本，本地固定了版本。直接依赖见 [requirements-spin.txt](requirements-spin.txt)，完整依赖见[环境清单](results/spin-rabi-chevron-20261106/environment-freeze.txt)。第一批分析耗时 **4.405 秒**，包含导入、数据库复制/读取、计算和输出；不包含约 314 MB 下载、资料搜索与环境安装，不与论文设备运行的小时数比较。

从研究仓库根目录执行；输出目录必须尚不存在：

```sh
uv venv --python 3.11 directions/control/.venv-spin
uv pip install --python directions/control/.venv-spin/bin/python -r directions/control/requirements-spin.txt
directions/control/.venv-spin/bin/python directions/control/scripts/recompute_spin_rabi.py \
  --author-root directions/control/third_party/fully-autonomous-tuning-ea95449327b9e1843d349753211549865055b3e9 \
  --database directions/control/data/spin-tuning-zenodo-17745220/GeSiNW_fully_autonomous_tuning.db \
  --output directions/control/results/spin-rabi-chevron-rerun
```

追加入口 [recompute_spin_summary.py](scripts/recompute_spin_summary.py)直接调用作者 `PCA`、`fit_rabi_oscillations`、`rabi_oscillations` 与计时函数，按固定 cell 重建调用顺序，没有执行整个 Notebook、设备初始化或 `from_scratch_to_rabi.py`。归档状态用受限读取器和无设备行为的 `Candidate` 容器读取，QCoDeS 只写临时数据库；原库前后哈希一致。

首次追加执行在完成 15 项拟合后，计时读取遇到 `torch._utils._rebuild_tensor_v2` 而退出 1，保留在 [spin-summary-20261106/run.json](results/spin-summary-20261106/run.json)。修正仅作用于计时读取：把无关的 tensor/storage 字段映射为惰性空值，不执行嵌套 torch 反序列化；计时只用 receiver/id/times。第二次输出至独立 v2 目录并成功退出 0，耗时 **5.298 秒**，包含导入、文件哈希、复制、读取、拟合、计时聚合和绘图，不含下载与安装。此次重跑是读取兼容修正，不是拟合寻优，旧结果保持不变。 接入目录时为 v2 `run.json` 补上与指标文件相同的 `scope` 字段，并让入口今后直接输出；未重跑计算，`script_sha256` 仍保留实际执行版本。

复跑追加批次时，先从上述 Zenodo 地址取得相同归档；`--archive` 指向实际 ZIP 路径，输出目录必须尚不存在：

```sh
directions/control/.venv-spin/bin/python directions/control/scripts/recompute_spin_summary.py \
  --author-root directions/control/third_party/fully-autonomous-tuning-ea95449327b9e1843d349753211549865055b3e9 \
  --database directions/control/data/spin-tuning-zenodo-17745220/GeSiNW_fully_autonomous_tuning.db \
  --archive /tmp/FullyAutonomousTuningData.zip \
  --output directions/control/results/spin-summary-rerun
```

## 文件与结论范围

- 追加批次：[指标与逐次记录](results/spin-summary-20261106-v2/metrics.json)、[拟合参数与 GUID](results/spin-summary-20261106-v2/fits.json)、[数组](results/spin-summary-20261106-v2/fit-arrays.npz)、[运行记录](results/spin-summary-20261106-v2/run.json)、PDF 图（公开版仅附 PNG）。
- 第一批：[指标](results/spin-rabi-chevron-20261106/metrics.json)、[运行记录](results/spin-rabi-chevron-20261106/run.json)、作者输出（公开版未附）、[数组](results/spin-rabi-chevron-20261106/arrays.npz)、PDF 图（公开版仅附 PNG）。
- 原文：[正式版及 Table 1](https://www.nature.com/articles/s41928-025-01562-4)、[作者实验室正式 PDF](https://zumbuhllab.unibas.ch/fileadmin/user_upload/zumbuhllab/Publications/2024/SchuffCarballido_NatureElectronics_AutonomousTuning.pdf)、[补充材料 S4/S5](https://zumbuhllab.unibas.ch/fileadmin/user_upload/zumbuhllab/Publications/2024/SchuffCarballido_NatureElectronics_AutonomousTuning_SUPP.pdf)。
- 正式全文附件：[PMC13035472](https://pmc.ncbi.nlm.nih.gov/articles/PMC13035472/)、[其补充 PDF 入口](https://pmc.ncbi.nlm.nih.gov/articles/instance/13035472/bin/41928_2025_1562_MOESM1_ESM.pdf)。本轮读取全文 HTML 与附件列表，补充内容沿用已有作者实验室 PDF；版本查询入口见上表。
- 固定源码：[拟合 Notebook](https://github.com/oxquantum-repo/fully-autonomous-tuning/blob/ea95449327b9e1843d349753211549865055b3e9/data_visualisation/All%20qubits%20found.ipynb)、[计时 Notebook](https://github.com/oxquantum-repo/fully-autonomous-tuning/blob/ea95449327b9e1843d349753211549865055b3e9/data_visualisation/Tuning%20times%20and%20locations.ipynb)。

已完成的是指定作者数据的离线分析及与正式论文的差异对照。它支持“原分析大部分可重算、病态拟合会返回不可信频率、正式结果选取与归档仍有未恢复差异”，不支持新策略性能或门保真度结论。

本次公开资料补查已完成，原图仿真条件仍不足，未启动替代模型计算。上述判断限于表中列明的正文、补充、当前代码和数据版本；不声称作者从未提供过相关资料。后续只有取得能对应原图的生成条件，才能继续该图的同条件对照；现有离线结果与失败记录保持原样。
