# Fern 与 Whaley 表 I 的 Pauli 轴重标诊断

原文为 [arXiv:0708.1597v3，第 2 页表 I](https://arxiv.org/pdf/0708.1597v3#page=2)，自级联定义见同页正文。沿用 [主比较](../../FERN_DOMINANT_COMPARISON.md) 的判据：完整保留全部综合征，取条件逻辑 Pauli 熵平均为 1 bit 的低噪声阈值；阈值按百分数报告，容差为 5×10⁻⁹ 个百分点。信道固定为各物理位独立、(pI,pX,pY,pZ)=(1−p−2×10⁻⁶,p,10⁻⁶,10⁻⁶)。

本次只研究 B 后验的坐标重标线索。逐个 B 综合征保留四元联合质量 (I,X,Y,Z)，按位翻转综合征重量 0、1、2 分三类。每类可独立选择六种 X/Y/Z 排列，共 6³=216 种；I 分量不动。分别接五位位翻转码 B、五位相位翻转码 P 或五比特完美码 F，总计 648 项。字串按输出 X、Y、Z 写来源，三行依重量排列。已知恢复 Pauli 仅平移逻辑标签。

[原文源包定位与基线](../fern-dominant-20261217/protocol.md)及[检索记录](../fern-whaley-20261217/protocol.md)已覆盖作者代码及可复用项目，未找到表 I 专用程序。沿用 [fern_dominant.py](../../scripts/fern_dominant.py) 的信道、综合征缩并、信息量、印数及容差，直接引用[散列、F、FF、BP、BPBP 和码序对照](../fern-dominant-20261217/comparison.csv)。单 B 对第一级 49.64614908%，本轮外码全部对第二级 49.66961385%。不以诊断替换主比较。

单线程有限求和，无训练、采样或拟合。对 49.669613845%、49.669613850%、49.669613855% 计算 (1−H) ln 2。双精度两端值所张区间与 ±10⁻¹⁵ nat 相交时，用 52 位 Decimal 复算两端。各外码另复算中点绝对值距最小值不超过 10⁻¹⁵ nat 的所有项及其端点。只计左正右负，按枚举顺序对每个有命中的外码取首例做割线法，最多五步，要求根在区间内且信息量绝对值低于 10⁻³⁴ nat。保护余量来自数值经验，未严格界定浮点误差，不能保证筛除项绝无漏判。范围限于重量类固定排列。

在 qec 目录用 Python 3.11 标准库运行，CSV 与 JSON 同目录，行尾 LF。

```sh
python3 -B scripts/fern_frames.py --output results/fern-frames-20261217/metrics.json
python3 -B -m unittest discover -s tests -p test_fern_frames.py
```
