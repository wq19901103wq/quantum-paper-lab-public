# Yan 等表 2 的时间卷积解码器需要多少次乘加？

**按作者程序实际输入的时间层数，四个码距的乘加数都比表 2 高。按论文表 6 所写的测量轮数计算，前三行回到印刷精度内。码距 9 仍多出 14,728,128 次乘加。** 这是资源模型的对照。没有测量硬件，也没有重新训练或评估剪枝后的准确率。

## 怎样找到差距

[出版版](https://raw.githubusercontent.com/mlresearch/v306/main/assets/yan26g/yan26g.pdf#page=8)第 8 页表 2 给出计算量和周期数。[按论文编号查 GitHub](https://github.com/search?q=%222605.12046%22+in%3Areadme&type=repositories)能找到[小型解码器](https://github.com/MohithMohan2004/qec-decoder)等引用项目，未从中取得表 2 的逐层配置。用[仓库名](https://github.com/search?q=%22QEC-neural-decoder-benchmark%22+in%3Areadme&type=repositories)核对出版版第 6 页给出的作者实现，主分支仍为 [aeca633](https://github.com/GrahamYan/QEC-neural-decoder-benchmark/tree/aeca633b4c30022193dfe1b18a41e860d3496b87)。沿用[表 9](NEURAL_DECODERS_COMPARISON.md)已对上的网络规格。

[表 6](https://raw.githubusercontent.com/mlresearch/v306/main/assets/yan26g/yan26g.pdf#page=19)按 S=rHW 计算位置数。作者的[映射函数](https://github.com/GrahamYan/QEC-neural-decoder-benchmark/blob/aeca633b4c30022193dfe1b18a41e860d3496b87/qec_decoder/data.py#L190-L249)从电路探测器坐标统计不同时间值。令测量轮数 r=d，四档实际得到 T=H=W=d+1。[前向计算](https://github.com/GrahamYan/QEC-neural-decoder-benchmark/blob/aeca633b4c30022193dfe1b18a41e860d3496b87/qec_decoder/models.py#L304-L357)把这 T 层全部送入网络。我们用钩子逐层读取输出形状，比较两种位置数，均保留完整的 H×W 网格。

## 表 2 的四行对照

按[附录 D.2](https://raw.githubusercontent.com/mlresearch/v306/main/assets/yan26g/yan26g.pdf#page=25)和[剪枝函数](https://github.com/GrahamYan/QEC-neural-decoder-benchmark/blob/aeca633b4c30022193dfe1b18a41e860d3496b87/qec_decoder/compression.py#L194-L224)，保护输出层，其余卷积和线性层全局剪枝。四个二维卷积、两个一维卷积和逐位置线性层的权重共 100c² 个，c 为 32 或 64。每个保留权重恰好用 S 次，末层的 2c 个权重只用一次。因此 MAC=保留权重数×S+2c。**对这个模型，改变剪枝在七层之间的分配不改变总乘加数**，但会改变逐层向上取整的周期数。这里计的是按掩码保留的权重，没有扣除量化后额外变零的权重或填充位置。

| d | 剪枝 | 原文 MAC | 作者程序形状 | 差值 | 按表 6 的 r 层 | 差值 | 由印刷精度反推的 S |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 3 | 80% | 983,000 | 1,310,784 | +327,784 | 983,104 | +104 | 48 |
| 5 | 70% | 5,500,000 | 6,635,584 | +1,135,584 | 5,529,664 | +29,664 | 178–180 |
| 7 | 80% | 36,700,000 | 41,943,168 | +5,243,168 | 36,700,288 | +288 | 448 |
| 9 | 80% | 59,000,000 | 81,920,128 | +22,920,128 | 73,728,128 | +14,728,128 | 720 |

表 2 末行写 59.0M，半个印刷单位是 50,000。在保留 81,920 个共享权重和 128 个输出权重时，只允许 S=720。作者程序为 1,000，表 6 为 900。720 可以写成 9×80，但无法由这一行反推出作者是否跳过了某些位置。没有按反推值改模型。

## 逐层取整能解释多少

[第 3.3 节](https://raw.githubusercontent.com/mlresearch/v306/main/assets/yan26g/yan26g.pdf#page=6)将每层乘加数除以并行度后向上取整，再将总和乘 1.1。表 13 的两种并行度分别为 84,022 和 211,507。七层分别取整比合并取整最多多 6 个周期。再单算受保护的输出层，得到下表外界。原值落入范围只表示未排除，不证明存在同时产生两列结果的掩码。

| d | 原文 VP1802 / VP1902 | 作者程序形状范围 | 按表 6 的 r 层范围 |
| ---: | --- | --- | --- |
| 3 | 20 / 10 | 18.7–25.3 / 8.8–15.4 | 14.3–20.9 / 6.6–13.2 |
| 5 | 75 / 35 | 88.0–94.6 / 36.3–42.9 | 73.7–80.3 / 30.8–37.4 |
| 7 | 486 / 195 | 551.1–557.7 / 220.0–226.6 | 481.8–488.4 / 192.5–199.1 |
| 9 | 779 / 314 | 1073.6–1080.2 / 427.9–434.5 | 966.9–973.5 / 385.0–391.6 |

码距 9 即使取 r 层，VP1902 的下界也比 314 高 71 个周期，逐层取整解释不了。第 4.3 节另提到 271 个综合周期，附录表 16 按复用缓冲区的增量推理列出 193+28+46=267 个周期。两处都没有用作表 2 的整次推理基准。仍需作者说明采用的逐层输入尺寸、跳零规则和剪枝掩码。其余架构、存储量与精度训练不在本次结果内。

[计算条件与复跑](results/yan-resources-20261215/protocol.md) · [实际形状](results/yan-resources-20261215/layers.json) · [差值](results/yan-resources-20261215/comparison.csv) · [代码](scripts/yan_resources.py) · [测试](tests/test_yan_resources.py)
