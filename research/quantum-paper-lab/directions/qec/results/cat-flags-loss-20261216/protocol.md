# 内层综合征记录丢失：预定条件

原文：[DiVincenzo、Shor、Smolin v3](https://arxiv.org/pdf/quant-ph/9706061v3)，第19页两层猫码、第24页注[36]及第V A节。沿用[旧对照](../../CAT_CAPACITY_COMPARISON.md)的原文、源包和作者/公开实现检索记录：未找到对应作者源码；不把本地实现称为作者算法。复用 cat_axes.py 核对过的 cat_capacity.py 联合Pauli概率与外码求和；不重复搜索其他码。

固定独立退极化 P(I)=F，P(X)=P(Y)=P(Z)=(1−F)/3；最大混合逻辑输入。内码坐标固定为 x₀、parity(z)，综合征 sᵢ=xᵢ xor x₀；标准Hadamard交换X/Z；保留全部外层综合征，不按综合征纠错、换基或后选择。

主模型保留所有具体内层综合征。相同重量的具体综合征联合概率相同，因此仅保留重量的基线与完整记录精确等价。诊断枚举重量0…n−1的所有集合划分，各内块采用相同划分：n=3共5种、n=5共52种；包含全部遗忘。同组先按 C(n−1,w) 累加四项联合概率，再送外码。不同内块分组、按位纠错不在范围内。

主指标 R=(1−H(L|内记录,外综合征))/(nm)，阈值为R=0，报告带符号率；可达率下界取max(0,R)。内×外为3×5、5×3、5×5，论文阈值分别0.81112、0.80952、0.80944，出处依次注[36]、注[36]、第V A节。原五位小数容差固定为5e−6；不因诊断改动主模型完成状态。

预算：全部109个划分/码长组合，区间[0.75,1]二分44次，无训练、随机采样、拟合或选优。报告全部阈值、差值和是否落入原精度；匹配划分一律列出，不能据此推断作者使用该划分。固定F=0.25、0.75、0.81、论文阈值、0.9、1检查每个划分的条件熵及所有严格细化关系，H(粗记录)−H(细记录)不得低于−2e−12；这是有限点数值检查，理论依据是固定逻辑坐标下条件熵的凹性。另检查粗化阈值不低于完整记录阈值（容差2e−12）。

复跑（qec目录，Python3.11兼容标准库）：

```sh
python3 -B scripts/cat_flags_loss.py --output results/cat-flags-loss-20261216/metrics.json
python3 -B -m unittest discover -s tests -p test_cat_flags_loss.py
```

输出确定性UTF8 LF的metrics.json和comparison.csv，不含耗时或机器路径。run.json由正式运行记录保存；本程序不生成它。依赖已有scripts/cat_capacity.py、scripts/cat_axes.py及results/cat-capacity-20261214/reference.csv。详细限制见[对照报告](../../CAT_FLAGS_LOSS_COMPARISON.md)。
