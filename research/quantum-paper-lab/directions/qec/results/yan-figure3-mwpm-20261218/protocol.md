# Yan 图 3 的 MWPM 灰虚线

按[出版版第 7 页图 3a、3b](https://raw.githubusercontent.com/mlresearch/v306/main/assets/yan26g/yan26g.pdf#page=7)及附录 D.1，使用[作者版本 aeca633 的 data.py 第 36–61 行](https://github.com/GrahamYan/QEC-neural-decoder-benchmark/blob/aeca633b4c30022193dfe1b18a41e860d3496b87/qec_decoder/data.py#L36-L61)的旋转表面码 Z 存储、轮数等于码距。沿用[作者实现检索](../../NEURAL_DECODERS_COMPARISON.md)与[图 3a 模型和基线](../yan-mlp-large-d5-100k-20261217/protocol.md)。每个 Clifford 门后、复位后、轮前数据位、测量前的噪声参数均为 0.005。用 Stim 分解检测器错误模型，再以 PyMatching 最小权完美匹配预测逻辑翻转。每个码距使用 50,000 条选模集，沿用本地数据种子 20261103。码距 3、5 从既有 Large MLP 的三次记录确认同一批 MWPM 计数，只计一次。码距 7、9 各新生成一批，未训练网络，没有选优。作者原始种子未知。独立测试集不代替选模集。

指标为逻辑错误率百分数，差值为本次减原图，单位为百分点。对每个码距，以图 3a 的主轴灰虚线为主比较，用图 3b 和 3a 右下角的局部放大图交叉核对。各面板按各自刻度及轴型，先算图值 q，再用上移半个 PDF 坐标单位的读数变化加 3√(2q(100−q)/50000) 为允许差，与前两码距一致。主图四个码距必须各自符合。重复画出的同一基线不增加样本数。此项不评判神经解码器。
