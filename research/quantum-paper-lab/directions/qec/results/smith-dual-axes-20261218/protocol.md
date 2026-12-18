# Smith 与 Smolin 图 1 双码基协议

## 来源与范围

对象为 Smith 与 Smolin, “Degenerate quantum codes for Pauli channels”, arXiv:quant-ph/0604107v2（2006-12-23），第 2 页重复码构造及速率式、第 3 页图 1 和图注：[PDF v2 第 2 页](https://arxiv.org/pdf/quant-ph/0604107v2#page=2)、[第 3 页图 1](https://arxiv.org/pdf/quant-ph/0604107v2#page=3)、[版本记录](https://arxiv.org/abs/quant-ph/0604107)。图注写 `qz/qx=9`，正文描述与图中 Z-cat 的 `.295` 阈值指向相反方向；本任务并列两种方向，不裁定或悄然改写原文。

按知识索引 `arxiv:quant-ph/0604107`、`smith-rates-comparison` 及既有 [图 1 报告](../../SMITH_RATES_COMPARISON.md)追查。已取得的可复用材料是本地 `scripts/smith_rates.py`、`results/smith-rates-20261217/reference.csv`（原图 766 顶点）和既有运行记录；其解析计算直接按原式互换比值。本轮沿用原图坐标、坐标标定与旧线宽容差，不把其 X-only 枚举当成本任务的 Pauli 级校验。索引与本地既有报告未登记作者仿真代码；该版本 arXiv 源包链接作为作者发布源码入口，本轮离线且未取得源包，故不声称已检查或复用作者程序。`smith_smolin.py` 是图 2 退极化模型，不适用于图 1 独立轴噪声。

## 模型、基线与指标

物理信道为每位独立 Pauli 通道，由互相独立的 X、Z 翻转参数 `qx,qz` 生成：`pI=(1-qx)(1-qz)`、`pX=qx(1-qz)`、`pY=qx*qz`、`pZ=(1-qx)qz`，总非恒等错误率 `p=qx+qz-qx*qz`。Z 基重复码用相邻 `ZZ` 稳定子读出 X 型错误综合征，并恢复为逻辑 I/X；逻辑 Z 为逐位 Z 指数的奇偶。X 基码由全局 Hadamard 作用于整套编码、稳定子和恢复得到：相邻 `XX` 读出 Z 型综合征，逻辑 X 是物理 X 奇偶。每个 Pauli 串独立枚举并累加到 `(syndrome, logical_X, logical_Z)` 联合分布；条件逻辑熵给出每物理位相干信息 `(1-H(XL|s)-H(ZL|s))/m`。码速率为其与零的较大者。

主对照沿用论文图 1 的 `max_{1≤m≤33}` 码率包络及 hashing 基线 `1-H2(qx)-H2(qz)`，比较原图 766 折点处两者与读图值的差。两种码基、两种方向（`qx/qz=9` 与 `qz/qx=9`）均分别计算；码基变换、噪声轴置换、逻辑 X/Z 标签置换分别记录。只有同时对物理信道和码执行全局 H 才是同一物理关系下的轴变换，单改标签不构成物理变换。

小码独立枚举预算为 `m=1,3,5,7` 各 `4^m` 个 Pauli 字符串，每一个错误以乘积概率加权，无随机抽样、训练或后选。选取规则固定为图 1 已有每个顶点的 p、比值和逐长度最大速率；阈值对 m=1..33 全扫并对速率零点二分 60 次，与原比较同规则。

## 容差与判定

沿用 [图 1 既有协议](../../results/smith-rates-20261217/protocol.md)：原图纵轴端点标定、三坐标单位半线宽 `9.97e-5` 速率作为逐点容差；最优阈值 `.295±.0005`，hashing 阈值须严格小于 `.274`。逐点通过数以 766 顶点为分母。原值来自既有参考 CSV 对 PDF v2 EPS 曲线的坐标读取，而非论文表格。小码枚举恒等关系以联合概率总和为 1、全局 Hadamard 对应关系和同一码率为判据；浮点容差在测试中声明。

## 离线运行

在 `research/quantum-paper-lab/directions/qec/` 使用 Python 3 标准库：

```sh
python3 -B scripts/smith_dual_axes.py --output replay/smith-dual-axes/metrics.json
python3 -B -m unittest discover -s tests -p test_smith_dual_axes.py
```

脚本按输出路径同目录写 LF `comparison.csv`。结果及本次比较说明位于 `results/smith-dual-axes-20261218/`，归档含 JSON 和 CSV。
