# Shor–Smolin 表 II 的共同最小产率反演

## 来源与复用范围

原文为 Shor 与 Smolin, *Quantum Error-Correcting Codes Need Not Completely Reveal the Error Syndrome*, arXiv:quant-ph/9604006v2 (1996-04-12)，PDF 第 11 页表 II、表 I；协议和递推见第 4–5 页。知识索引 `arxiv:quant-ph/9604006` 记录已读版本及范围。该目录已有 `scripts/shor_smolin.py`，按表 I 传播 Werner 输入的 Bell 标签并计算条件熵；已有 `SHOR_SMOLIN_COMPARISON.md` 和 `results/shor-smolin-20261217/protocol.md` 记录精度比较。知识索引与既有协议未记录已确认的作者代码，且本任务明确无需联网，故沿用本地递推，不另作代码来源推断。

## 模型、指标与基线

每块含 k 对独立 Werner 态，Bell 概率为 `(f,(1-f)/3,(1-f)/3,(1-f)/3)`。按表 I 做双边 XOR，测量靶振幅，求剩余源 Bell 标签的分支加权条件熵 `S(k,f)`。每输入对产率 `D_k(f)=(1-S(k,f))/k`。表 II 的 14 个四位小数是比较目标；旧绝对保真度容差固定为 `0.00005`，对应每项闭区间 `[f_table−0.00005, f_table+0.00005]`。

本分析把区间端点经单调递推反演为各块非负 `1−S` 及产率区间，并求一个对所有纳入行相同的常数 `D>0`，使每块的连续截断参数 `1−S` 能落在相应可行区间且满足 `1−S=kD`。另按原任务独立求所有行共用的每块产率 1−S>0。最大化同时满足的表行数；报告最佳公共 D 区间端点、最小不可相容实例和每块可行区间。k=1 是原文直接 hashing 基线，单独标示；`D=0` 是诊断零阈值基线。

## 求解规则与预算

直接计算各端点的产率，复用 `shor_smolin.conditional_entropy`。在浮点计算精度内检查端点和区间闭合；公共 D 的集合由全部行区间端点切分，统计正上端点覆盖数，选择行数最多的区间。并列时保留全部最佳区间。无随机抽样、训练或拟合；预算为 14 行各两次端点评估，零产率基线各二分 60 次，与既有阈值程序一致。不得调整旧容差以改善匹配。

该常数产率及连续截断参数是本次诊断参数化，不是论文声称的共享物理机制或作者选取规则。旧容差仅定义对表值的允许区间，不能证明原文内部精度或来源。模型公式的复用与原文式 (6)–(7) 的已知指标/归一化歧义见既有协议；本次仍以表 I 递推为准。

## 复跑

在 `research/quantum-paper-lab/directions/qec/` 执行：

```sh
python3 -B scripts/shor_yield_floor.py --output results/shor-yield-floor-20261218/metrics.json
python3 -B -m unittest discover -s tests -p test_shor_yield_floor.py
```
