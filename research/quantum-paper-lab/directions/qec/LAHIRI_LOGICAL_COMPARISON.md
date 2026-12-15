# 从校验矩阵构造有序逻辑基

16个预设规范均未得到论文目标。汉明距离为2–9。它们与 Bravyi 基在商空间双向可逆，读数差由换基准确预测。这里只完成确定性逻辑基诊断，未复现表 I 标签，不提高原有达标等级。

原文目标为 [Lahiri 2611.18504v2 表 I，第6页](https://arxiv.org/pdf/2611.18504v2#page=6) 的 `010101000000`。固定[第21页](https://arxiv.org/pdf/2611.18504v2#page=21)30位 flip。[Bravyi 2308.07915v2 式(16)、表7](https://arxiv.org/pdf/2308.07915v2) 未加撇六位在前，读数 `010010000011`，相对论文 XOR 为 `000111000011`，相差5位。原文作者完整有序逻辑基尚未取得，不能据此认定论文标签有误。

沿用[已有对照](LAHIRI_GROSS_BASIS_COMPARISON.md)和[检索记录](LAHIRI_SEARCH_COMPARISON.md#后续怎样才算复现搜索)，复用 scripts/lahiri_gross_basis.py 的校验矩阵、Bravyi 算符、二元逆矩阵。FLIP 从 scripts/lahiri_gross.py 用 AST 读取，不导入 Stim，不重跑物理平移。未取得现成作者规范逻辑基算法。新增部分为标准 GF(2) RREF、核空间和商空间补基，不声称来自作者代码。知识索引沿用 arxiv:2611.18504、lahiri-gross-basis-comparison。

## 固定方法

[运行前协议](results/lahiri-logical-20261216/protocol.md)固定全部16候选及零容差。LR/RL 是列扫描的两块先后，ij/ji 是块内坐标遍历。left/right 决定主元与自由列扫描方向，X/Z 表示对偶化保留的那一组。物理坐标、检查矩阵和翻转始终不变，ji 仅等价于块内坐标遍历转置。每个候选独立按同一规则分别计算 ker(Hz)/row(Hx)、ker(Hx)/row(Hz)，从稳定子行空间起步，按核基顺序贪心补基。没有按读数重排。

设原始配对 P=XZᵀ，保留X时 Z'=P⁻ᵀZ，保留Z时 X'=P⁻¹X。新X、Z相对Bravyi的商坐标分别为 A=X Z_Bᵀ、B=Z X_Bᵀ。验证 ABᵀ=I、A与B可逆及双向代表元差落在稳定子行空间。两检查秩均66，商维数均12。所有候选的核、对偶、双向商空间和读数预测条件均成立。

## 全部结果

以下严格按预设顺序，Δ是不同位数，XOR保留全部差异。论文串和Bravyi串如上。CSV重复两参照，JSON另存从零起算的全部不同位置、144位逻辑算符及双向12×12变换矩阵。

|候选|本次读数|对论文XOR|Δ|对Bravyi XOR|Δ|
|---|---|---|---:|---|---:|
|LR-ij-left-X|011110011101|001011011101|7|001100011110|6|
|LR-ij-left-Z|011100001111|001001001111|6|001110001100|5|
|LR-ij-right-X|111100001110|101001001110|6|101110001101|7|
|LR-ij-right-Z|101110011110|111011011110|9|111100011101|8|
|LR-ji-left-X|011100001001|001001001001|4|001110001010|5|
|LR-ji-left-Z|101110000110|111011000110|7|111100000101|6|
|LR-ji-right-X|011000011101|001101011101|7|001010011110|6|
|LR-ji-right-Z|100100001110|110001001110|6|110110001101|7|
|RL-ij-left-X|011001001110|001100001110|5|001011001101|6|
|RL-ij-left-Z|000010110000|010111110000|6|010000110011|5|
|RL-ij-right-X|000011010000|010110010000|4|010001010011|5|
|RL-ij-right-Z|011100100110|001001100110|5|001110100101|6|
|RL-ji-left-X|110101010000|100000010000|2|100111010011|7|
|RL-ji-left-Z|111000101111|101101101111|9|101010101100|6|
|RL-ji-right-X|111101000111|101000000111|5|101111000100|6|
|RL-ji-right-Z|000010101011|010111101011|8|010000101000|3|

最小距离2是全部候选的描述统计，不作为事后选择出的作者基。候选集不涵盖所有可能规范，未知作者逻辑算符仍是限制。即使命中也不能证明作者采用该基。这里不训练、不评估搜索能力，也不更新旧线路资源、故障代价或论文完成状态。

## 程序与运行

[程序](scripts/lahiri_logical.py) · [测试](tests/test_lahiri_logical.py)。Python3.11兼容标准库，依赖两个已有脚本，无第三方包。qec目录执行：

```sh
python3 -B scripts/lahiri_logical.py --output "replay/lahiri-logical/metrics.json"
python3 -B -m unittest discover -s tests -p test_lahiri_logical.py
```

4项测试通过，覆盖小矩阵核空间穷举、非对称配对逆转置、RREF行顺序不变性及完整gross商空间关系。未重跑旧物理置换。输出metrics.json与comparison.csv均UTF8 LF。

[metrics.json](results/lahiri-logical-20261216/metrics.json) · [comparison.csv](results/lahiri-logical-20261216/comparison.csv) · [run.json](results/lahiri-logical-20261216/run.json) · [protocol.md](results/lahiri-logical-20261216/protocol.md)。
