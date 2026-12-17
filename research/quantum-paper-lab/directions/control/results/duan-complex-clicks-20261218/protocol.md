# Duan–Kimble 复叠加态条件制备概率协议

## 来源与既有材料

原文为 L.-M. Duan、H. J. Kimble, “Efficient Engineering of Multiatom Entanglement through Single-Photon Detections,” *Phys. Rev. Lett.* 90, 253601 (2003)，第 3–4 页式 (5)、(6)；版本按已有记录为 arXiv:quant-ph/0301164v1。题目是式 (5)、(6) 的复叠加 Dicke 态制备。原文的目标保真度为 1；原文没有给本组复系数目标的数值成功概率，且只定性说明任意叠加态的成功率通常低于 Dicke 态。

按知识索引稳定 ID `duan-clicks-comparison` 阅读既有[点击概率比较](../../DUAN_CLICKS_COMPARISON.md)和[主对照](../../DUAN_COMPARISON.md)，沿用 `duan_clicks.py` 的对称子空间发射递推及物理光子旋转 R。原来的 `duan_dicke.py` 用 NumPy 求根；本次改为标准库 cmath 的 Durand–Kerner 求根，并用重建系数残差检查。未发现应替换的作者实现；本轮只按项目内已有论文、检索记录和实现复用，不联网。

## 模型、比较对象与指标

固定 N=2..10 九组目标，未归一系数为 `(j+1) exp[i(0.37j+0.19j²)]`，j=0..N。每次运行独立枚举全部 (2^N) 条 h/v 记录。沿用既有条件模型：初态为 N 个基态原子，已条件于 N 个不同脉冲各发射一个光子；均匀集体耦合、无损、无暗计数和多光子事件。对每条记录以未归一态范数平方作 Born 权重，再除以所有记录权重之和。所得制备概率仅是该发射条件下的条件概率，不是绝对成功率。

主要指标是指定全 h 记录的目标态保真度和发生概率。报告列出原文目标 1、实算及差值；逐项比较旧 `states.csv` 的物理相位与相位反转修正；并列不旋转 Dicke 设置和按实系数 GHZ 设计的全 h 概率及差值。除全 h 指定记录外，不从其它记录挑选结果。成功判据为 (|1-F|\le 10^{-10})，沿用既有阈值与相位约定，原写法不达标的偏差原样保留。概率归一、多项式重建与根残差均按 (10^{-10}) 判断。无训练、随机采样、前置搜索或预算优化；固定九组全部报告。

## 复跑

工作目录为 `research/quantum-paper-lab/directions/control`：

```sh
python3 -B scripts/duan_complex_clicks.py --output results/duan-complex-clicks-20261218/metrics.json
python3 -B -m unittest discover -s tests -p test_duan_complex_clicks.py
```

脚本同时写出同目录 `comparison.csv`，使用 LF 行尾。输入文件名均登记在 `metrics.json` 的 `inputs`。
