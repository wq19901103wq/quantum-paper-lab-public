# 为什么 47 位以内没有距离 5 的候选码？

[Bravyi 与 Haah 附录 B](https://arxiv.org/pdf/1209.2426v1#page=11)用 49 个输入蒸馏一个魔态，低错率下输出错误从五阶开始。能否用更短的奇数长度得到同样的距离？在附录限定的构造内，答案是否定的。对所有奇数长度 n ≤ 47 的二元三重偶码，按式 (B1) 求得的距离上界是 **3**，与原文相同。这里没有对任意蒸馏协议给出下界。

[主仿真与成本比较](BRAVYI_HAAH_COMPARISON.md) · [事前约定与补充检验](results/bravyi-haah-20261214/classification-protocol.md) · [逐类结果](results/bravyi-haah-20261214/classification.json) · [计算代码](scripts/bravyi_haah_classification.py)

## 从长度 48 的分类覆盖所有子码

三重偶码 G₀ 的每个字的重量都是 8 的倍数。附录添加一行全 1 作为唯一的奇重行，式 (B1) 取 G₀ 的对偶码中最小的**奇数**重量。生成矩阵中出现零列就有距离 1。没有零列时，若三列异或为零，距离就是 3。

给任意候选码补零至 48 位，再扩充到某个不能继续扩充的三重偶码。按 [Betsumiya 与 Munemasa 的定理 29 和表 2](https://arxiv.org/pdf/1012.4134v3)，这样的极大码在坐标置换下恰有十类。对补零的位置先限制为零，再删除这些位置，得到的缩短码包含原候选码。子码的对偶包含大码的对偶，因而只需给缩短码找出一个重量 1 或 3 的对偶字。直接删列会保留本应排除的码字。

采用 [Betsumiya 的矩阵库](https://www.st.hirosaki-u.ac.jp/~betsumi/triply-even/)中标为极大的十个代表。脚本核对维数、全 1 字和全部码字的重量，用维数和重 8 字数区分这些代表。分类定理本身沿用文献结论。每类逐一缩短 48 个位置，保留全部 480 次结果，包括等价情形。原文只给上界，以下次数是本次统计。

| 48 位原码 | 缩短一位后 d = 1 | 缩短一位后 d = 3 |
| --- | ---: | ---: |
| 维数 9 的三角图码 | 3 | 45 |
| 维数 13 的七类 | 0 | 336 |
| 维数 14、15 的两类 | 0 | 96 |
| 合计 | 3 | 477 |

## 更短的奇数长度

缩短后，对偶字投影到保留位置可能变成偶重。为避免假设距离随缩短单调变化，另取保留位置的二元掩码 m。若原码有一个重 2 或 4 的对偶字与 m 相交于奇数位，它在保留位置的投影就是重 1 或 3 的对偶字。

十个极大码都含全 1 字，因此每个对偶字的重量都为偶数。若按补零位置判断交数，交数为奇数就意味着保留位置的交数也为奇数，投影不可能是零向量。

在九类中，这些低重对偶字张成的空间包含全 1 字。任何奇重 m 与全 1 字内积为 1，必与至少一个低重对偶字内积为 1。初算发现维数 9 的三角图码不满足这个充分条件。其低重空间秩为 38，正交补的维数为 10，恰有 512 个奇重掩码需要另算。

| 保留位数 | 9 | 21 | 23 | 25 | 27 | 39 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 余下的掩码数 | 10 | 120 | 126 | 126 | 120 | 10 |

这 512 个缩短码全部有零列，距离均为 1。[独立测试](tests/test_bravyi_haah_classification.py)还逐一筛选原三角图码的全部码字，直接检查是否有保留位始终为零。所有运算都在二元域上完成，无拟合或容差。

## 复算

在本目录用 Python 3.10 或更新版本运行，只需标准库。脚本保留上述十个代表的生成矩阵数值。加上可选的原始文件时，先比对 SHA-256 及每一行。

```sh
python3 scripts/bravyi_haah_classification.py | cmp - results/bravyi-haah-20261214/classification.json
python3 -m unittest discover -s tests -p test_bravyi_haah_classification.py
curl -fsSL https://www.st.hirosaki-u.ac.jp/~betsumi/triply-even/generatormatrices.txt -o generatormatrices.txt
python3 scripts/bravyi_haah_classification.py --author-file generatormatrices.txt
```
