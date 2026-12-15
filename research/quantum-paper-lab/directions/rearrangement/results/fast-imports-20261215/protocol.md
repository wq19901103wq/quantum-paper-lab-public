# 条件装载与分配下界

[原文及代码检索范围](../../FAST_ASSEMBLY_COMPARISON.md) · [供给条件](../../FAST_LOADING_COMPARISON.md)。与原图一样取 1024 例。固定同心、同格距、独立装载，仅按 S≥10201 筛选，平均距离含不移动的目标。无训练、调参或按结果选样。原文的百万训练样本、288 GPU 小时和改进 auction 仍缺完整设置。

N=127²、M=101²。对给定装载总数 S，空格为从 N 个位置不放回抽取 N−S 个。设总体方差为 v=Σh²/N−(Σh/N)²，则 E[L|S]=(N−S)Σh/(NM)，Var(L|S)=S(N−S)v/((N−1)M²)。对 S 从 M 到 N 计算全部二项对数概率，减最大值归一化后用全方差公式汇总。种子 20261215 和 20261216 分别用于两端装载率。先抽条件总数，再抽空位。小阵列通过枚举及真实匹配交叉核对。

当 μ=E[L] 高于各自论文值加半末位 a，按 Cantelli 不等式，批均距离≤a 的概率至多为 V/(V+(μ−a)²)，V=Var(L)/1024。平均距离加 0.00005，最大距离加 0.005。仅为条件下尾界，不能把期望下界理解为单例绝对下限。CSV 保存原图减下界，报告为便于阅读列出下界减原图。

在 rearrangement 目录使用 Python 3.11 标准库运行。

```sh
python3 -B scripts/fast_imports.py --output replay/imports/metrics.json
python3 -B -m unittest discover -s tests -p test_fast_imports.py
```
