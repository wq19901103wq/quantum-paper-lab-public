# 表 18 的两种经典解码基线

[Yan 等出版版表 18](https://raw.githubusercontent.com/mlresearch/v306/main/assets/yan26g/yan26g.pdf#page=32)给出 d=3、5 时置信传播 BP 的逻辑错误率 9.96%、23.64%，增加有序统计解码后 BP+OSD 为 2.05%、1.59%。按[附录 D.1](https://raw.githubusercontent.com/mlresearch/v306/main/assets/yan26g/yan26g.pdf#page=24)和[作者电路](https://github.com/GrahamYan/QEC-neural-decoder-benchmark/blob/aeca633b4c30022193dfe1b18a41e860d3496b87/qec_decoder/data.py#L36-L49)使用旋转表面码 Z 存储，轮数等于码距，Clifford 门后、复位后、每轮数据空闲和测量前四处概率均为 0.005。沿用[作者程序检索](../../NEURAL_DECODERS_COMPARISON.md)，该版本未找到 BP 配置。

每个码距三个种子，各 50,000 次测试。两种基线用同一批观测，逻辑翻转预测与实际不同计错，未收敛样本也计入。主指标为三次逻辑错误率的均值。差值以百分点计，本地减论文。以 0.005+300√[q(1−q)/150000] 个百分点作描述性比较范围，q 为本地错误比例，未估计作者抽样误差。残余综合征和配对差异另列。

本地使用未拆解的探测器错误模型，包括超边。BP 用并行乘积和更新，至多 2d 次，OSD 选组合搜索、阶数 2。作者没有给出这几项经典解码参数，文中的 d 和 2d 是神经网络的轮数。两种经典方法不需要训练，不择优。表 18 的神经网络训练及其 500 万样本预算不在本次比较内。
