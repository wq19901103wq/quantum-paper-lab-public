# Fern 表 III、IV 两码阈值差与有限级增益协议

## 原值、来源和范围

论文数直接取 Jesse Fern, *Correctable noise of quantum error correcting codes under adaptive concatenation*, arXiv:quant-ph/0703258v3（2008-02-27）第 4 页表 III、IV。版本与图表定位：[v3 PDF 第 4 页](https://arxiv.org/pdf/quant-ph/0703258v3#page=4)。表格完整原值沿用 `results/fern-table-print-20261218/printed.csv`（括号与末尾零均保留）。本分析不改表 III/IV 原有通过数，也不把第 7 级当作无穷级。

本地有限级数值与预算沿用 `results/fern-table-joint-20261218/metrics.json`，对应既有实现/抽样和比较方法见 `FERN_TABLE_JOINT_COMPARISON.md`、`FERN_ADAPTIVE_COMPARISON.md`；四项非自适应参考沿用 `results/fern-unoptimized-20261217/comparison.csv` 和 `FERN_UNOPTIMIZED_COMPARISON.md`。原文计算代码未确认；前置论文、作者代码及实现检索记录在 `FERN_ADAPTIVE_COMPARISON.md`。此处只做已归档结果的差值计算，不新增抽样或训练。

## 模型、基线、预算和选择

表 III 物理模型为独立退极化 Pauli 噪声 (p_X=p_Y=p_Z=p)；表 IV 为独立对称位相翻转，Pauli 概率为 (p_X=p_Z=p-p^2, p_Y=p^2)。两表的五比特码与 ([[7,1,3]]) Steane 码，有限级主指标是使综合征条件逻辑熵达到论文阈值（1 bit；表 IV Steane 单轴按既有实现定义）的物理阈值 (p)，单位百分数。表 III/IV 原文各自的 Unoptimized 行则是 Rahn 映射的非自适应迭代收敛边界，不是有限级条件熵判据，比较时仅作为对应表和对应码的参照。

预算按既有逐级记录读取，不重新分配：独立树用联合表的 budget，表 IV Steane 第 4–7 级从 `results/fern-steane-high-20261217/metrics.json` 补录 12 批及每个三级节点的七元组数，不把不同层或两码当成等预算；确定性格没有抽样预算。级别和对象预先固定为两表、五比特与 Steane、0–7 级及对应 Unoptimized；本报告计算五比特减 Steane 的逐表逐级差，以及 1–7 级减对应 Unoptimized 的差。零级两码共用同一未编码输入，虽按原表两列保留且逐格计数，不解读为码间优势。

## 比较口径与不确定度

所有数值以百分点表示。代码阈值差定义为 (p_{5}-p_{S})；有限级相对非自适应的增益定义为 (p_L-p_U)，负值表示有限级阈值较低。原文阈值印数的括号前主值沿用 Table Print 原判据；原值末位半格另计算，逐对把两边半格相加作为印刷分辨率界。抽样误差另列每边 (3SE)，合并半宽取 (3SE_1+3SE_2)，不假设抽样独立，也不以平方和合成。没有 SE 的确定性/迭代项记为 0，仅代表该输入没有归档抽样 SE，不意味着整体误差为零。只有印数之差大于合计印刷半宽、估计之差大于合计 3SE（均取绝对值）且两者同号时，才报告方向一致且可分辨。

无穷级按原表保留为原文信息；本任务不生成对应本地值或差值，不从第 7 级推断无穷级。此前 Table Print 的通过数和判定完全不由此报告重算或更改。

## 复跑

从 `research/quantum-paper-lab/directions/qec/` 运行，只使用 Python 3 标准库：

```sh
python3 -B scripts/fern_code_gap.py --output "$TMPDIR/fern-code-gap/metrics.json"
python3 -B -m unittest discover -s tests -p test_fern_code_gap.py
```

脚本读取上列四个归档输入，在 JSON 同目录写入 `comparison.csv`，使用 LF 行尾。
