**可以。** 对于 \([[7,1,3]]\) Steane 码的逻辑零态 \(|0\rangle_L\)，Zen 等的强化学习代理找到了只用 **7 个数据比特、1 个旗标辅助比特和 11 个双比特门**的完整制备线路。全连接和论文选定的 Google Sycamore \(3\times3\) 邻接布局都有这样的解。**在论文的单故障 Pauli 模型下，如果旗标没有触发，留下的错误可以由后续理想纠错恢复。** 这一个辅助比特是制备和验证线路的开销，后续纠错另计。[Zen 等，正式刊版表 I](https://juser.fz-juelich.de/record/1048681/files/gqpr-dgz7.pdf#page=12) · [正式刊版图 8a、c](https://juser.fz-juelich.de/record/1048681/files/gqpr-dgz7.pdf#page=13)

### 一次故障没有报警，为什么还能纠正？

一次双比特门故障可以同时影响两个比特，也可以经后续门传播。Zen 等在稳定子仿真中逐个传播候选单故障，并用**目标态的稳定子群**化简输出端的 Pauli 错误。对 \(|0\rangle_L\) 而言，逻辑 \(Z_L\) 也稳定该态。若化简后的最小权重为 0，错误对目标态没有作用。若为 1，距离为 3 的 Steane 码可以纠正。搜索成功的条件是：模型内凡是留下不可纠正错误的单故障都必须触发旗标。实际评估时，作者保留无旗标样本，再做一轮无噪声的综合征提取和查表纠错，统计仍然出错的比例。多次故障仍可造成逻辑失败，因此低噪声下看到的是 \(O(p^2)\) 的逻辑错误率。[Zen 等，式（3）及稳定子等价判据](https://arxiv.org/pdf/2402.17761#page=9) · [正式刊版附录 O、图 21](https://juser.fz-juelich.de/record/1048681/files/gqpr-dgz7.pdf#page=31)

### 逐篇核对

- **Goto（2016，手工设计单辅助位验证）。** 图 1c 的前 8 个 CNOT 采用 Paetznick 和 Reichardt 的编码方法。Goto 的贡献是加上由 3 个 CNOT 实现的单辅助位验证，检测会传播成危险数据错误的单故障。旗标通过才保留输出。在仅对双比特门施加随机 Pauli 故障的模拟里，作者用这些零态构造纠错传态所需的逻辑 Bell 态，再评估逻辑 CNOT。逻辑错误率呈二次缩放，所需物理比特少于图 1a、b 的传统方案。[Goto 原图 1](https://www.nature.com/articles/srep19578.pdf#page=2) · [原图 2](https://www.nature.com/articles/srep19578.pdf#page=3)

- **Postler 等（2022，离子阱实验）。** 作者把既有的单旗标验证思路实现为离子阱线路，旗标异常时丢弃重来。对逻辑零态，加入验证后，实验接受率为 **78.9(5)%**，经测量后处理中的理想纠错，逻辑不保真度由 **9.0(4)%** 降到 **1.2(1)%**。这是单旗标方案的硬件证据。Zen 等后来搜索出的线路有自己的仿真结果。[Postler 等，图 2 及实验数值](https://arxiv.org/pdf/2111.12654#page=4) · [正文第 II 节](https://arxiv.org/pdf/2111.12654#page=3)

- **Zen 等（2025，强化学习自动设计）。** 正式刊版图 6a 的**绿色编码段来自 Goto**，只有蓝色验证段由代理搜索，使用 1 个旗标位和 3 个双比特门。图 8a、c 才是代理从头联合搜索编码和验证的完整线路，两条都实际使用 1 个旗标位和 11 个双比特门。Sycamore 布局还让旗标位在编码过程中参与数据间的连接。在电路级去极化噪声仿真中，二维线路的接受率略低、纠错后的逻辑错误率略高，两条线路的逻辑错误率都随 \(p^2\) 缩放。图 8d 的 IBMQ Tokyo 示例对应五比特完美码；早期预印本将同组线路编为图 7。[正式刊版图 6](https://juser.fz-juelich.de/record/1048681/files/gqpr-dgz7.pdf#page=11) · [图 8](https://juser.fz-juelich.de/record/1048681/files/gqpr-dgz7.pdf#page=13) · [图 21](https://juser.fz-juelich.de/record/1048681/files/gqpr-dgz7.pdf#page=31) · [早期预印本图 7](https://arxiv.org/pdf/2402.17761v1#page=12)

- **Peham 等（2025，SAT/SMT 综合）。** 作者用可满足性求解与贪心算法，分别为 CSS 码综合编码和后选择验证线路，优化门数或深度，求解时未加入硬件邻接约束。图 4 的 Steane 零态线路明确引自 Goto，仍是 **8 个编码 CNOT 加 3 个验证 CNOT**。论文自己的综合基准列在表 I、II，其中比较了 Shor、旋转表面码等实例。[Peham 等，图 4](https://juser.fz-juelich.de/record/1048698/files/PRXQuantum.6.020330.pdf#page=5) · [表 I](https://juser.fz-juelich.de/record/1048698/files/PRXQuantum.6.020330.pdf#page=14) · [表 II](https://juser.fz-juelich.de/record/1048698/files/PRXQuantum.6.020330.pdf#page=15)

- **Heußen 等（2023）与 Schmid 等（2025，处理已经报警的分支）。** Heußen 等手工设计了确定性扩展：旗标触发后再测综合征并按结果恢复，使单故障留下的错误至多等效于权重 1。在其离子阱噪声模拟里，确定性与后选择方案都呈二次缩放。Schmid 等把这种条件恢复推广为面向 \(d<5\) CSS 码的 SAT 综合。其 Steane 实例在首次验证用一次测量和 3 个 CNOT，触发后再做一次用 3 个 CNOT 的测量。这两篇补充了**报警后也可以继续恢复**所需的线路和条件。[Heußen 等，表 II、图 12](https://journals.aps.org/pra/pdf/10.1103/PhysRevA.107.042422#page=14) · [Schmid 等，图 2](https://arxiv.org/pdf/2501.05527#page=3) · [表 I](https://arxiv.org/pdf/2501.05527#page=6)