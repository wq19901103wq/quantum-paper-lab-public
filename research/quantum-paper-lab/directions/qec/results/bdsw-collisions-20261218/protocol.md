# BDSW 式 (46) 的有限长度检验

[Bennett 等 v2](https://arxiv.org/pdf/quant-ph/9604024v2#page=36) 第 36–37 页，§3.2.3，式 (46) 及图 10。沿用同版 PDF SHA-256 `425cdf3207761ede8d8e87d1b64194e9cbfa99dbf7007200d520f725096c9e3a` 和 EPP30.tex 第 1548–1676 行。文献、作者代码与可用实现沿用 [hashing 检索](../../BDSW_HASHING_COMPARISON.md) 和 [图 10 线路](../../BDSW_PARITY_COMPARISON.md)，没有识别出作者程序。复用 scripts/bdsw_parity.py 的位序、旋转和复振幅线路。

理想双边门，Bell 标签先相位后振幅。对每对初始不同的串，共用各轮独立的随机掩码。每轮选择首个非零位所在对作靶，对所选源实施 BXOR，计入相位反作用后丢弃靶。原指标要求 r 轮所测奇偶都一样，且剩余串仍不同。与原界 2⁻ʳ 比，任何一对超出即失败。单轮仅奇偶一致概率 1/2 为均匀全掩码基线，合并的轨迹不再贡献给主指标。

固定 n=2 至 5、r=1 至 n−1，遍历全部非零异或差与每轮所有掩码，以整数计路径、有理数比较，不抽样、不训练、不挑选结果。文中空掩码没有首个非零位，分开报告两种实现。全掩码方案对空掩码报告恒零并直接舍弃第一对，不利用额外测量信息，这是本地补充约定。另算空掩码重抽，均匀遍历所有非空掩码，单轮奇偶一致概率须相应调整。列每组最小值、最大值、达到极值的差串、最大值减原界及超限数。抽查四对线路的物理分支和剩余态，容差 10⁻¹²。有限检验不替代渐近证明。

在纠错目录运行 `python3 -B scripts/bdsw_collisions.py --output results/bdsw-collisions-20261218/metrics.json` 和 `python3 -B -m unittest discover -s tests -p test_bdsw_collisions.py`。
