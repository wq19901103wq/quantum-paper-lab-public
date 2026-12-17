# Fern 第一版的特殊码与括号记法

[第一版第 4 页](https://arxiv.org/pdf/quant-ph/0703258v1#page=4)表 III、IV 的 Special code 栏各取第 0–3 级，保留未编码散列基线。该栏在[第二版](https://arxiv.org/pdf/quant-ph/0703258v2#page=4)和[第三版](https://arxiv.org/pdf/quant-ph/0703258v3#page=4)已删除。只比较这八个有限层阈值。另以三版均有的五比特完美码表 III 第三级检查同一格的写法变化，不计作特殊码或另一项独立仿真。

按第一版第 4 页右栏，先用 5 位位翻转码，再依次用两个 5 位相位翻转码。连续两层相位重复时保留全部综合征，等价于 25 位相位重复。故四级依次为 1×1、5×1、5×5、5×25。每物理位独立，表 III 的 (pX,pY,pZ) 为 (p,p,p)，表 IV 为 (p−p²,p²,p−p²)。求逻辑条件熵为 1 比特时的低噪声根，报告 100p。表 III 在 [0.06,0.07] 二分 44 次，表 IV 在 [0.10,0.12] 二分 52 次。无训练、拟合、抽样或择优。复用[退极化](../../FERN_DEPOLARIZING_COMPARISON.md)和[独立翻转](../../FERN_INDEPENDENT_COMPARISON.md)的求和程序。核对相同输入的旧数据，不把重算的基线另计成新成果。

八位小数印数绝对容差 0.000000005 个百分点。对表 III 第三级 6.368(1)% 沿用项目约定，以括号前值为中心，容差 0.0005 个百分点。差值取本次减原文。另列将括号作为下一位数字的差值，仅作记法诊断。三版都未找到对此记法的直接说明。保留第三版各项原判定。

在纠错目录用 Python 3.11 标准库执行。

```sh
python3 -B scripts/fern_special_v1.py --output replay/fern-special-v1/metrics.json
python3 -B -m unittest discover -s tests -p test_fern_special_v1.py
```
