# 图12固定协议

2026-12-15，运行前固定。来源：[BDSW v2 第41–42页图12、式(48)](https://arxiv.org/pdf/quant-ph/9604024v2#page=41)。沿用 [BDSW_HASHING_COMPARISON](../../BDSW_HASHING_COMPARISON.md) 的原文及作者程序检索记录：未检出对应作者实现。本次独立实现标准库有理数密度矩阵，不重做双向提纯。

模型：每槽ABC三比特；标签B时为 singlet_AB⊗I_C/2，标签C时为 singlet_AC⊗I_B/2。未知标签对Alice求经典混合；Bob、Charlie各持有自己的位置标签。主指标为AB、AC与W5/8的逐元素误差、Alice各标签条件边缘差、B→A保留率和保真度，目标分别0、0、0、1/2、1。标签完全丢失后不作选择，保真度应为5/8；不把这等同所有反向单向协议的最优产率。

严格一半：n=2,4，等权枚举所有恰有n/2个B标签的序列；独立参照：每槽公平独立标签。枚举4^n个AB Bell测量共同事件，报告完整共同分布、与W5/8张量积的总变差，以及全singlet概率；同时计算Alice所有标签的I/2张量积边缘。共同分布总变差严格大于零即显示两模型不同，不把严格一半输入当作独立Werner对。

所有矩阵、概率、差值用Fraction，容差0；CSV小数显示允许1e-12。无抽样、训练、拟合、选优和搜索；固定两种n及全部事件。补充局域混合检查f=0,1/8,1/4,1/2,5/8：以q=8f/5混合共享态和完全对称三比特子空间的归一化投影；后者边缘W0可由共同随机方向的三个同向纯态制备。由凸组合覆盖整个0≤f≤5/8。

D1(W5/8)=0只作原文对称扩张与不可克隆推论，不以有限枚举证明。D2沿用已归档DM四轮产率0.004570054897937239，读取原metrics并记录SHA256，不调用提纯计算；比较原下界0.00457。

在qec目录运行：
```sh
python3 -B scripts/bdsw_sharing.py --output "$TMPDIR/bdsw-sharing/metrics.json"
python3 -B -m unittest discover -s tests -p test_bdsw_sharing.py
```
输出metrics.json及同目录comparison.csv，UTF-8 LF。
