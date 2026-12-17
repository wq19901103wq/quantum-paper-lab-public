# Yan 等图 3a 的 Large MLP，码距 5，训练 10 万条

[出版版第 7 页](https://raw.githubusercontent.com/mlresearch/v306/main/assets/yan26g/yan26g.pdf#page=7)图 3a 上排第二幅第一个浅褐色菱形（x=216.530262）。已重看原图、表 4、表 11、D.1 和[作者版本 aeca633](https://github.com/GrahamYan/QEC-neural-decoder-benchmark/tree/aeca633b4c30022193dfe1b18a41e860d3496b87)。沿用[本库的原文和开源实现检索](../../NEURAL_DECODERS_COMPARISON.md)。同一格的三次 Small MLP 初始化记录保留，不加载它们的权重。

三次 Large 初始化都纳入，按作者的选模集报告每次的逻辑错误率百分数、均值、最小值、最大值及同批 MWPM。原图均值约 7.516686%，最小 7.251970%，最大 7.804151%，MWPM 约 1.369998%。按 PDF 矢量坐标 y=166.108845 与 71.366819 对应 1% 与 8% 做对数插值，四点分别取 74.206026、75.839496、75.839496−0.37422×8.934324、151.765741。以本次减原图为差值，单位为百分点。沿用[同图 CNN 的判断规则](../yan-large-d3-100k-20261217/protocol.md)，均值和 MWPM 允许差分别取半个坐标单位读图误差加 3×√(2q(100−q)/50000)，q 是以百分数表示的原图值。三次共享样本，不增大分母。需按模型和预算完成全部三次，均值和 MWPM 同时进入范围才判该格描述性相容。误差棒范围、独立测试和与旧 Small 的比较单列。

按表 4 使用 120 个探测输入，隐藏宽度 1,024，6 个残差块，LayerNorm、GELU、dropout 0.1，单个输出，12,746,753 个参数。使用作者 Stim memory-Z 旋转表面码，码距与轮数均为 5，Clifford 后、复位后、每轮前与测量前四处噪声均为 0.005。沿用 20261102 至 20261104 三种数据种子，训练 10 万条，选模和独立测试各 5 万条，与[同码距 Small 的历史样本](../author-neural-d5-100k-20261216/records.json)按输入和标签的逐字节摘要核对。PyMatching 基线按作者分解超边的检测器错误模型计算，重复核对不增加样本量。

固定初始化 17、29、43，从头训练。按表 11 采用 AdamW，MLP 权重衰减 0.0001，初始预热 5 轮至 0.0005，余弦衰减至第 80 轮，最低 0.000001。BCEWithLogitsLoss，梯度裁剪范数 1，每批 16,384，累积两批，末批同样除以 2。每轮 4 次更新。按作者测试集准确率提升至少 0.00001 更新最优轮次，训练至少 100 轮，连续 10 轮未改善后停止，上限 150 轮。以选中权重另测独立集。

复用 scripts/run_author_neural.py。单个 CPU 线程，训练时在每个批次内按 512 条分段，按样本比例累积同一目标的梯度，不改变优化器更新次数。MLP 只有逐样本 LayerNorm。dropout 随机序列和浮点求和次序可能不同。作者未公开原始种子，库版本差异与同图 CNN 相同。中间 run.json 中写死的码距 3 和 Small 范围文字不用于判定，以模型配置、数据摘要与逐轮历史为准。

从项目根目录按以下命令运行。接续相同输出目录时加 --resume。

```sh
research/quantum-paper-lab/directions/qec/.venv/bin/python -Bu research/quantum-paper-lab/directions/qec/scripts/run_author_neural.py --source tmp/research-all/neural-benchmark --output replay/yan-mlp-d5 --models mlp --distance 5 --ratio 1 --seeds 17 29 43 --train-shots 100000 --test-shots 50000 --data-seed 20261102 --batch-size 16384 --microbatch 512 --eval-batch 1024 --epochs 100 --max-epochs 150 --threads 1
```

先依照[同图训练环境](../yan-large-d3-100k-20261217/protocol.md)准备作者版本。上面的 --source 替换为实际作者仓库目录。用本地训练输出、作者源码和权重复核时，从项目根目录运行下列第一条命令。第二条只需本仓库已归档的配置、逐轮记录和汇总计数。

```sh
research/quantum-paper-lab/directions/qec/.venv/bin/python -B research/quantum-paper-lab/directions/qec/scripts/yan_mlp_d5.py --data replay/yan-mlp-d5 --source tmp/research-all/neural-benchmark --output replay/yan-mlp-d5-check/metrics.json
python3 -B research/quantum-paper-lab/directions/qec/scripts/yan_mlp_d5.py --output replay/yan-mlp-d5-comparison/metrics.json
```

只保留三个初始化全部完成、逐轮学习率、选模及停止规则正确、两套预测和 MWPM 均可从权重及同批输入重算的记录。独立测试集不参与择优。历史 Small 和 Large 的选择集均值之差仅供跨规模参考。
