# Fern 纯相位阈值与物理熵对照

[原文第 4–5 页](https://arxiv.org/pdf/quant-ph/0703258v3#page=4)表 IV 与 §IX。沿用[项目检索](../../FERN_ADAPTIVE_COMPARISON.md)，未确认作者计算源码。纯相位 (0,0,p) 与独立 X、Z 翻转 (p−p²,p²,p−p²) 的共同阈值印数为 10.963%，物理熵为 0.4988、0.9976 比特。按半末位 ±0.0005 个百分点和 ±0.00005 比特判断三项是否存在共同取值。p 为代入条件，只核对印数的一致性。

单轴平均条件逻辑熵 0.5 比特是有限层诊断。一级和二级按八综合征与逻辑奇偶性穷举，以 55 次二分及机器精度为限。两级与表 IV 的既有容差均为 5×10⁻⁹ 个百分点。沿用第 0–3 级归档和第 4–7 级抽样记录作参照，保留后者的原始标准误。无训练、新增随机抽样或择优。表 III 的相关噪声及无穷层根均不在本次计算范围。

在纠错方向目录使用 Python 3.11 标准库运行。

```sh
python3 -B scripts/fern_phase.py --output replay/fern-phase/metrics.json
python3 -B -m unittest discover -s tests -p 'test_fern_phase*.py'
```
