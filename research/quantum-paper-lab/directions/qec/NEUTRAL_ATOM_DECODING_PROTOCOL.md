# 中性原子公开解码模型重算约定

日期：2026-11-01，运行前固定。目标是用作者公开权重重算四轮表面码存储的六组解码结果，与归档输出和正式论文分列。不开新训练，不用本地小网络替换作者模型。

现已完成的运行、结果和限制见[对照报告](NEUTRAL_ATOM_DECODING_COMPARISON.md)；下文保留运行前的选择规则。

2026-11-01 补充：本项目只做软件与仿真复现，不以硬件搭建、重新采集实验或真实反馈为完成条件。已从保存的 NPZ 执行原 cells 16/19/21/23，重绘 Fig. 2d 对应归档结果；图例 Bare ML / ML w loss 分别对应 Hybridbare / Hybrid，d=3 图值沿 cell 21 逐象限换算后平均。此补充不改变原六方法、阈值、样本选择或训练预算；图值与下文历史打印表分别报告。

## 来源与比较条件

![如何按作者设置重算解码曲线？ 固定归档版本，保留码距、基、象限和四轮输入 → 逐权重推理，按约定使用全部 checkpoint → 按原规则合并，对照 MLE、神经集成与混合方法 → 重绘作者图表，区分逐象限换算与汇总统计。](figures/neutral-atom-decoding-protocol.svg)

- 正式论文：Bluvstein 等，Nature 649, 39–46 (2026)，[DOI 10.1038/s41586-025-09848-5](https://doi.org/10.1038/s41586-025-09848-5)，Methods / Decoding 与 Fig. 2。
- 作者数据、代码与权重：Bluvstein、Geim，[Zenodo 15685795](https://doi.org/10.5281/zenodo.15685795)，2025-06-24 发布，2025-06-25 更新，CC-BY 4.0。`Zenodo.zip` 996799635 bytes，MD5 `4c45c542b63a9bbcda7f2fbd85577eb8`。
- 物理任务：真实中性原子表面码 X/Z 存储，d=5 两组、d=3 四象限各 X/Z，共十种配置；每个 shot 四轮。保留全部归档样本，不后选择、不重新划分。
- 复用 `MemorySimulator` 计算 detector、`Preprocess` 编码输入、`DenseDecoder` 加载每配置全部十个 checkpoint。CPU eval；几何平均集成。`bare` 将测量值 2 映射为 0，沿用同组权重，与 Notebook 一致。
- 神经方法重新推理；传统 MLE（most-likely error）和 bare MLE 从 NPZ 的预测与 gaps 重算。混合权重 NN=1、MLE=0.4。**这不等于重新运行 MLE 求解器。**
- 模型、数据和阈值沿用作者选择；不看测试结果再挑 checkpoint、改阈值或调混合权重。保留失败与各基底/象限结果。

## 主指标与聚合

主指标 LEPR，概率/轮；展示乘 100 为 %/轮。对完整四轮实验错误概率 p，`epsilon=(1-(1-2*p)**0.25)/2`。

沿用 Notebook cells 15/18（从 0 计数）的 `<0.5` 成功条件，等于 0.5 的点计错，并记录其数量。集成及混合保留原几何运算，不自行改算术平均或重新归一化。

表格按 cells 16/19：等权平均 X/Z；d=3 再等权平均四象限，然后换算 LEPR。各组标准误为 `std(correct)/sqrt(n)`，独立组误差平方相加、按平均权重缩放，再用导数传播到 LEPR。沿用作者统计方法，不改称 Wilson 95% 区间；d=3 象限可能共享实验条件，独立误差传播不额外证明跨象限独立性。

码距抑制比另按 cell 21：先将各 d=3 象限 X/Z 平均错误换算 LEPR，再平均象限，除以 d=5。它与表格先平均后非线性变换的顺序不同。时间记录本机 CPU 包装流程，包含加载、预处理、推理和保存等开销，并非纯前向耗时；不与 A100 批量吞吐作速度排名。

## 固定的比较表

单位均为 %/轮。下表是运行前摘录的归档已存输出；本地重算结果另见[对照报告](NEUTRAL_ATOM_DECODING_COMPARISON.md)。

| 方法 | 归档 d=5 | 归档 d=3 | 正式版 d=5 | 正式版 d=3 |
| --- | ---: | ---: | ---: | ---: |
| loss-aware MLE | 1.0790 | 1.8232 | 此处未摘录精确值 | 此处未摘录精确值 |
| ML 集成 | 0.7041 | 1.3317 | 0.71(4) | 1.33(4) |
| Hybrid | 0.6228 | 1.3346 | 0.62(3) | 1.33(4) |
| bare MLE | 2.1042 | 2.6080 | 此处未摘录精确值 | 此处未摘录精确值 |
| bare ML | 1.7074 | 2.5198 | 此处未摘录精确值 | 此处未摘录精确值 |
| bare Hybrid | 1.6147 | 2.4314 | 此处未摘录精确值 | 此处未摘录精确值 |

归档表保留四位小数；本地重算是否落入该四舍五入区间用来判断表格重算是否一致，不以调整代码“追平”数值。正式论文的 2.14(13) 是 d=3/d=5 比值，不是 NN/MLE 的改进倍数。

## 预算与范围

原文每模型 2 亿模拟训练 shots、2000 万验证 shots，十配置各十模型；实验微调 d=5 每基底约 37000 shots、d=3 每基底/象限约 2500 shots。这里继承公开权重的训练成本，不重新支付训练预算，也不声称重建了训练过程。最终测试文件的真实样本数在运行记录列出。

优先完成一个 d=5 X 配置的试运行，确认内存和用时后执行全部配置。若采用 `inference_mode` 或分批前向，只改变资源使用；保留对原整批前向的预测差值与分类一致性比较。实际版本和适配写入运行记录。

已知差异：归档 ReLU+Dropout/AdamW，与正式版 GELU/Adam 及调度指标不同。无法从这次推理确认训练/验证/测试来源完全独立，也不测试长轮数、大码距、噪声迁移或硬件实时反馈。完整论文复现仍为 false。

## Extended Data Fig. 8a 仿真约定（2026-11-01，采样前）

目标：重新生成噪声样本，对照 [正式版 ED Fig. 8a](https://www.nature.com/articles/s41586-025-09848-5/figures/14) 的 LEPR(d)/LEPR(d+2) 随轮数变化。原文为旋转 CSS 表面码、|0L⟩、d=3/5/7/9、1–20 轮、p=0.006，解码器为 PyMatching；没有神经训练或待拟合参数。原文观察从四轮增加轮数时抑制比最多变化约 17%。不将这一仿真当成神经解码优于 MLE 的比较。

复用 Stim 1.16.0 的无噪声 `surface_code:rotated_memory_z` 电路和 PyMatching 2.4.0，单独插入论文描述的噪声：所有 reset 后及 measurement 前为 DEPOLARIZE1(p)，每个 CNOT 后为 DEPOLARIZE2(p)，中间轮辅助比特 reset 时数据比特为 DEPOLARIZE1(p)。H 为理想门，不加入论文未写的 H 噪声、丢失或其他 idle 噪声。单比特 depolarizing 的读出翻转概率为 2p/3，不能用 Stim 的测量翻转参数 p 替代。

门顺序对照 ref. 131 的 [Fig. S11](https://arxiv.org/html/2207.06431v1)：四层邻接顺序在图坐标中为 X: NW/NE/SW/SE、Z: NW/SW/NE/SE；将坐标旋转 180° 后与 Stim 的 X: SE/SW/NE/NW、Z: SE/NE/SW/NW 一致。仅复用 CSS 邻接顺序，不导入 Google 的 CZ 编译门噪声或 echo。时间边界采用初始 data/ancilla 同时 reset、最后 ancilla 与 data 直接测量，因此数据 idle 通道有 n−1 次；这与 ref. 131 最后一轮用最终测量替代 reset 的图示一致，但 ED8a 原始电路未公开确认，保留为本地边界约定。匹配图来自 Stim 分解的 detector error model，使用普通 MWPM，不开启相关匹配。

原文未取得逐点 shots、seed、版本及原始数值；本地预先固定：每点 200,000 shots，n=1/4/20 每点 1,000,000 shots，总计 25,600,000；全部点保留，不择优。以 10,000 shots 分批，单进程 CPU；seed=20261101+1000d+n。先另用 seed=20261100 做 d=3/9、n=1/4/20 各 2,000 shots 的测速，pilot 不合入正式统计，且不据其结果改参数或预算。

每点保存整数逻辑错误数、未解码错误数、shots、seed、电路文本与哈希、耗时。主指标 ε=(1−(1−2P_L)^(1/n))/2，抑制比按相同轮数的独立码距样本相除；附带二项 Wilson 95% 区间换算后的 LEPR 区间。比值和相对四轮变化用独立误差传播的标准误/近似 95% 区间，只作本地 Monte Carlo 不确定性，不冒充原图误差定义。逐点与四轮比较共享参考样本，报告逐点区间，不称为全曲线同时区间。原图无原始数值时只能比较图形趋势与报告的变化幅度，不能称逐点完全一致。

## 取得归档与复跑

### Fig. 2e 补充运行约定（2026-11-01，执行前）

直接复用 `neutral-atom-decoding-20261101-r2` 的逐记录输出，不新增推理、训练或样本。按原 cells 15/18 的顺序拼接：d=5 为 X、Z；d=3 为 X 的 ll/lr/ul/ur，再接 Z 的四象限。执行原 cells 3/25/26/27，固定 RNG seed=10、1001 个横坐标点；方法为 MLE、ML、Hybrid、MLEbare、Hybridbare，图例仍画其中四条。

主指标仍是四轮错误概率换算的 LEPR，横轴为累计子集的平均丢失测量时隙比例（分母 d=5 为 121，d=3 为 41）。原代码把分数 `>0.5` 计错，与打印表的 `>=0.5` 不同；合并记录后按丢失数量排序，不再按配置等权。原切片不含截止位置，因此最后一点保留 N−1 条。全部沿用并在结果中记录，不为追平 Fig. 2d 改动。

原区间调用 `proportion_confint(alpha=0.6827/2, method='beta')`，名义覆盖率为 65.865%，不能称为 68.27% 或 95%。cell 27 的 d=3 MLE 阴影误引用 d=5 区间；先保存原图，再另存只改这一引用的图。曲线点值完全不变，两图明确区分；未知作者 NumPy 版本会影响相同丢失数记录的排序细节。

下载入口为 `https://zenodo.org/api/records/15685795/files/Zenodo.zip/content`。先把 ZIP 保存到自己的下载位置；归档约 1 GB，展开约 1.1 GB。本次完整项目缓存位置是 `../../tmp/deep-reading/neutral-atom-decoding/Zenodo.zip`（相对研究仓库），不属于公开源码。

以下命令在研究仓库根目录执行。准备脚本先核对固定 ZIP 的 MD5，只展开源文件、数据、权重及主 Notebook，并生成输入文件清单；不导入归档中的字节码。依赖安装使用 [requirements.lock](requirements.lock)，Python 3.11 / macOS ARM；其他平台需另行记录环境。

```sh
directions/qec/.venv/bin/python directions/qec/scripts/prepare_neutral_atom_archive.py ../../tmp/deep-reading/neutral-atom-decoding/Zenodo.zip
directions/qec/.venv/bin/python directions/qec/scripts/neutral_atom_decode.py --only d5-X --output directions/qec/results/local-author-smoke/metrics.json
python3 scripts/run_experiment.py qec-neutral-atom-decoding --output directions/qec/results/local-author-decoding --timeout 1800
```

`--output` 应使用新目录，避免覆盖历史结果。原始归档和展开目录均被忽略跟踪；源码/数据/权重清单保存在 [references/zenodo-15685795-sha256.json](references/zenodo-15685795-sha256.json)。结果目录保存逐配置 JSON、逐 shot NPZ、原主指标及运行环境，后续 agent 可以从这些文件重新聚合，不必重跑推理。


### ED8a 直接运行入口

使用本方向现有 `.venv`，在 `directions/qec` 执行；`--output` 接收尚不存在的目录，不通过统一 runner：

```sh
MPLCONFIGDIR=/private/tmp/qec-matplotlib .venv/bin/python scripts/neutral_atom_rounds.py \
  --mode full --output results/local-neutral-atom-rounds
```

已有正式输出在 `results/neutral-atom-rounds-20261101/`，阅读与再分析不需要重采样。保存 80 个电路、整数计数、指标、图和运行信息；没有保存原始逐 shot 输入，样本哈希不能还原输入。运行后的发现见[对照报告](NEUTRAL_ATOM_DECODING_COMPARISON.md)，不反改上面的采样前设定。

### ED8a 运行后读图对照（2026-11-01）

本节是运行后分析，不修改前述采样前设定。Methods 的“a roughly 17% decrease in r from 4 rounds to 20”对应 `1−r(20)/r(4)`；正值是抑制比下降，不能称为改善，也不能将该百分比施加给每条曲线。相对变化之外，同时对照四轮、二十轮的绝对比值，避免遗漏形状和水平偏差。

原图端点仅作人工读图，来源、容差与坐标记录在 [figure-readings.json](references/neutral-atom-ed8a-figure-readings.json)。读图范围不代表作者采样误差；本地逐点近似 95% 区间仅表示 Monte Carlo 波动，两者分别展示。脚本 [compare_neutral_atom_rounds.py](scripts/compare_neutral_atom_rounds.py)只读现有结果，产物在 [paper-comparison/](results/neutral-atom-rounds-20261101/paper-comparison/comparison.json)，没有新增采样、拟合或挑点；完整结论与重算命令见[对照报告](NEUTRAL_ATOM_DECODING_COMPARISON.md)。

### ED8a 运行后中间量诊断

本节记录运行后的排查范围，不改写采样前设定，也不把后续构图敏感性分析称为事先约定的论文对照。复用正式计数和电路；因原运行未存逐 shot 输入，另取 d=3/5、n=1/4/20 六点各 50,000 次有噪声及各 256 次无噪声样本。两种匹配图共享同一批测量、detector 和 observable，保留全部结果，不按接近原图的程度选择解码器。正式实现仍使用分解 DEM、普通 MWPM，噪声、门序与时间边界不变。

针对已观察到的检测事件频率偏离，又单独追加一次固定种子的 200,000 次采样，不解码；不合并进上述解码比较或正式结果。本轮共新增 500,000 次有噪声和 1,536 次无噪声样本。种子、逐 shot 解码输入、频率计数及匹配图分析在 [intermediates/](results/neutral-atom-rounds-20261101/intermediates/)，具体发现、限制与重算命令见[中间量排查](NEUTRAL_ATOM_DECODING_COMPARISON.md#ed8a-中间量排查)。
