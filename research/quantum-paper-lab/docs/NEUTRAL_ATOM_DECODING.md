# 中性原子神经解码的适用条件

[文档导航](README.md) · [知识库](KNOWLEDGE_BASE.md) · [AlphaQubit 精读](NEURAL_DECODING_ALPHAQUBIT.md) · [Agent 阅读入口](AGENT_GUIDE.md)

中性原子已有神经解码的实验结果。Bluvstein 等人在四轮表面码存储实验中，把原子丢失信息、神经网络集成和传统解码结合，得到 d=5 的每轮逻辑错误率 **0.62(3)%**。这个结果支持在匹配装置的数据上使用神经解码，但不能把它解释成“换一个网络就能改善任意中性原子实验”。关键是保留丢失信息、使用相同测试数据与强基线，并计入模拟预训练、实验微调和集成的成本。[S1，Fig. 2、Methods / Decoding]

架构实验解读整理于 2026-11-01，引用拓展更新于 2026-12-07。重点阅读正式版 Fig. 2、相关正文与 Methods，以及作者归档的分析 Notebook、网络和数据预处理源码。已完成归档全部 100 个模型的推理，并用原 Notebook 汇总重算结果，详见[作者归档对照报告](../directions/qec/NEUTRAL_ATOM_DECODING_COMPARISON.md)。本页研究表面码存储解码，Fig. 6 的深层逻辑簇态 CNN 是另一个任务。

Fig. 2d 对应的归档图已从保存的逐记录结果重画（公开版未附），原文基线与混合方法的数值逐项列在对照报告。特别注意，作者图例 Bare ML / ML w loss 对应 Hybridbare / Hybrid；d=3 图值与打印表的非线性聚合顺序不同。用户要求仅做软件与仿真，剩余工作按训练、求解器和原文数值仿真分别记录，不把硬件复建作为条件。

Fig. 2e 的丢失曲线（公开版未附）也由相同预测重画；作者阴影引用问题与原样图在对照报告中保留。另有 ED8a 轮数仿真（公开版未附），和作者实验数据离线重算分别报告。后续原图端点对照（公开版未附）直接复用已有样本；读图范围不是作者统计区间，原文百分比指抑制比下降。是否重现、差距和原因均回到[主报告](../directions/qec/NEUTRAL_ATOM_DECODING_COMPARISON.md)读取。

![同一批四轮测量怎样进入混合解码？ 稳定子和末端读出，沿作者归档区分码距、基和丢失信息 → 分为「最大似然解码，本地读取作者缓存的 MLE 输出」和「神经解码，用作者权重推理并合并各模型输出」两路 → 混合预测，按原规则组合，比较每轮逻辑错误率。](assets/guide-neutral-atom-decoding.svg)

## 问题与背景

### 从超导神经解码转到中性原子

[AlphaQubit](NEURAL_DECODING_ALPHAQUBIT.md)说明模拟预训练、真实数据微调和时空相关性可以帮助超导解码。中性原子还经常发生**原子丢失**：最终图像能告诉我们某个原子不在了，却未必告诉我们它在哪一轮消失。原子丢失以后，涉及它的后续门也不再正常执行，邻近稳定子的记录会因此变化。

因此，迁移的是“利用适当观测和数据学习错误相关性”的思路；输入格式、噪声模型、训练标签、电路和传统基线都需要重新对应装置。只给网络二值 syndrome，可能在进入模型之前就丢掉中性原子实验最有用的信息。[S1，Loss detection for improved QEC；S3]

| 概念 | 解码器知道什么 | 对建模的影响 |
| --- | --- | --- |
| Pauli 错误 | 通常不知道发生位置，通过 detector 推断 | 从电路生成错误到检测事件的关系 |
| 已知位置的擦除 | 哪个位置的信息丢失已知 | 可合并周围稳定子形成 supercheck；理想码距 d 能纠正至多 d−1 个已知擦除，而任意未知错误只能保证到 ⌊(d−1)/2⌋ |
| 延迟发现的原子丢失 | 最后知道哪个原子丢失，发生时间不确定 | 还须考虑不同丢失时刻、后续门取消及传播错误 |
| 泄漏 | 离开计算子空间，原子未必消失 | 不能默认全部能被丢失探测识别；超精细态泄漏和里德堡态泄漏的影响不同 |

上表的纠错数量是理想码的性质，不是硬件阈值承诺。更多基础概念见[噪声与纠错](NEUTRAL_ATOM_NOISE_QEC.md)。

### 同一个最终丢失标记为什么不够

设某个数据原子在四轮测量中途丢失。第一轮后丢失与第三轮后丢失，都可能在最终图像中显示为同一个空位，但两种情况下被取消的门不同，detector 记录也不同。解码器若只把空位写成测量值 0，会把“没有量子比特”误当成“测到了 0”。

[Clifft 0.7.0 的 delayed-loss 教程](https://unitaryfoundation.github.io/clifft/0.7.0/guide/delayed-loss/)给出了早丢失、晚丢失和相同最终 herald 的教学例子，使用二值占位读数加独立丢失标记。[S4] 这适合帮助理解物理过程；它不是本文 MLE 或逻辑错误率的复现，也不能不经转换就作为作者三值输入的数据。

## 沿引用区分实验、丢失仿真和解码耗时

从 Bluvstein 等的实验论文出发，可以沿参考文献 [50] 找到 Bonilla Ataides 等人的神经解码研究，也可以反向查后来的论文怎样使用这两项工作。下图按每篇处理的数据分流。

```mermaid
flowchart TD
    Q["想知道解码器学到了什么？"] --> E["真实原子测量 · Bluvstein 等"]
    Q --> S["模拟门错误与丢失 · Staples 等"]
    Q --> W["模拟综合征注入实测控制链路 · Wang 等"]
    Q --> G["通用逻辑 Clifford 电路仿真 · Guang 等"]
    E --> F["图 2d · 同批四轮记录，比较有无丢失标记"]
    S --> C["图 2 · 双轨编码与三维卷积，比较码块逻辑错误率"]
    W --> T["图 4b · GPU 处理一整段记录的时间"]
    G --> D["图 2 · 横向门两侧交换特征，合并各层逻辑预测"]
```

| 想查的细节 | 直接看哪里 |
| --- | --- |
| 卷积网络如何利用丢失标记？传统方法也知道丢失时，两者表现如何？ | Staples 等在模拟的里德堡门噪声中使用三种测量结果。图 2a 画出双轨编码和三维卷积，图 2b 在固定丢失错误占比 λ=0.98 时比较网络、逐条记录求解的 envelope MLE 和 envelope matching。横轴是物理错误率，纵轴是码块逻辑错误率。论文还引用了先前的丢失模型 [15]、神经解码 [44] 和架构实验 [50]。[图 2](https://arxiv.org/pdf/2611.34891v1#page=4) · [参考文献](https://arxiv.org/pdf/2611.34891v1#page=7) |
| 增加纠错轮数，GPU 是对每一轮单独计时，还是处理一整段记录？ | Wang 等把电路级模拟产生的综合征注入 FPGA–GPU 链路。图 4a 比较循环 Transformer 和最小权完美匹配（MWPM）的每轮逻辑错误率。图 4b 在物理错误率 0.5% 下计时，一次前向处理完整的多轮记录。表 I 另列相机曝光结束后各处理阶段的延迟。[图 4](https://arxiv.org/pdf/2611.15104v1#page=5) · [表 I](https://arxiv.org/pdf/2611.15104v1#page=6) |
| 横向逻辑门把错误传播到别的码块，网络如何跟踪？ | Guang 等在通用逻辑 Clifford 电路仿真中研究 Duet。图 2 画出 CNOT 两侧交换特征、网络逐层估计逻辑翻转，再用 soft XOR 合并预测的过程。第 14 页给出作者代码，可以继续读网络和训练入口。[图 2](https://arxiv.org/pdf/2611.31607v1#page=5) · [作者网络源码](https://github.com/a85tract/Duet/blob/d651a0408bc4b025ce646eadb1d7025cd6460c11/duet/net/model_cl.py) |

查实验数值可直接打开[正式版图 2](https://pmc.ncbi.nlm.nih.gov/articles/PMC12727508/#Fig2)和[归档重算](../directions/qec/NEUTRAL_ATOM_DECODING_COMPARISON.md)。新增三篇均已取得预印本全文，以上解读依据指定图表与方法段。Duet 已关联作者实现，其余两篇截至本次整理尚未找到可确认的作者仓库。三篇的本地复现均尚未开展。

## 方法与直觉

### 传统基线也利用丢失信息

本文的 MLE 指 **most-likely error**：寻找最可能的错误模式。不要自动把它理解为对所有同一逻辑类别的错误求和。利用丢失信息的版本会针对各 shot 构造模型，考虑初始化、门、搬运和闲置期间的可能丢失时刻及后续门变化；Pauli 与丢失参数使用约 10,000 个独立 shots 调整。只在固定 Stim detector error model 上运行普通 MWPM，并没有实现这个比较对象。[S1，Methods / Decoding；S3]

### 神经网络看什么、预测什么

正式版的表面码解码器是全连接网络，隐藏层宽度依次为 1024、512、256，使用 BatchNorm 和 GELU，最后输出 sigmoid 概率。它综合三类输入：[S1，Methods / Decoding]

1. 原始测量值 **0、1、2** 的 one-hot 编码，其中 2 表示原子丢失。
2. detector 奇偶值。计算奇偶值时暂把 2 映射为 0，但原始输入中的丢失标记仍保留。
3. 沿逻辑行或列计算的逻辑算符值，提供与目标标签有关的结构信息。

训练目标是识别初始逻辑态：Z 存储区分 0/1，X 存储区分 +/−。通过软件逻辑翻转构造平衡标签，不能把所有准备为 0 或 + 的实验样本直接当作普通的平衡二分类数据。正式版描述以 1/2 概率翻转；早期归档实现方式另见下表。

### 模拟预训练、微调与混合

每个模型用 **2 亿模拟 shots 训练、2000 万模拟 shots 验证**。配置包含 d=5 的 X/Z 两种基底，以及 d=3 四个空间象限各自的 X/Z，共 10 种配置；每种配置训练 10 个随机种子并做几何平均集成。实验微调使用独立于最终测试集的数据：d=5 每基底约 37,000 shots，d=3 每基底、每象限约 2,500 shots。[S1，Methods / Decoding]

传统 MLE 与网络并非在同一批 shots 上犯错。作者进一步按置信度做加权几何组合，MLE 权重为 0.4，神经网络集成权重为 1。**Fig. 2 中的“machine learning with loss”实际指这个混合解码器**，不是单个神经网络。

## 实验与基线

### 与原论文比较时必须一起保留的条件

| 项目 | 本文 Fig. 2 的设定 | 本地已有通用解码运行 |
| --- | --- | --- |
| 平台与任务 | 中性原子真实表面码存储实验 | Stim 通用模拟电路 |
| 码距与轮数 | d=3、5；均为四轮；X/Z 平均，d=3 有四个象限 | d=3、5；轮数=d；Z-memory |
| 输入 | 原始 0/1/丢失、detector、逻辑算符 | 主要为二值 detector；没有这套丢失探测及门取消过程 |
| 比较对象 | bare MLE、丢失感知 MLE、神经集成、混合版本；同实验数据分析 | 固定 PyMatching MWPM、本地小网络 |
| 主指标 | 每轮逻辑错误率 LEPR；d=3 与 d=5 抑制比；无后选择 | 每 shot LER；不能直接当每轮 LEPR |
| 训练与选取 | 模拟预训练、验证调参、独立实验微调及最终测试；多模型集成 | CPU、小预算；详见原始运行设置 |

上表的“本地”分别对应既有 [MWPM 运行](../directions/qec/results/mwpm-20261027/metrics.json)和[神经解码对照](../directions/qec/NEURAL_DECODERS_COMPARISON.md)。新增的[作者归档重算](../directions/qec/NEUTRAL_ATOM_DECODING_COMPARISON.md)沿用作者数据、权重、基线缓存与聚合方式，单独报告。

### 作者代码的公开范围和版本差异

[Zenodo 15685795](https://zenodo.org/records/15685795) 归档由 Bluvstein 与 Geim 发布于 2025-06-24，更新于 2025-06-25，早于正式论文。已完整取得约 997 MB 压缩包，展开所需数据、源码与全部 100 个 checkpoint（80 个 d=3、20 个 d=5），并运行保留丢失信息和 bare 两种输入的推理。作者源码未改动；本地包装与输入清单见[对照报告](../directions/qec/NEUTRAL_ATOM_DECODING_COMPARISON.md)。[S2]

| 内容 | 正式版 Methods | 2025 年 6 月归档源码 |
| --- | --- | --- |
| 隐藏层 | BatchNorm + GELU；所列结构未显示 Dropout | BatchNorm + ReLU + Dropout，默认 0.1/0.1/0.3 |
| 优化器 | Adam | `dense.py` 使用 AdamW |
| 预训练学习率调整 | 验证 loss 10 个 epoch 不改善时降为 0.3 倍 | 监视 `exp_val_acc/dataloader_idx_1`，取最大值 |
| 软件翻转 | 以 1/2 概率翻转 | `memory_dataset.py` 按行对交替样本切片翻转，再可选 shuffle；`[1,0,2]` 保留丢失值 |
| 可变轮数 | 不据此声称任意轮数泛化 | 预处理分支有 general d 的 TODO，部分尺寸固定为 d=5 |

这些是已读版本的差异，不能擅自把公开代码改成 Methods 后继续称为“原作者版本”。本次固定归档版重算它的结果；要严格对应正式论文，还需要确认最终配置或更晚版本。

归档 Notebook 的 `evaluate_ML` 加载 10 个权重、在 CPU 评估并集成；`evaluate_hybrid` 读取 NPZ 中已有的 MLE 预测和置信差。所读 Notebook **没有重新求解 MLE**，因此“能重算混合分析”与“能从电路端到端重建传统基线”是两个不同完成程度。

## 结果与条件

### 正式发表版报告的结果

下列单位均为 **%/轮**，数字后括号保留作者误差写法。不要改标成本文未给出的 Wilson 95% 区间。[S1，Methods / Decoding]

| 解码阶段 | d=5 LEPR | d=3 LEPR |
| --- | ---: | ---: |
| 模拟预训练后的 10 模型集成 | 0.78(4) | 1.37(3) |
| 实验微调后的 10 模型集成 | 0.71(4) | 1.33(4) |
| 与丢失感知 MLE 混合，即 Fig. 2 最终结果 | **0.62(3)** | **1.33(4)** |

Fig. 2 的 **2.14(13) 倍是 d=3 与 d=5 的错误率比**，不是“神经网络比传统解码器好 2.14 倍”。bare MLE 的该比值为 1.24(5)，利用丢失信息的 MLE 为 1.69(8)；扩大码距是否有帮助与更换解码器是否有帮助是两种比较。

### 早期作者 Notebook 保留的基线数值

这张表摘自归档 Notebook 已存输出的第 16、19 个 cell（从 0 开始计数），保留**作者归档输出**的来源身份。[S2] 本次另行加载权重推理、从保存的逐记录结果重跑原汇总，12 项 LEPR 及标准误的打印值均一致；本地结果和比较范围见[对照报告](../directions/qec/NEUTRAL_ATOM_DECODING_COMPARISON.md)。

| 解码器 | d=5 LEPR %/轮 | d=3 LEPR %/轮 |
| --- | ---: | ---: |
| 丢失感知 MLE | 1.0790 (0.0451) | 1.8232 (0.0498) |
| 丢失感知神经集成 ML | 0.7041 (0.0359) | 1.3317 (0.0420) |
| 混合 Hybrid | 0.6228 (0.0337) | 1.3346 (0.0421) |
| bare MLE | 2.1042 (0.0646) | 2.6080 (0.0610) |
| bare ML | 1.7074 (0.0576) | 2.5198 (0.0598) |
| bare Hybrid | 1.6147 (0.0558) | 2.4314 (0.0586) |

“bare”不利用丢失标记。d=3 的表格先平均四个象限的实验错误，再做非线性 LEPR 换算；用于图中抑制比的第 21 个 cell 则先换算各象限再平均。不要用上表四舍五入后的数值反推精确的 2.14。早期 ML 的 0.7041 与正式版 0.71 也分别保留，不能拼成一个未经说明的统一版本。

### 每 shot 与每轮的换算示例

归档对四轮存储使用

```text
ε = [1 − (1 − 2p)^(1/4)] / 2
p = [1 − (1 − 2ε)^4] / 2
```

其中 p 是四轮实验的逻辑错误概率，ε 是等效每轮错误率。直觉是偶数次逻辑翻转可能相互抵消，所以一般不能简单使用 p/4。若 ε=0.0062，p 约为 0.02434，即每轮 0.62% 对应约 2.43% 的四轮实验错误率；这是公式算例，不是新的实测统计。该解释采用对称、等效独立逻辑翻转的存储模型，不替代带 SPAM 偏置时的多轮拟合。

Notebook 中先出现的 `per_round` 中间变量还不是最终 LEPR，必须跟读后续公式。不同研究的指标名称相似，不保证分母相同。

## 局限

四轮、d=3/5 的改善不能证明任意长电路都在同一阈值以下；作者进一步模拟发现重复轮数和门电路会改变抑制表现。本文全连接解码器按电路与码距分别训练，大规模采样成本仍是问题。[S1，Benchmarking surface code performance；Decoding]

Methods 报告在 A100、批量约 10⁴ shots 时，每 shot 推理时间为 0.33 μs。这是批处理摊销吞吐，不能直接写成单 shot 响应延迟，更不能代表包含丢失推断、MLE、数据传输和反馈的整个混合闭环。

本地小网络曾得到 49/8000 个错误，同测试集 MWPM 为 61/8000；区间重叠，缺少逐样本配对统计和多种子重复，尚不能说明稳定优势。两者也没有中性原子丢失模型，因此这个差值不能用于证明本篇迁移成功。

## 复现路径

可复用部分已有明确入口，后续工作不必从零写网络。本次已完成归档权重推理与分析的部分复现，未启动新训练。下面分别说明已完成的工作和仍缺的条件。

1. **已重算作者归档的分析。** 固定 [Zenodo 版本](https://doi.org/10.5281/zenodo.15685795)、依赖、数据文件和全部 checkpoint。分别保存 bare、丢失感知 MLE、神经集成与混合输出，按原象限/基底聚合方式得到一致的 LEPR 与抑制比；MLE 仍使用作者缓存。命令和选择规则见[运行约定](../directions/qec/NEUTRAL_ATOM_DECODING_PROTOCOL.md)，后续统计可直接复用保存的 NPZ。
2. **再确定最终版本和训练条件。** 对照上表解决 ReLU/GELU、AdamW/Adam、调度指标等差异；需要完整模拟数据生成、预训练与微调配置，不能从早期模型推定全部正式版设置。
3. **若重建传统基线，先补丢失模型。** [Bloqade-decoders](https://github.com/QuEraComputing/bloqade-decoders)提供 BP+OSD、BP+LSD 等接口，也列出可选 MLE 求解器；输入 DEM 与二值 syndrome 的接口本身不会自动生成逐 shot 的丢失模型。Gurobi 路线另有许可条件。该库是可复用工具，不是已确认的本文完整作者解码工程。[S5]
4. **最后才比较迁移与预算。** 固定任务、测试集、可用丢失信息、训练/验证划分与选取规则；分别报告原文方法、原文基线、本地参照与扩展。降低数据量或替换网络时保留这一差异，也统计预训练和集成成本。

作者归档的原始字段、测量排列和本地已有结果位置见 [Agent 数据约定](AGENT_GUIDE.md)及 [knowledge.json](../catalog/knowledge.json) 的数据卡。

## 研究联系

| 已有内容 | 与本次研究的联系 |
| --- | --- |
| [噪声与纠错](NEUTRAL_ATOM_NOISE_QEC.md) | 丢失、擦除、泄漏从概念进入原始输入、门取消和基线模型 |
| [2024 逻辑处理器实验](NEUTRAL_ATOM_LOGICAL_EXPERIMENT.md) | 相关解码与跨码块传播提供前置概念；本篇四轮存储的 LEPR 不能与 Bell/XEB 直接排榜 |
| [AlphaQubit](NEURAL_DECODING_ALPHAQUBIT.md) | 借鉴模拟到真实数据微调和强基线比较；不沿用超导输入或权重作为已完成迁移 |
| [本地神经解码报告](../directions/qec/NEURAL_DECODERS_COMPARISON.md) | 可以复用统计和同集比较习惯；噪声、轮数、数据和训练预算均需另列 |
| [实现问题记录](IMPLEMENTATION_ISSUES.md) | 集中保留作者归档与正式版差异、缺少的 MLE 重建及中性原子模型 |

### 来源与版本

- **S1** Dolev Bluvstein et al., *A fault-tolerant neutral-atom architecture for universal quantum computation*，Nature 649, 39–46（2026），在线发表于 2025-11-10；[DOI 10.1038/s41586-025-09848-5](https://doi.org/10.1038/s41586-025-09848-5)，[开放正式正文](https://pmc.ncbi.nlm.nih.gov/articles/PMC12727508/)。本页读取 Fig. 2 与相关 Methods。早期 arXiv:2506.20661 使用题名 *Architectural mechanisms of a universal fault-tolerant quantum computer*。2026-01-19 [更正](https://doi.org/10.1038/s41586-026-10108-3)修正 Fig. 3d 的 corrected/correlated 标签，不改变本页 Fig. 2 数字。
- **S2** Dolev Bluvstein、Alexandra Andrea Geim，*Surface code data and analysis*；[Zenodo 元数据](https://zenodo.org/records/15685795)，[DOI 10.5281/zenodo.15685795](https://doi.org/10.5281/zenodo.15685795)，2025-06-24，CC-BY 4.0。分析文件为 `SurfaceCodeAnalysis.ipynb`，网络与预处理位于 `ML_decoder/`。本页保留作者结果摘录；2026-11-01 已运行相关推理及汇总，未修改归档源码，未执行训练或 MLE 求解器。
- **S3** Gefen Baranes et al., *Leveraging Qubit Loss Detection in Fault-Tolerant Quantum Algorithms*，Physical Review X 16, 011002（2026-01-02）；[DOI 10.1103/ycwc-3myc](https://doi.org/10.1103/ycwc-3myc)，[arXiv:2502.20558](https://arxiv.org/abs/2502.20558)。本次读取摘要及 Appendix A 相关段落，数据按文中说明需请求，完整作者实现尚未确认。
- **S4** Unitary Foundation，[Clifft 0.7.0 delayed-loss 教程](https://unitaryfoundation.github.io/clifft/0.7.0/guide/delayed-loss/)，访问 2026-10-31；教学例子阅读，未运行。
- **S5** QuEra，[Bloqade-decoders](https://github.com/QuEraComputing/bloqade-decoders)，Apache-2.0，访问 2026-10-31；README 与接口说明阅读，未安装或运行。已有项目 ID 为 `bloqade-decoders`。
