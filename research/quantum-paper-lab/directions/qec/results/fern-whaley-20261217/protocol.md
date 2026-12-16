# Fern 与 Whaley 表 III 的判定范围

按 [arXiv:0708.1597v3，第 5 页](https://arxiv.org/pdf/0708.1597v3#page=5)逐格比较。论文于 2008 年 12 月 19 日以 [Lower bounds on the nonzero capacity of Pauli channels](https://doi.org/10.1103/PhysRevA.78.062335) 发表。数值取自预印本。三列依次为退极化 (p,p,p)、独立位相翻转 (p−p²,p²,p−p²) 和双 Pauli (p,0,p)，括号内是 X、Y、Z 概率。

在 n=1…9 的位翻转重复码上，以全部综合征为条件求逻辑 Pauli 熵的加权平均，取熵等于一比特的低噪声根。n=1 为散列基线。无限长一行单按第 7 页命题 3 取非平凡临界根。三列都保留全部行，分别比较有限码长的最高阈值。无训练、随机抽样或筛选。表中 p 以百分数给出，30 格均取末位半单位，即绝对差不超过 0.000000005 个百分点。级联码和蒙特卡洛结果单独看待。

按作者、信道和预印本编号检索 GitHub，未确认同版作者实现。[Channel-Capacity](https://github.com/avantikaag03/Channel-Capacity) 研究更广的稳定子码，已有的 [猫码程序](../../scripts/cat_capacity.py) 可直接核对退极化情形。未引入外部代码。
