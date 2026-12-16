# Sivak 图 5c 的共同阈值能解释规模效应吗？

**接近最优时，码距从 13 到 15，原图的学习速度下降 5.536%，同轮仿真下降 4.780%。** 训练中段单靠调整共同阈值仍不能消除全部差距。 主窗口可拟合阈值下，式(8)的原图与本地均值都下降；倒数坐标的原图方向随阈值变化。本次没有重新拟合阈值，也不能认作作者筛选条件。

[原文v4](https://arxiv.org/pdf/2511.08493v4) · [正式图5](https://www.nature.com/articles/s41586-026-10759-2/figures/5) · [补充VI B式(8)](https://static-content.springer.com/esm/art%3A10.1038%2Fs41586-026-10759-2/MediaObjects/41586_2026_10759_MOESM1_ESM.pdf)。
按知识索引复用 [CUTOFF](SIVAK_CUTOFF_COMPARISON.md)、[SPEED](SIVAK_SPEED_COMPARISON.md) 的原文、原图及公开实现检索记录。网上核对[第三方 qec-sparse-exploration](https://github.com/InfiniData-Lab/qec-sparse-exploration/tree/0610fa04fb09ba3eb5d1031c2cd58e8b59497eb2)仍为同一版本，未取得原作者逐门配置。

先写[协议](results/sivak-transfer-20261216/protocol.md)再计算；十周期静态表面码、P30，沿用三个种子各 500 轮，新增训练、解码、采样均零。

发现方式是追查旧 CUTOFF 的 local_summary：它读取 SIZE 四轨迹固定窗口汇总，没有向本地迁移阈值。这里改读 [主中心表](results/rl-qec-speed-20261214/centres.csv) 和 [extended中心表](results/rl-qec-speed-20261214/extended/centres.csv)，使用 SPEED 的r0/r1/r2，不能与SIZE均值混称。

阈值直接读取 [旧metrics](results/sivak-cutoff-20261216/metrics.json) 未舍入区间；±10%为(0.6566288762831614,1.8254532986261292]，1%为(1.106970509013029,1.1152678301300156]与(1.261669221566605,1.2665606554128634]。保留各自eligible，按倒数x<c选择；每个断点本身及间隔内各算一次。式(8)与倒数用同轮，负速度保留。d13、15与全部r取八条交集；另算七码距28条交集，端点结果恰相同。

主区间的共同中心集合为130–180、140–180、150–180、160–180（步长10）。后两种仅4、3点，明确不足五点，不参加拟合。1%均为130–180六点。extended固定近优窗口为220–330十二点，不施加迁移阈值。

下表为d13→15的 s15/s13−1；差为本地减原图，单位百分点。范围仅含达到五点的阈值，非置信区间。

|条件|坐标|原图变化%|本地均值变化%|变化差|
|---|---|---:|---:|---:|
|主阈值±10%|式(8)|−3.299…−3.043|−7.456…−4.808|−4.412…−1.509|
|主阈值±10%|倒数|−0.328…+0.100|−6.865…−3.201|−6.964…−2.873|
|诊断1%|式(8)|−3.299|−4.808|−1.509|
|诊断1%|倒数|−0.328|−3.201|−2.873|
|extended固定|式(8)|−5.536|−4.780|+0.756|
|extended固定|倒数|−3.990|−3.290|+0.700|

纵轴保留100倍。

按协议的宽松“同方向且两端斜率各在±10%内”，式(8)所有可拟合阈值满足，倒数只有部分满足；不足五点者仍未达标。变化差范围均不含零，因此不能声称仅改变共同阈值就完全解决幅度差。extended本来已同向，无须靠阈值修正。[SIZE](SIVAK_SIZE_COMPARISON.md) 使用两组门灵敏度共四条轨迹，这里只有一组门灵敏度的三条轨迹。两次分析的方向不同，不能仅据此归因于阈值。

[comparison.csv](results/sivak-transfer-20261216/comparison.csv)列七码距四源斜率、均值及差；[metrics.json](results/sivak-transfer-20261216/metrics.json)存共同轮端点拟合、变化差、指纹与28条结果。阈值不舍入，汇总留10位小数。范围非概率；读图误差、单Ω实例及作者配置缺口仍在。

在 qec 目录用 Python 3.11 标准库复跑。

```sh
python3 -B scripts/sivak_transfer.py --output replay/sivak-transfer/metrics.json
python3 -B -m unittest discover -s tests -p test_sivak_transfer.py
```

四项测试通过，含手算、边界、交集及回归。[运行记录](results/sivak-transfer-20261216/run.json)。
