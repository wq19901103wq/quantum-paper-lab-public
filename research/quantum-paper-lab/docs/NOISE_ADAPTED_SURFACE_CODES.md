# 噪声变了，表面码的比特应该加在哪里？

Nautrup 等人让强化学习智能体改造同一个 18 数据比特的环面表面码。在只考虑相位翻转（Z）的擦除仿真中，要把逻辑错误概率降到千分之一以下，随机选择加比特的位置平均要加约 **20 个**，学会选位置后平均只需加约 **5 个**。图 7 画出了一个只加 **4 个**就达标的晶格。三组数字都只计新增的数据比特。[正式版图 6 与正文](https://quantum-journal.org/papers/q-2019-12-16-215/pdf/#page=8) · [图 7](https://quantum-journal.org/papers/q-2019-12-16-215/pdf/#page=9)

## 智能体怎样改动晶格

可以把环面想成一张上下边相接、左右边也相接的方格纸。每条边放一个数据比特，每个顶点对应一个 X 稳定子，每个格面对应一个 Z 稳定子。稳定子是用来检查错误的联合测量。Z 翻转会改变相邻 X 检查的结果，X 翻转则会改变相邻 Z 检查的结果。[初始晶格与稳定子，图 2](https://quantum-journal.org/papers/q-2019-12-16-215/pdf/#page=4)

```mermaid
flowchart TD
    Start["每次从 3 × 3 方格开始<br/>码距 3，18 个数据比特"] --> Choose["智能体看当前晶格，选择位置和动作"]
    Choose --> V["拆开一个顶点<br/>多一条边，多一个 X 检查"]
    Choose --> F["分开一个格面<br/>多一条边，多一个 Z 检查"]
    V --> Score["新增一条边就是新增一个数据比特<br/>SQUAB 估计改动后的逻辑错误概率"]
    F --> Score
    Score -->|"低于 0.001"| Win["奖励 1，重置晶格<br/>保留学到的策略"]
    Score -->|"尚未达标且还有比特"| Choose
    Score -->|"用完 50 个追加比特仍未达标"| End["本次结束，回到初始晶格"]
```

投影模拟（Projective Simulation）用每次尝试的奖励调整选动作的概率。学到的是一连串“在哪里改码”的决策；解码与逻辑错误概率估计由 SQUAB 完成。图 6 的纵轴是达到同一目标需要多少个额外数据比特，测量稳定子所需的辅助比特要另算。[两种动作，图 3](https://quantum-journal.org/papers/q-2019-12-16-215/pdf/#page=5) · [训练与停止条件，第 7 页](https://quantum-journal.org/papers/q-2019-12-16-215/pdf/#page=7)

## 三种噪声下怎样加比特

| 数据比特遇到什么噪声 | 作者在仿真中看到了什么 | 去哪里看 |
| --- | --- | --- |
| **只有 Z 型噪声**。Z 型擦除概率为 0.10，初始逻辑错误概率约 0.006。 | 随机加点平均约加 20 个，学习后平均约加 5 个。图 7 的实例加了 4 个 X 检查和 4 个数据比特，总数从 18 到 22。沿图中左右方向，构成逻辑 Z 的最短路径从 3 条边加长到 4 条。 | [图 6a，60 个智能体的均值与标准差](https://quantum-journal.org/papers/q-2019-12-16-215/pdf/#page=8) · [图 7，红点是新比特，绿线是逻辑 Z 路径](https://quantum-journal.org/papers/q-2019-12-16-215/pdf/#page=9) |
| **X 与 Z 同样常见**。式 (5) 设两个参数均为 0.09，初始逻辑错误概率约 0.005。 | 目标仍是千分之一。表现最好的智能体生成的晶格同时兼顾两类错误，X 与 Z 稳定子的个数最多相差 1。两幅训练曲线采用的学习参数也有差别。 | [图 6b](https://quantum-journal.org/papers/q-2019-12-16-215/pdf/#page=8) · [稳定子计数，第 9 页](https://quantum-journal.org/papers/q-2019-12-16-215/pdf/#page=9) · [附录 D 表 1](https://quantum-journal.org/papers/q-2019-12-16-215/pdf/#page=17) |
| **两个相邻格面易错**。背景参数为 X 0.02、Z 0.10，两个格面周围的 X 错误升高，模型把公共边设为确定性 X 故障。初始逻辑错误概率约 0.28。 | 图 9 的一个成功方案在热点附近增添 Z 检查，并使两个坏格面分开。这样就消除了触发公共边故障的几何条件。 | [式 (6) 与第 5.2 节](https://quantum-journal.org/papers/q-2019-12-16-215/pdf/#page=9) · [图 8 的训练统计与图 9 的局部晶格](https://quantum-journal.org/papers/q-2019-12-16-215/pdf/#page=10) |

图 7 的四个红点说明一条可行路径，原文没有证明四个是全局最少。图 9 则说明，同一块晶格上，背景相位噪声和局部比特翻转可能需要不同的检查。这两个热点由作者设定，使用器件数据时还需要知道错误在哪些位置出现。

## 擦除位置已知，会怎样影响结论？

第 5 节用 Pauli 通道描述任务，第 6.1 节说明实际怎样给晶格打分。以 Z 型擦除为例，模拟器标记受影响的比特；在每个标记位置上，保持原态和施加 Z 各有一半概率。解码器知道标记的位置。文中的 0.10 是这项仿真的擦除概率，0.001 是整份编码存储的逻辑错误概率目标。[第 6.1 节](https://quantum-journal.org/papers/q-2019-12-16-215/pdf/#page=11)

错误位置未知时会怎样？作者另取一组小码，每个码做一万次试验，同时比较 SQUAB 的 Z 型擦除与 Union-Find 解码器处理的普通 Z 翻转，两边分别取 0.10。表现较好的码大体一致，逻辑错误概率的数值不同。若要判断含噪综合征测量电路能否达到千分之一，需要针对该电路重新估计。[图 11，两种模型逐码比较](https://quantum-journal.org/papers/q-2019-12-16-215/pdf/#page=12)

## 原文、引用和代码

- **原文**。Nautrup、Delfosse、Dunjko、Briegel 与 Friis，*Optimizing Quantum Error Correction Codes with Reinforcement Learning*，Quantum 3, 215（2019）。本页选读正式版图 2–3、6–9、11、第 5.1、5.2、6.1 节及附录 D 表 1。[期刊与 DOI](https://quantum-journal.org/papers/q-2019-12-16-215/) · [arXiv v5](https://arxiv.org/abs/1812.08451v5)
- **引用从哪里来**。已收录的 Zen 等人研究给定量子码与器件连通性后，怎样选择容错态制备电路。他们的参考文献 47 指向本篇，可以沿这条引用比较学习算法分别改变了电路和晶格的哪一部分。[Zen v1 参考文献 47](https://arxiv.org/pdf/2402.17761v1#page=17) · [Zen 图 7](https://arxiv.org/pdf/2402.17761v1#page=12)
- **能看到哪些代码**。论文参考文献 31、32 给出 SQUAB 的算法与软件出处。开发者 Pavithran Iyer 公开的 bmark 自述为 SQUAB 的衍生实现，`Performance` 接受晶格、噪声模型与采样预算，适合对照擦除打分。生成图 6–9 的整套强化学习训练代码与逐次数据仍待确认。本库收录了原文和代码入口，尚无这篇的本地复现结果。[算法原文](https://arxiv.org/abs/1611.04256) · [论文的软件引文](https://quantum-journal.org/papers/q-2019-12-16-215/#SQUABweb) · [bmark 版本说明](https://github.com/paviudes/bmark/blob/9f649b3adba569b93dcb2791901f516bda4884a6/README.md) · [性能评估接口](https://github.com/paviudes/bmark/blob/9f649b3adba569b93dcb2791901f516bda4884a6/source/performance.h)
