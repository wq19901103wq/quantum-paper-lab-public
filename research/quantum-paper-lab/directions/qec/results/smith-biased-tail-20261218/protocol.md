# 固定相位翻转率的长码长排除协议

原文为 Smith 与 Smolin，arXiv:quant-ph/0604107v2 第 3 页。原文的 `m≈1/qz` 是近似尺度描述，不是逐个 qz 给出的最佳码长数值。此前本地固定 qz 扫描得到 qz=.01、.005 时 m=107、217，范围为 1..256；本次沿用其结果和同一判据，不重算 512 个根。

物理模型为独立 X/Z 翻转 `px=qx(1-qz), py=qx*qz, pz=qz(1-qx)`。主指标为固定 qz 时，各整数 m 的有符号率 `[1-HX-h2((1-(1-2qz)^m)/2)]/m` 的上侧 qx 零点，选择最大者。hashing 边界 `h2(qx)+h2(qz)=1` 是扫描起点基线；原文图 1 的固定噪声比路径与此处固定 qz 路径有别。无训练、抽样或外部资料。

实现检索沿用 [固定 qz 协议](../smith-biased-zero-20261218/protocol.md)：作者专用代码未确认；沿用 [有限扫描](../smith-biased-zero-20261218/metrics.json) 的最优码长和根。对照原有 `scripts/smith_asymptotic.py`、`scripts/smith_biased_zero.py`，沿用 [固定噪声比的分层思路](../../scripts/smith_length_bound.py)，本次固定 qz。只使用 Python 3.11 标准库。

## 集成复核时的修订

初版用根上方的速率比较，无法排除落在两者之间的更优根。浮点相消也使长码率的符号不可靠。现按存档根上下各 2×10⁻¹⁰ 夹住获选根，在下端逐一验证所有其他 m=1 至 399 的速率上界为负。对 400 和 401 分别求中心 36 层的下界与相位熵缺陷上界之比。要求两比和对应的双步增长下界均严格大于 1。预算为每条路径 399 个有限长度，最优长度另做一次上端检查，再算两个奇偶起点。没有重新寻找根。

对数通过标准库 Decimal.ln 的正确舍入计算。仅对小于 exp(10⁵) 的正整数计算，精度为 50 位有效数字，乘以 10³⁶ 后取整并向两侧各扩 2 个整数单位，其余判断全用整数或分数。CSV 浮点值仅用于呈现上下界。达标只针对这两个固定路径，原文没有给这两条路径的逐项容差。

在 qec 目录运行

```sh
python3 -B scripts/smith_biased_tail.py --output results/smith-biased-tail-20261218/metrics.json
python3 -B -m unittest discover -s tests -p test_smith_biased_tail.py
```
