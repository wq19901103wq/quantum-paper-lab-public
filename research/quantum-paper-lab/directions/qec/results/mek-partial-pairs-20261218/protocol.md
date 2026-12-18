# MEK 表 I 同源兄弟部分配对协议

来源固定为 Meier、Eastin 与 Knill, *Magic-state distillation with the four-qubit code*, arXiv:1204.4221v1，§III（A 电路的接受与两个输出错误）、§IV 引理 IV.1（独立分块条件）、§V 表 I（AA 行）。版本链接：[v1 PDF](https://arxiv.org/pdf/1204.4221v1) · [v1 源包](https://arxiv.org/src/1204.4221v1)。知识索引稳定 ID 为 `arxiv:1204.4221`、`mek-comparison`、`mek-siblings-comparison`；沿[既有核对](../../MEK_SIBLINGS_COMPARISON.md)和[前缀成本分析](../../MEK_PREFIX_COST_COMPARISON.md)续做。离线沿用项目此前按题名及 MEK 检索 GitHub 未确认作者仿真代码的记录。复用本地 `mek_siblings.responses`、`first_pair_distribution`，底层为 `mek_repaired.enumerate_circuit` 和 `mek_postselection` 的 1,024 掩码理想电路响应；没有外部代码或数据。

## 固定条件与判据

物理模型为初始独立 Y 噪声、p=0.01、理想门与测量。父例程接受后，每个十位置块接收任意 k=0…5 对共享父例程的双输出，其余 10−2k 个位置来自不同父例程的单输出。枚举所有部分匹配；各位置不相关因子按第一轮兄弟输出的边际取值。传播未归一化联合概率，最后分别条件于各块接受；禁止先归一化局部概率再丢掉联合接受权重。

原指标为 AA 输出错误率；表 I 印刷值 7×10⁻⁶、成本 27.9、改善倍数 9.4（§V 表 I，p=0.01）。容差采用印刷一位有效数字的区间 [6.5,7.5)×10⁻⁶。分别报告两个输出、均值、接受率及误差差值。成本与改善倍数只作解释检验：给出丢弃未配对兄弟输出的调用成本和完全利用双输出的理想下界，不能把局部错误率直接当作整链成本。结果同时按是否违反引理 IV.1 的块内独立输入要求分类。无训练预算；确定性穷举，不择优替代原文方法。0 对与5对为回归端点。

按第一、第二轮接受率 a₁、a₂ 计算平均每个合格输出消耗的原始输入。跨块充分利用时为 25/(a₁a₂)，丢掉未成对位置的另一输出时为 5(10−k)/(a₁a₂)。改善倍数的分子按 mek_precision.pure_baselines 取满足两个输出误差中较差者的最短纯 B 序列成本。三列同时符合要求两个输出各在误差窗内、成本在 [27.85,27.95)、倍数在 [9.35,9.45)。不以印数替代任何一次实际接受率。

## 计算和复跑

对于 k 对，匹配数为  (10)!/((10−2k)!2^k k!) ；每个匹配穷举兄弟四态与未配对位置的独立错误位。仅保存各类极值、最近 7×10⁻⁶ 的匹配及窗口计数，完整枚举由脚本重跑。联合概率先累计后条件化。数值容差 1e−10；单测检查组合计数、配对和0/5对回归。

从 `research/quantum-paper-lab/directions/qec/` 执行：

```sh
python3 -B scripts/mek_partial_pairs.py --output "replay/mek-partial-pairs/metrics.json"
python3 -B -m unittest discover -s tests -p test_mek_partial_pairs.py
```

自动在 JSON 同目录写 LF 行尾 `comparison.csv`。依赖仅 Python 3 标准库和仓内上述脚本；不依赖第三方包、联网或硬件。

限制：同块共享父例程违反引理 IV.1 的互不重叠前提，故 k>0 是接线敏感性扩展。这个局部接线比较不自动定义整条递归资源消耗；成本是明确假设下的渐近估算，不代替表 I 全链重算。
