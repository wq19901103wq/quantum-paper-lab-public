# 运行协议：Shor–Smolin 图 3 最优产率

## 目标与来源

核查既有 `SHOR_ORDER_COMPARISON.md` 的图框 f∈[0.8095,0.8150]、产率 10⁻⁶…10⁻¹ 中，加入块长 k=8…14 与 k≥15 后，正产率上包络及两个切换点是否变化。原文采用 Shor 与 Smolin，*Quantum Error-Correcting Codes Need Not Completely Reveal the Error Syndrome*, arXiv:quant-ph/9604006v2（1996-04-12），第 11 页表 I 的双边 XOR 规则及第 13 页图 3；索引 `arxiv:quant-ph/9604006` 记录了版本和已读范围。图 3 图注在右边界标出 k=1…7。原图只给曲线，没有数值交点表。

## 模型、指标与基线

沿用 `scripts/shor_smolin.py`：k 个独立 Werner 态，Bell 概率 (f,(1−f)/3,(1−f)/3,(1−f)/3)，首对为源、其余为靶；按表 I 双边 XOR，只读靶振幅位并对未读出相位求迹。主指标为每个输入对产率 D(k,f)=(1−S(k,f))/k，S 是读出分支概率加权的源 Bell 态条件熵。k=1 直接散列是原文基线；k≥2 是同一原文方案的不同块长。这里不训练、不采样。

## 选取规则、预算与容差

在原图框内比较所有已计算曲线的正产率上包络；交点以相邻扫描格点变号后对原公式二分，保留 `SHOR_ORDER_COMPARISON.md` 的旧交点与原图折线判定。沿用旧比较的横向容差 2 EPS 单位（由图框映射约为 7.53×10⁻⁶ 的 f）；产率框下限 10⁻⁶。扫描预算为全框 20,000 个等距区间，每一 k 单独计算。有限扫描不排除未捕获切触根。

已有 `shor_tail.py` 的非正结论只覆盖其证明条件；不能据此直接宣称图框内无限尾部不改变上包络。本次对 k≥15 另作有限数值筛查，未由区间/单调界证明的区间一律标作未决。有限 k 的比较不能替代无限尾部证明。

## 复用与差异

复用 `shor_smolin.py` 的表 I 模型和 `shor_order.py` 的图框坐标、扫描和折线基准；`shor_tail.py` 仅作尾部证明范围的来源，不把其阈值根结论扩大为产率包络结论。作者代码检索记录与复用项目按 `catalog/knowledge.json` 的 `arxiv:quant-ph/9604006`、`shor-smolin-comparison`、`shor-order-comparison`、`shor-tail-comparison` 条目追溯；此任务不联网，且未发现可直接复用的作者图 3 数值产率代码。

复跑：在 `research/quantum-paper-lab/directions/qec/` 运行 `python3 -B scripts/shor_envelope.py --output results/shor-envelope-20261218/metrics.json`，再运行 `python3 -B -m unittest discover -s tests -p test_shor_envelope.py`。脚本同时写同目录 LF 换行的 `comparison.csv`。

## 追加的解析检查

保持原扫描预算和容差，利用已有的固定块长单调性对比每格左右端点。对 k≥41 另以二元熵的弦给出上界，并用分数和既定图框下缘比较。此补充检查不移动交点，不改变原逐点判定。
