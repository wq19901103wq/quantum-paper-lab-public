# SAQ 神经解码：用逻辑类别和约束修正组织学习

[新论文导读](NEW_PAPERS_2026.md) · [AlphaQubit](NEURAL_DECODING_ALPHAQUBIT.md) · [跨专题方法选择](METHOD_SELECTION.md)

本文解读 David Zenati、Eliya Nachmani 的 **SAQ: Stabilizer-Aware Quantum Error Correction Decoder**，发表于 [ICLR 2026](https://proceedings.iclr.cc/paper_files/paper/2026/hash/26860058f359a4933bbf2b8418eb98c5-Abstract-Conference.html)。实际阅读 [arXiv:2512.08914v2](https://arxiv.org/html/2512.08914v2)（2026-04-14；v1 为 2025-12-09）的正文 §3–6、附录 A 部分、B 关键算法及 D–F；[会议 PDF](https://openreview.net/pdf?id=ySp8faVj6k)与该版未逐字比对。

整理日期：2026-11-05。已静态阅读作者代码，未训练或测试。来源 ID：`saq-decoder-v2`、`saq-decoder-code`。这是一项方法参考，公开实现中仍有需要先说明的差异。

![SAQ 怎样保证输出修正与测量相容？ 测得 syndrome，结合噪声先验描述可能的物理错误 → 网络推断，交流校验和量子比特的信息，预测逻辑类别 → 约束投影，使候选错误符合 syndrome 及选定逻辑类别 → 约束内继续优化，沿零空间降低代价，按逻辑失败评价解码。](assets/guide-neural-decoding-saq.svg)

## 1. 要解决什么问题

同一个 syndrome 可以由许多物理错误产生，其中相差稳定子的错误对逻辑信息等价。因此，逐位猜中真实错误并不是解码的唯一正确答案；真正需要的是修正后的残余错误不产生逻辑失败。

SAQ 将逻辑类别显式引入神经解码，同时用码的结构组织 syndrome 之间的联系。它试图减少“网络给出一个分数不错、却不满足校验约束的错误向量”这类输出，并利用量子错误的简并性。

## 2. 方法为什么这样设计

输入 syndrome 后，小型 MLP 先给出逻辑类别的先验；Transformer 采用 syndrome 和 logical 两条信息流。syndrome 的注意力 mask 由 `HHᵀ+I` 的邻接关系构造，并加入 global token；logical stream 可以读到全部 syndrome。最终同时预测物理错误 logits 和逻辑类别。

CPND 后处理先把候选错误投影到指定的 syndrome 与逻辑类别，再沿联合零空间贪心降低代价。用论文的有效二进制校验矩阵约定写，就是同时满足 `He=s` 和 `Le=ℓ̂`；实际 Pauli 表示和校验矩阵需遵循作者代码的约定。零空间内的改动保留这两组约束。

约束修正能保证输出与输入及**预测类别**相容，却不能保证预测类别本身正确。若逻辑分类错了，满足约束仍可能逻辑失败；“合法修正”与“正确修正”需要分别解释。

训练组合逻辑先验交叉熵、逻辑类别交叉熵和可微 GF(2) 奇偶约束代理，权重为 `0.2 / 1 / 1`。逻辑 tokens 的数量为 `4^k`，其中 `k` 是逻辑比特数；少量逻辑比特下的做法不能不加修改地外推到大 `k`。

## 3. 在哪些任务中比较

| 原文位置 | 模型与设置 | 比较对象 |
| --- | --- | --- |
| Fig. 5 | toric、rotated surface code 的 code-capacity 模型，分别采用 independent 和 depolarizing 噪声 | SAQ、QECCT、BPOSD-2、MWPM 等原文对照；另有 NoCPND 消融。文献引用的阈值与作者当批运行需分别看 |
| Fig. 6 | 另有电路噪声测试：color code d3/d5、repetition code d3/d5；color d3 为两轮、repetition 为三轮 | 电路噪声任务的基线；color d5 的轮数在所读说明中未明确 |
| Table 1 与附录 F | toric code、depolarizing 噪声，d6/d10 | SAQ 与 QECCT 的 per-sample inference 时间；batch 和是否包含 CPND 未说清 |

主指标 LER 是一次解码实例的逻辑失败概率；不能直接当成每轮 LEPR。电路噪声实验存在，也不意味着 Fig. 5 的阈值就是多轮电路噪声阈值。

附录 D 采用 d_model 128、16 heads、6–8 层、Adam、起始学习率 `1e−4` 至 `3e−4`，cosine 衰减到 `1e−6`，设备为 L40S 48GB。Table 2 的 toric d6、depolarizing 配置为 400 epochs、batch 512、6 层、学习率 `3e−4`、约 1.23M 参数、训练 `p=0.05–0.20`，报告每 epoch 478 秒。

## 4. 原文结果及适用范围

### 同一电路噪声下，和谁比会改变多少？

图 6b 固定码距 5 的颜色码和电路噪声。取最右侧物理错误率 2% 的点，SAQ、QECCT 和最小权完美匹配（MWPM）每次解码的逻辑失败率约为 **17.6%、20.6%、28.9%**。以各自基线为分母，SAQ 比 QECCT 低约 14.6%，比 MWPM 低约 39.1%，对应的绝对差是 3.0 和 11.3 个百分点。[预印本 v2 图 6b](https://arxiv.org/html/2512.08914v2#S5.F6.sf2)

正文写的是 17.0% 和 64.2%。按图上读数，以 SAQ 的 17.6% 为分母能得到这两个数。例如两者差 11.3 个百分点，除以 17.6% 得 64.2%，除以 MWPM 的 28.9% 得 39.1%。这组对照支持相同码和噪声设定下的比较。若关心训练目标，图 7b 另给出去极化噪声下码距 6 环面码的消融，纵轴统计**训练**时的平均逻辑错误率。[图 6b 相邻正文，第 8 页](https://arxiv.org/pdf/2512.08914v2#page=8) · [图 7b 的训练曲线](https://arxiv.org/html/2512.08914v2#S5.F7.sf2)

### 物理错误率阈值与推理时间

Fig. 5 报告的 code-capacity 阈值如下；百分数是该模型的物理错误率阈值，既不是解码准确率，也不是本地结果。

| 码族 | independent 噪声 | depolarizing 噪声 |
| --- | --- | --- |
| Toric | 10.99% | 18.6% |
| Rotated surface | 10.7% | 18.3% |

Table 1 中，d6 的 SAQ/QECCT 推理时间为 `0.06 / 0.34 ms`，d10 为 `0.45 / 2.3 ms`。这些数值支持原文所测环境下的时间比较；在 batch 与 CPND 计时范围明确之前，不能把它们当作完整解码器的在线单条响应，更不能据此确认反馈截止时间已满足。

正文的结构化设计和多码族测试值得参考。但阈值拟合区间、训练随机种子的波动和全部成本尚未完整锁定，本页不据这些点估计给方法做跨模型排名。

## 5. 预算与公开代码的关键差异

阅读固定于 [commit bd71b35b2464a295c96917bca83f2b1d8a85bc6b](https://github.com/DavidZenati/SAQ-Decoder/tree/bd71b35b2464a295c96917bca83f2b1d8a85bc6b)。所读树有 README、Main.py、Model.py、CPND.py、Codes.py；未见 LICENSE、公开权重或 README 安装命令所引用的 `requirements.txt`。

| 材料或位置 | 读到的情况 | 需要怎样解释 |
| --- | --- | --- |
| 附录 D | 同时写 batch 128–512、200–600 epochs、每 epoch 5000–20000 mini-batches，以及整次约 `2.56×10^6` 个错误样本 | 这些量相乘不一致，训练总量不能从其中一句直接确定 |
| [Main.py](https://github.com/DavidZenati/SAQ-Decoder/blob/bd71b35b2464a295c96917bca83f2b1d8a85bc6b/Main.py) 默认训练 | batch 512 × batch_num 5000，即每 epoch 抽样 `2.56×10^6`；默认 200 epochs | 这能解释脚本默认量级，但不能据此自行认定论文真正的总预算 |
| [Model.py:96–105](https://github.com/DavidZenati/SAQ-Decoder/blob/bd71b35b2464a295c96917bca83f2b1d8a85bc6b/Model.py#L96-L105) | 先做稠密 `QKᵀ`，再 `masked_fill`、softmax 和稠密乘 V | 拓扑 mask 限制信息联系；当前实现没有因此变成实际线性复杂度的稀疏运算 |
| Main.py 选模与测试 | 按训练逻辑类别错误率 `ler_log` 保存 best_model；首末及每 60 epoch 测试，最后加载 best 再测；每个 p 采样到总数超过 100000 | 默认 batch 512 时为 100352 个样本；不是累计固定错误数后停止，也不是按独立验证集选模 |
| [Main.py:195–233](https://github.com/DavidZenati/SAQ-Decoder/blob/bd71b35b2464a295c96917bca83f2b1d8a85bc6b/Main.py#L195-L233) | `out_S` 先经过 sign 与二值化，后续才做 sigmoid 生成 CPND 权重 | 后处理不再使用原始连续 logits 的置信度，和按软分数构造代价的解释存在差异 |
| 同一测试段及 [CPND.py](https://github.com/DavidZenati/SAQ-Decoder/blob/bd71b35b2464a295c96917bca83f2b1d8a85bc6b/CPND.py) | 计算 `e_final` 并检查 syndrome/logical 约束，但 `LER_S` 仍统计修正前的 `out_S`；`LER_L` 独立统计逻辑 head | 不能用当前 `LER_S` 直接代表 CPND 最终输出；CPND 固定逻辑类别，所以也不能据此宣称所有报告 LER 都错了 |

这些是**所读公开提交**与论文流程尚未对应的部分，静态阅读不足以否定论文全部结果。本轮没有修改上游实现或重新计算任何曲线。

## 6. 哪些部分值得复用

逻辑类别监督、码结构 mask 和约束后处理可以作为三个独立设计来研究。复跑前要明确有效的校验矩阵与逻辑类别定义、真实训练抽样量、CPND 代价的来源、最终统计的是哪个输出，以及 checkpoint 的选取方式。缺失依赖和许可也需要在采用代码时先明确。

同任务比较应使用同一错误样本、噪声模型、码距、测量轮数和可用信息，分别报告逻辑 head 与最终修正的 LER；CPND 的合法率只能作为补充。若测时间，前向、后处理、整段 batch 与单条响应分别记录。原文训练复现与已有权重推理也不能混称。

## 7. 与现有研究怎样连接

SAQ 引用的 Liu 与 Poulin（2019）把等价恢复写进置信传播的损失函数。即使校验全部通过，恢复仍可能留下逻辑错误。图 2 将这种情况单独计数，可与 SAQ 显式预测的逻辑类别对照。[Liu 与 Poulin 图 2 的失败分类](NEURAL_BELIEF_PROPAGATION.md#为什么所有校验都通过了逻辑态还会错) · [SAQ v2 参考表第 13 页](https://arxiv.org/pdf/2512.08914v2#page=13)

- [AlphaQubit 精读](NEURAL_DECODING_ALPHAQUBIT.md)强调重复测量历史和复杂噪声；SAQ 强调稳定子约束与逻辑类别。两者任务与指标不同，不能用 Fig. 5 阈值和 AlphaQubit 的每轮错误率直接排名。
- [本地神经解码对照](../directions/qec/NEURAL_DECODERS_COMPARISON.md)提供同 shots 与强基线的比较经验。SAQ 可补充“预测什么”这一维度，但本轮没有接入该对照或增加完成数量。
- [中性原子解码](NEUTRAL_ATOM_DECODING.md)涉及丢失标记和作者数据；SAQ 的二进制 syndrome 设定不会自动处理这些信息。[实时条件](NEUTRAL_ATOM_REALTIME_DECODING.md)所需的到达时间、后处理及单条延迟，当前资料也未补齐。

从 `neural-decoding`、`noise-qec`、`method-selection` 主题进入本文；源码差异也关联到[复现诊断](REPRODUCTION_DIAGNOSIS.md)的预算、输出与统计范围问题。
