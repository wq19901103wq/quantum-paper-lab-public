**能。** 对七个数据比特的 \([[7,1,3]]\) Steane 码，Zen 等人的强化学习从头找到了只用 **1 个辅助旗标比特、11 个双比特门**的逻辑零态 \(\lvert0\rangle_L\) 制备线路。全连接和论文选出的 Sycamore 二维网格布局都达到了这个开销。这里的 1 个辅助比特是**制备线路**的开销。 [Zen 等，期刊版表 I](https://journals.aps.org/prx/pdf/10.1103/gqpr-dgz7#page=12) · [图 8(a)、(c)](https://journals.aps.org/prx/pdf/10.1103/gqpr-dgz7#page=13)

**一次故障没有触发旗标，在论文采用的单故障模型内，留下的错误仍可纠正。** 线路设计时会追踪单个位置的 Pauli 故障，包括双比特门一次失效在两个操作比特上产生的误差。凡是传播后会超出纠错能力的单故障，都必须触发旗标。无警报时，数据上的残余误差可以等效为无误差或单比特误差，后续测量纠错综合征即可恢复。等效性是针对已知的 \(\lvert0\rangle_L\) 而言，例如逻辑 \(Z_L\) 作用在这个态上没有效果。旗标读数负责决定是否接收，综合征负责定位残余错误。 [Zen 等，单故障模型与判据](https://journals.aps.org/prx/pdf/10.1103/gqpr-dgz7#page=4) · [旗标奖励与仿真纠错流程](https://journals.aps.org/prx/pdf/10.1103/gqpr-dgz7#page=9)

### 逐篇核对

- **Paetznick 与 Reichardt（2012），八门编码器的来源。** 他们利用 Steane 码稳定子支撑的重叠，把原来 9 个 CNOT 的编码线路压到 8 个。图 5(b) 是后续单旗标方案使用的**非容错编码段**，在理想门下生成目标态。 [原论文图 5，第 10 页](https://arxiv.org/pdf/1106.2190#page=10)

- **Goto（2016），手工设计的单旗标验证。** 图 1(c) 沿用上述 8-CNOT 编码器，Goto 自己设计的是随后用 **1 个物理辅助比特和 3 个 CNOT** 测量权重为 3 的逻辑 \(Z\) 的验证段。至多一次故障时，危险的传播 \(X\) 错误会触发拒收，辅助比特反向传播的纯 \(Z\) 错误则可利用目标态的简并性处理。只给双比特门加入 Pauli 噪声的模拟中，使用这些制备态的下游逻辑 CNOT 仍呈二次错误率，所需物理比特更少。图 1(a)、(b) 是论文列出的既有对照。 [原论文图 1，第 2 页](https://inspirehep.net/files/95b922c483bf6ff0a03935ceb909cfea#page=2) · [图 2，第 3 页](https://inspirehep.net/files/95b922c483bf6ff0a03935ceb909cfea#page=3)

- **Zen 等（2025），强化学习分别做了两种搜索。** 图 6(a) 的绿色编码段取自 Goto，蓝色验证段由智能体搜索得到，同样用 1 个旗标、3 个双比特门。图 8(a)、(c) 则是智能体在稳定子仿真中**从头逐门搜索整条线路**的结果。模拟先统计旗标通过率，再用理想纠错和查表解码评估接收样本。对这个 Steane 态，Sycamore 网格方案比全连接方案的接受率略低、逻辑错误率略高，两者在低噪声区都呈 \(O(p^2)\)。IBMQ Tokyo 面板对应五比特码。论文另列的 Steane heavy-hex 示例给了两个辅助位置，因此单辅助比特的结论有布局条件。候选所列预印本 v1 把线路与曲线放在同一张图 7，期刊版将两者分开。 [期刊版图 6](https://journals.aps.org/prx/pdf/10.1103/gqpr-dgz7#page=11) · [图 8](https://journals.aps.org/prx/pdf/10.1103/gqpr-dgz7#page=13) · [图 21](https://journals.aps.org/prx/pdf/10.1103/gqpr-dgz7#page=31) · [heavy-hex 线路](https://journals.aps.org/prx/pdf/10.1103/gqpr-dgz7#page=32) · [预印本 v1 图 7](https://arxiv.org/pdf/2402.17761v1#page=12)

- **Peham 等（2025）与 Schmid 等（2025），布尔可满足性求解的两项工作。** Peham 等用 SAT／SMT 和启发式方法分别综合 CSS 态的编码和后选择验证。其图 4 的 Steane 八门编码加三门验证明确引自 **Goto**。Schmid 等把 Heußen 等提出的条件恢复思路自动化，用 SAT 搜索触发后的测量与恢复。其表 I 的 Steane 行每次执行一次 3-CNOT 验证，触发时再执行一次 3-CNOT 测量并按结果恢复。该方法针对 \(d<5\) 的 CSS 码，电路级去极化仿真呈二次逻辑错误率。 [Peham 等，图 4](https://journals.aps.org/prxquantum/pdf/10.1103/PRXQuantum.6.020330#page=5) · [Schmid 等，图 2](https://arxiv.org/pdf/2501.05527#page=3) · [表 I 与图 4](https://arxiv.org/pdf/2501.05527#page=6)

- **Forlivesi 与 Amaro（2026 年预印本 v2），在误差传播源头布置旗标。** 作者对 CSS 编码器逐比特构造旗标子线路，并枚举验证 Steane 实例的单故障。自己的 Steane 线路用 **15 个 CNOT、3 次旗标测量**，假设可快速复位并复用辅助比特，同时只占 **8 个物理比特**。在包含空闲噪声的电路级模拟中，\(p=10^{-3}\) 时接受率为 97.83%–97.84%，逻辑错误率为 \((2.7–2.9)\times10^{-5}\)。表中 11-CNOT 一栏是前人基准。 [原论文表 1，第 2 页](https://arxiv.org/pdf/2508.14200v2#page=2)

**无警报保证的边界有一个具体反例。** Heußen 等（2023）分析了用离子阱 Mølmer–Sørensen 门实现的单旗标线路。常规门位置的单故障下，旗标未触发时至多留下可纠正的权重 1 误差。扩展到串扰模型后，一次 \(X_3X_5\) 串扰事件却能留下不可纠正的双比特 \(X\) 错误，同时旗标保持安静。因此，判断实际设备上的一次漏报能否纠正，要看该故障机制是否包含在线路验证所用的模型中。 [Heußen 等，图 7](https://journals.aps.org/pra/pdf/10.1103/PhysRevA.107.042422#page=8) · [串扰反例，第 9 页](https://journals.aps.org/pra/pdf/10.1103/PhysRevA.107.042422#page=9)