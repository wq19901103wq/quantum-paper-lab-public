# 图 18 两种恢复的逻辑纠缠保真度

**固定图 18 测量时，表 1 次序在 1/2 ≤ F < 1 的每个综合征上都唯一最大化成功概率。** 式 (73) 次序在其中 10 个综合征选错逻辑类。令 q=(1−F)/3，表 1 比式 (73) 多恢复的总概率为 **10q(F−q)³(F+q)**。两者仅在 F=1 相等，区间内没有反转。

## 原文能对照什么

Bennett、DiVincenzo、Smolin、Wootters，*Mixed State Entanglement and Quantum Error Correction*，Phys. Rev. A 54, 3824 (1996)。沿用 quant-ph/9604024v2 [表 1，第 24 页](https://arxiv.org/pdf/quant-ph/9604024v2#page=24)、[图 18、式 (73)、表 3，第 58–64 页](https://arxiv.org/pdf/quant-ph/9604024v2#page=58)。[五对报告](BDSW_FIVE_COMPARISON.md)记录门序和 EPP30.tex 第 2689–2704 行表 3 转录，[既有检索](BDSW_HASHING_COMPARISON.md)未确认作者程序。本次离线复用[全输入恢复归档](results/bdsw-recovery-20261215/comparison.csv)，只取 figure18。测试另用[逐门实现](scripts/bdsw_five.py)和表 3 复算。

|按 00、01、10、11 解读表 3 恢复位|原文纠错目标|本次无错 + 单错|本次减目标|
|---|---:|---:|---:|
|表 1 的 I、X、Z、Y|16|1 + 15|0|
|式 (73) 的 I、Z、X、Y|16|1 + 5|−10|

16 来自无错和五处各三种单错应全部恢复。6 是按相反次序执行所得。下述全区间比较为本地推导，无论文印数或对应差值。

## 从 1024 个输入到逻辑类

固定理想门、表 1 物理标签及图 18 自身的逻辑基。只变恢复指令的解释，不交换输入轴。归档 logical 已经施加表 1 恢复，按 I、X、Z、Y 编为 00、01、10、11 后与 recovery 异或，就得到恢复前首对标签。测量串 s 保留原偏移，无错对应 0001。按 s、首对标签 L 和非 I 对数 w 分组，每个 (s,L) 有 16 个输入。

五对独立 Werner 输入下，向量 c 的联合概率为 P(c)=Σ₍w=0…5₎ c_w F^(5−w)q^w。以下四种向量覆盖全部 64 格。记 A、B 为无错测量串的两种分布，C、D 为其余串的两种分布。

|向量|w=0|1|2|3|4|5|
|---|---:|---:|---:|---:|---:|---:|
|A|1|0|0|0|15|0|
|B|0|0|0|10|0|6|
|C|0|1|0|4|8|3|
|D|0|0|2|4|6|4|

|s|I|X|Z|Y|表 3 位|表 1 / 最大似然 (F<1)|式 (73)|
|---|---|---|---|---|---|---|---|
|0000|C|D|D|D|00|I|I|
|0001|A|B|B|B|00|I|I|
|0010|D|D|C|D|10|Z|X|
|0011|D|C|D|D|01|X|Z|
|0100|C|D|D|D|00|I|I|
|0101|D|C|D|D|01|X|Z|
|0110|C|D|D|D|00|I|I|
|0111|D|D|C|D|10|Z|X|
|1000|C|D|D|D|00|I|I|
|1001|D|D|C|D|10|Z|X|
|1010|D|D|C|D|10|Z|X|
|1011|D|D|D|C|11|Y|Y|
|1100|D|C|D|D|01|X|Z|
|1101|D|D|C|D|10|Z|X|
|1110|D|C|D|D|01|X|Z|
|1111|D|C|D|D|01|X|Z|

## 上界和全区间判定

恢复 L 恰好消去同类 Pauli，故纠缠保真度是各行所选格的联合概率之和。固定测量后，即使允许对保留比特施加任意依赖 s 的保迹量子通道，逐行最大值之和仍是上界。对该行恢复的 Kraus 算子 Kⱼ，逻辑 Pauli L 对应的成功因子为 Σⱼ|Tr(KⱼL)/2|²。四个因子非负，由 Pauli 正交性及 ΣⱼKⱼ†Kⱼ=I 可知其和为 1。因此该行贡献是四格概率的凸组合，选最大格的 Pauli 就能达到上界。

令 d=F−q，将 F=d+q 代入重量计数，逐行只需比较两种差。

- P(A)−P(B)=d³(d²+5dq+10q²)。
- P(C)−P(D)=qd³(d+2q)。

区间内 d≥1/3，第一式恒正，第二式仅在 F=1 为零。此时只有 0001 出现，必须恢复 I，其他 15 行四类均为零，任意选择都最优。两种次序的保真度均为 1。

表 1 选 A+15C，式 (73) 选 A+5C+10D。得到以下两个多项式。

- 表 1 与上界相同，Fe = F⁵ + 15F⁴q + 60F²q³ + 135Fq⁴ + 45q⁵。
- 式 (73) 的 Fe = F⁵ + 5F⁴q + 20F³q² + 60F²q³ + 115Fq⁴ + 55q⁵。

相减即 10[P(C)−P(D)]。例如 F=3/4 时分别为 71/108 和 439/972，差 50/243。该结论限独立 Werner 噪声和固定测量，不涉及更换编码、重新设计测量、后选或印刷码字换列。

## 复跑

在 directions/qec 下用 Python 3 标准库运行[脚本](scripts/bdsw_optimal_recovery.py)及[测试](tests/test_bdsw_optimal_recovery.py)。

```sh
python3 -B scripts/bdsw_optimal_recovery.py --output results/bdsw-optimal-recovery-20261218/metrics.json
python3 -B -m unittest discover -s tests -p test_bdsw_optimal_recovery.py
```

[协议](results/bdsw-optimal-recovery-20261218/protocol.md)固定全枚举和零容差。JSON 给出重量计数、分母 243 的 F 升幂分子和逐行选择。同目录 comparison.csv 使用 LF，I、X、Z、Y 列按重量 0–5 排列，ml_at_one 列出端点全部最优标签。
