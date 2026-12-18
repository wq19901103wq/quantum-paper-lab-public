# 五对逻辑通道：图14–16

## 来源与复用范围

采用 Bennett、DiVincenzo、Smolin、Wootters, “Mixed-state entanglement and quantum error correction”, arXiv:quant-ph/9604024v2。相关材料为图14–16、表1、表3及式(73)；固定版本 PDF：[v2](https://arxiv.org/pdf/quant-ph/9604024v2)，表3和逻辑编码见 PDF 第58–67页，图16为第55页。沿用目录中 `BDSW_FIVE_COMPARISON.md`、`BDSW_ALICE_COMPARISON.md`、`BDSW_LOGICAL_COMPARISON.md` 的原文转录与源码检索结果；未确认作者可复用代码。复用本地 `bdsw_alice.encode(a, bit)`、`bdsw_logical.bob/matrix`、`bdsw_five.references()`、`bdsw_recovery` 的表格转录及 `bdsw_coherent` 的矩阵运算；本次新增物理线路到逻辑通道的连接，不以物理单对结果替代逻辑层。

## 模型、方法与比较条件

物理模型为五条物理线路，或全部理想，或指定一位有 Pauli 错误而其余四位理想；每条线路使用物理传态 Kraus 算符并按 Bell 读数正确纠正。输入逻辑两列使用 Alice 的 `encode(a, bit)`，即 (U_1^T)。Bob 执行图中解码后测出四位 (b)，从 2×2 子矩阵提取逻辑 Kraus 矩阵。表3用 (a\oplus b) 查找，随后按表1作 Pauli 校正；式(73)另外列出，作为标签顺序差异的对照。图14 固定 a=0；只有在验证单物理通道四个 Kraus 矩阵仅相差相位后才折叠 (4^5) 分支。图15从五对 Φ+ 的 Bob 半施加错误，按 ((A\otimes B)|\Phi\rangle=(I\otimes BA^T)|\Phi\rangle) 的矩阵恒等式构造双边操作和测量振幅，保留各逻辑读出振幅的 1/4 因子，并把输出作用到未知逻辑输入。图16以直接编码作为对照。

比较基线为原文表3和表1的固定方案；本地扩展为全16个 a 的振幅计算。无训练、无参数搜索，预算为逐项枚举无错及15种单物理 Pauli 错误。主判定覆盖三路各16行，含无错与15单错；每行要求目标逻辑读出唯一，正确恢复后的纠缠保真度为1，绝对容差 (10^{-12})。表1与式(73)结果分开记录；未恢复通道作为基线保留。全1024错误字仅为补充，不替代上述16种振幅检验。

## 结果记录与限制

真实运行的指标与自动生成的 `comparison.csv` 位于本目录，报告见 [`BDSW_FIVE_LINK_COMPARISON.md`](../../BDSW_FIVE_LINK_COMPARISON.md)。论文对图14–16给出协议结构及精确恢复目标，没有可直接逐行对照的独立保真度数表；数值目标1由图示完美逻辑传输条件推出。与论文逐项可比的表3读出标签、表1恢复及式(73)标签均分列报告。若 Pauli 资源的四个矩阵并非仅相差相位，主比较中止。相干例始终使用完整分支。

复跑（从 `research/quantum-paper-lab/directions/qec`）：

```sh
python3 -B scripts/bdsw_five_link.py --output "results/bdsw-five-link-20261218/metrics.json"
python3 -B -m unittest discover -s tests -p test_bdsw_five_link.py
```

仅依赖 Python 3 标准库；无需第三方包、网络或硬件。

## 补充的相干噪声对照

主比较按一个物理位有错、其余四位无错运行，每个位置的四种 Bell 读数都要保留到检验整体相位等价之后。图 15 先保留全部 a,b，逻辑传态在最后进行。原文没有给下面两个本地压力测试。它们检验把振幅提前换为概率、把固定的 a 与均匀平均混用的错误。按 I、X、Y、Z 的归一化 Bell 基比较 4×4 Choi 矩阵，误差上限 10⁻¹²。

令 P=−XIZZI，S=XZIZX。按实际图 18 编码列，P 对应逻辑 X，S 的特征值取决于 a 的最高位。取 exp[−iπP(I+S)/8]，图 16 的 a=0、8 纠缠保真度应为 0.5、1，平均后的 IX 元应为 +0.25i。另取在第 1、3、4 位分别作用 exp(−iπX/4)、exp(−iπZ/4)、exp(−iπZ/4)，图 16 平均 IX 元为 −0.25i。两例的图 15 传态前应给出图 16 的均匀平均，图 14 与图 15 传态后应相同且 IX 元为 0。不得用对角化后的信道作图 16 的输入。
