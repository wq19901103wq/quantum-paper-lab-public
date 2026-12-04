# Transformer 测量反馈：学习控制历史，也要分清训练目标

[新论文导读](NEW_PAPERS_2026.md) · [测量反馈与 GHZ](MEASUREMENT_FEEDBACK_GHZ.md) · [跨专题方法选择](METHOD_SELECTION.md)

本文解读 Pranav Vaidhyanathan、Florian Marquardt、Mark T. Mitchison、Natalia Ares 的 **Quantum feedback control with a transformer neural network architecture**。正式版为 *Physical Review Research* **8, L012043**（2026-02-24），[DOI: 10.1103/m429-jy1j](https://doi.org/10.1103/m429-jy1j)。实际阅读的是 [arXiv:2411.19253v2](https://arxiv.org/html/2411.19253v2)（2026-02-25）的正文及附录 A–E 相关内容；v1 首投于 2024-11-28，不能用其仅有的监督学习任务概括 v2 新增的多体训练。

整理日期：2026-11-05。本页是原文与公开源码阅读，没有运行作者代码，也没有产生新的保真度结果。来源 ID：`transformer-feedback-v2`、`transformer-feedback-code`。

![同样用 Transformer，监督控制和多体训练在学什么？ PaQS 给出控制标签，用初态和测量历史预测下一控制 → 测试态制备，沿原任务计算目标态保真度。另一路从IR-DT 收集轨迹，按实际终能量重标回报并迭代微调 → 测试多体控制，沿 Ising 任务比较终能量与采样成本。](assets/guide-transformer-feedback.svg)

## 1. 要解决什么问题

连续测量既提供关于量子态的信息，也改变被测状态。反馈控制器必须根据当时可用的测量历史选择下一步控制；逐步求解条件态并优化控制可能较慢。论文尝试让 Transformer 学习“初态与测量历史 → 控制参数”的映射，把部分计算移到训练阶段。

论文实际上包含两条训练路线：有现成局部控制法的两能级系统采用监督学习；难以取得有效控制标签的多体系统采用迭代改进的 Decision Transformer。前者学已有控制器，后者从自己生成的轨迹中继续学习。两者的结果、标签成本和选模条件不能混成一个任务。

## 2. 方法为什么可能有效

两能级系统的哈密顿量为 `H = ℏεσz/2 + ℏλσx/2`，测量算符为 `c = √κ σ−`，条件演化采用随机主方程（SME）。网络输入初态与测量序列，输出控制 `λ`；注意力让模型利用历史信息，而不必仅用当前测量值。

监督数据由 PaQS 局部最优控制和 QuTiP 的 `smesolve` 生成。训练数据因此包含传统控制法与轨迹求解的成本；推理快不等于获得这些标签也快。正文以目标态保真度描述控制目的，公开训练脚本实际怎样优化则见第 5 节。

对于带反应坐标（reaction coordinate）的非马尔可夫模型，系统的过去会影响后续演化，更长的上下文可能有价值。但模型容量、历史长度和训练条件都可能带来变化，不能仅凭 Transformer 胜过短历史循环网络，就把提升全部归于注意力结构。

多体部分采用混合场 Ising 模型和集体 `σz` 测量。IR-DT 的过程是：随机控制轨迹预训练 → 用当前策略采样 → 按实际终能量重标回报 → 加入轨迹库 → 微调。模型还接收 return-to-go。这里没有另训练价值网络，也不使用 PPO 式策略梯度；目标是降低最终能量，不能直接换算成 GHZ 态保真度。

## 3. 实验条件与原文基线

| 任务与位置 | 主要条件 | 比较对象与主指标 |
| --- | --- | --- |
| TLS 态制备，Fig. 2 | 目标 `(∣0⟩+i∣1⟩)/√2`；初态两振幅为 `√(7/12)`、`√(5/12)`；测量效率 `η=0.7`；训练 `ε=0`，扰动测试 `ε=0.5` | PaQS 生成监督控制，图中另有随机 `λ` 参照；主指标 `F=⟨ψtarget∣ρ∣ψtarget⟩` |
| 非马尔可夫控制，Fig. 3 | 反应坐标耦合 `g=0.5`、截断维数 6 | Transformer 历史长度 2000，RNN/GRU 最多 60 步；不是统一历史长度的架构消融 |
| 多体基态制备，Table 2 | `N=4,6,8`；`g=6.07`，`λ0=−0.097g`、`λT=1.27g`、`h=1.19g`、`κ=0.148g`、`gT=5.56` | 平均最终能量与真实基态能量；这张表不构成与所有传统优化器的完整比较 |

附录 C 的监督训练使用 200 个初态，每个初态 1000 条轨迹，每条 1000 步；6 层 encoder、6 层 decoder、embedding 512、8 个 heads、context 1024、RAdam 学习率 0.001、最多 100 epochs、梯度裁剪 1，并按验证集早停，计算设备为 A100 80GB。训练数据需向作者索取。这里的 context 1024 与 Fig. 3 的 2000 尚未逐任务对应。

附录 E 明确提到多体训练需要 **超过 100,000 条轨迹**。但各个 `N` 的采样量、每轮迭代、微调与最终模型选取尚未完整对应，不能把“未锁定完整预算”误写成“原文完全没有预算”。

## 4. 结果说明了什么

Table 1 在 2021 款 MacBook Pro（16GB、8 核）上报告 **100 步完整轨迹**的计算时间：PaQS 19.05 秒、Transformer 0.23 秒。这是该任务中整段轨迹的比较，不能作为单次控制指令的响应延迟；数据生成和训练也不在这个数字里。

Table 2 保留原能量单位：

| 自旋数 | 基态能量 | 平均预测能量 |
| --- | --- | --- |
| 4 | `−6.518g` | `−6.209g` |
| 6 | `−9.723g` | `−9.666g` |
| 8 | `−13.155g` | `−12.845g` |

这些数字支持在给定小规模模型中接近低能态，不提供 GHZ 保真度，也不能证明任意规模都容易训练。能量接近程度受谱隙和简并等条件影响。本页没有从 Fig. 2 曲线估出额外的精确保真度，也不把正文关于能量下降的描述当作一般收敛保证。

## 5. 公开实现中还没对齐的地方

阅读固定于作者仓库 [commit 5e749d2e9b6296844fec79018388e5bccf57b0c8](https://github.com/pranavjv/transformerfeedbackcontrol/tree/5e749d2e9b6296844fec79018388e5bccf57b0c8)。所读提交含训练、模型、数据加载和推理脚本，但未见 README、LICENSE 或公开权重；公开可读不等于已经明确了代码的复用许可。

| 位置 | 实际读到的行为 | 对比较的影响 |
| --- | --- | --- |
| [models.py](https://github.com/pranavjv/transformerfeedbackcontrol/blob/5e749d2e9b6296844fec79018388e5bccf57b0c8/models.py)、[data_loader.py](https://github.com/pranavjv/transformerfeedbackcontrol/blob/5e749d2e9b6296844fec79018388e5bccf57b0c8/data_loader.py) | encoder、decoder self-attention 与 cross-attention 都有因果处理；`default_memory_delay=1`；测量序列左移一位供下一步使用 | 不能指责它仅屏蔽 decoder 而必然看见未来；准确的动作与测量时序仍需和生成器逐项对应 |
| [transformer_train.py](https://github.com/pranavjv/transformerfeedbackcontrol/blob/5e749d2e9b6296844fec79018388e5bccf57b0c8/transformer_train.py) | 离散控制标签的交叉熵训练；默认 d256、4+4 层、20 epochs、AdamW、学习率 `5e−4`、cosine | 与正文直接用 `1−F` 描述的目标、附录 C 架构和优化器不完全一致；CLI 默认值不等于论文图表的配置 |
| 同一监督脚本 | 以训练集平均交叉熵最低保存模型 | 未体现附录 C 的验证集早停；复跑前需明确真正用于图表的选模规则 |
| [dt_train.py](https://github.com/pranavjv/transformerfeedbackcontrol/blob/5e749d2e9b6296844fec79018388e5bccf57b0c8/dt_train.py) | 默认 10 epochs、batch 16、5 次迭代、`eps_greedy=0.2`；每轮收集 batch_size 条轨迹，保留回报较高的一半进入累计 replay，再做交叉熵微调 | 这些默认值不能代表 Table 2 的完整轨迹预算；轨迹筛选本身也是方法条件 |
| 同一 DT 脚本 | 用微调前采集到的本轮最佳 episode 回报，决定是否保存微调后的权重 | 保存条件不是对微调后策略的独立测试成绩，最好轨迹也不等于平均策略质量 |

以上是所读公开提交与论文描述的差异，不能反推作者生成论文图表时必然使用了这些默认值。本文没有修改或执行上游代码。

## 6. 可以怎样复用

可参考因果序列组织、测量历史编码和 IR-DT 的轨迹重标思路。若以后复跑，先取得对应版本的数据生成设置、动作离散方式、训练集与验证集划分，并锁定每项任务的预算和选模方式；保留 PaQS 标签生成时间和 IR-DT 采样成本。

仿真比较应分别围绕 TLS 的原保真度任务与 Ising 的原能量任务展开，使用相同测量效率、历史信息、步长、控制范围和测试初态。缺少数据与配置继续记录；不需要以搭建实验装置作为仿真完成条件。本轮只完成这些材料的阅读和关联。

## 7. 与现有研究怎样连接

- [GHZ 专题](MEASUREMENT_FEEDBACK_GHZ.md)研究的是已有 PPO 策略为何保住初态。本文提供“使用长历史”和“改变训练路线”两种参考，但没有证明更换网络架构就能克服原任务的能量结构、探索或模拟偏差。
- [跨专题方法选择](METHOD_SELECTION.md)因此要把“监督模仿传统控制器”“轨迹条件生成与迭代微调”“在线策略梯度”分开，分别计算标签、采样和选模成本。
- [复现差距诊断](REPRODUCTION_DIAGNOSIS.md)增加了一个具体例子：论文的物理目标、脚本优化的损失和保存模型的规则，可能不是同一个量。

从本页沿 `measurement-feedback`、`quantum-control`、`method-selection` 主题可以返回已有代码与运行；原 GHZ 结果和完成状态保持原记录。
