# 广义 Shor 码完整 Pauli 信道协议

对象为 Fern、Kempe、Simić 与 Sastry，*Generalized Performance of Concatenated Quantum Codes — A Dynamical Systems Approach*，quant-ph/0409084v2，第 6 页 V.B（[原文 PDF](https://arxiv.org/pdf/quant-ph/0409084v2#page=6)）。沿用稳定来源 ID `arxiv:quant-ph/0409084`。既有 `fern_generalized.py`、`FERN_GENERALIZED_COMPARISON.md` 和 `fern-generalized-20261217` 只算两轴；本次在其基础上补全 Pauli 概率三轴及 `Y` 系数。

## 模型、方法和对照

输入单比特 Pauli 通道为 `(p_I,p_X,p_Y,p_Z)`，系数非负且和为 1，Bloch 特征值为 `x=1-2(p_Y+p_Z)`、`y=1-2(p_X+p_Z)`、`z=1-2(p_X+p_Y)`。物理基线取对角退极化线 `p_X=p_Y=p_Z=p/3`，即 `x=y=z=1-4p/3`。广义码包括位翻转多数块 `bf_a`、相位翻转多数块 `pf_b`，按 V.B 的 `(3,3),(5,5),(3,5)` 和原文九位表达式分别迭代；原文的印数 `(x_c,z_c)` 仍按既有方向解释，不把新增 Y 数值冒充原文数值。

每个多数纠错块通过独立错误类别的二项计数计算输出类别概率，保留同一物理位上的 X/Z 联合性；Pauli 乘法按忽略整体相位的 XOR 组合。块间独立。完整输出含 I/X/Y/Z 概率、归一性及其 Bloch `(x,y,z)`。双轴映射另由此前标量公式计算并对照完整递推产生的 X/Z，绝对差容限 `2e-12`。九位码再与 `scripts/rahn.py` 的既有两轴 Shor 递推核对。

主结果为各码 退极化输入线上能收敛到恒等通道的临界点、阈值两侧最终 Pauli 通道，以及原文四轴阈值比较。确定性迭代，无训练、随机采样或参数搜索；停止条件为最大 Bloch 分量差不超过 `1e-14`，最多 20000 步。先在纯 Z 或纯 X 错误输入上对相应坐标的不动点括根二分。退极化输入须两轴都成功，故临界 p 为 3(1−max(x_c,z_c))/4。递推后一般不再退极化，不对总错误率单独求不动点，阈值两侧取 `±1e-6`。将纯 Z 和纯 X 输入分别用于核对 x 和 z 的印数；不会把旧两轴求根计作新结果。原文四轴印数容限沿用 `5e-7`，差值为本次减原文；未印出的 Y 量只报告计算结果。

## 原文与实现检索

已读 `docs/AGENT_GUIDE.md`、知识索引 `catalog/knowledge.json` 与既有广义 Shor 协议和报告。索引来源为 quant-ph/0409084；现有 QEC 脚本没有作者代码可复用的记录。`fern_generalized.py` 提供两轴公式/阈值基线，`rahn.py` 提供九位递推的独立双轴核；二者均不提供完整 Pauli 相关性，因此 Pauli 类别计数独立实现。仅 Python 3 标准库。

复跑：`python3 -B scripts/fern_shor_channel.py --output "replay/fern-shor-channel/metrics.json"`；脚本在同目录生成 LF 的 `comparison.csv`。测试：`python3 -B -m unittest discover -s tests -p test_fern_shor_channel.py`。结果入口见 `results/fern-shor-channel-20261218/`。
