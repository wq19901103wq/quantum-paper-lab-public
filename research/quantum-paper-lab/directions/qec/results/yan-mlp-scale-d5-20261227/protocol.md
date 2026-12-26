# 图 3a 在码距 5 扩大训练集后的错误率

2026-12-27，训练前约定。先从 AI 方向再从全部 46 篇部分复现中查找只差一项、资料齐全的论文。最接近的 Schuld 表 II 仍缺特征处理顺序、标准化范围和 1,000 次划分设置。[Quantum Inspire](https://quantum-inspire-examples.readthedocs.io/en/latest/notebooks_action_needed/classifier_example/classification_example3_4_features.html)增加了特征数，[Muten](https://ericardomuten.com/project/qdbc/)使用两条训练数据和一条测试数据，都未提供原设置。这里继续做有原图可比的 Yan 局部对照。

## 先定比较

[出版版第 7 页图 3a](https://raw.githubusercontent.com/mlresearch/v306/main/assets/yan26g/yan26g.pdf#page=7)，上排第二幅的前两个浅褐菱形。用 pdftocairo -f 7 -l 7 -svg 提取路径，在 y=166.108845 和 71.366819 之间按 1% 与 8% 作对数插值。十万条沿用[第一次读数](../yan-mlp-large-d5-100k-20261217/protocol.md)。五十万条均值的纵坐标取 74.206026+0.37422×130.764253，误差棒两端取 125.059156 和 125.059156−0.37422×9.051577。三次均值目标从 7.51669% 降至约 2.568%，后者范围约 2.462% 至 2.652%。共同 MWPM 虚线 1.370%，y=151.765741。保留坐标计算的尾数，不据本次结果修订。

1. 每档都要完成三次从头训练。沿用原判据，选模 LER 均值和同组 MWPM 均需在各自原图值 q 的半坐标单位读图误差加 3√(2q(100−q)/50000) 个百分点内。三次极值和独立集单列。保留 [CPU 分段十万条](../../NEURAL_DECODERS_COMPARISON.md)均值 8.92800%，同样数据下整批训练能否进入原容差是待检问题。
2. 相对排序单判。两档均值严格满足十万条 > 五十万条 > MWPM 才支持图示局部排序。用错误总数判平局。对同一输入先平均三个初始化的错误，再对五万条计算配对差和标准误。独立集不参与选轮。
3. 结合[码距 3](../../YAN_MLP_SCALE_COMPARISON.md)已归档的相同训练比较，只有码距 3 严格跨过匹配且码距 5 符合上述排序，才支持两档之间的码距差异。范围仅限两档和 Large MLP。千万级结构化网络的饱和、量化剪枝的精度和延迟仍未决。

## 条件和预算

已复核原文表 4、表 11、附录 D.1 和[作者仓库](https://github.com/GrahamYan/QEC-neural-decoder-benchmark/tree/aeca633b4c30022193dfe1b18a41e860d3496b87)，HEAD 未变。检索论文题名、仓库和模型未找到这两档的作者权重。复用其电路、模型、训练配置和学习率调度及本库的整批训练和评估。作者的旋转表面码 memory-Z，码距和轮数均 5，四处噪声均 0.005。120 个输入，宽 1,024，六个残差块，dropout 0.1，12,746,753 个参数。PyMatching 按分解后的检测器错误模型解码。训练、选模和独立测试种子为 20261102 至 20261104，后两组各 50,000 条，沿用早期码距 5 数据。两个规模分别生成训练集，不假定有共同前缀。

同一 Metal 设备、FP32，先五十万条再十万条。每档初始化 17、29、43。无搜索和预训练。AdamW，权重衰减 0.0001，预热 5 轮至 0.0005，余弦衰减至第 80 轮的 0.000001，BCEWithLogits，梯度裁剪 1。每批 16,384，累计两批更新，单独末批仍除以二。每轮分别更新 16、4 次。至少 100 轮，连续 10 轮选模准确率未提高 0.00001 停止，最多 150 轮。平手保留最早轮次。用选定权重重算选模和独立集。作者种子未知，库版本、运算设备及随机过程可能不同。扩样同时增加更新步数。沿用[码距 3 的环境与版本差异](../yan-mlp-scale-20261226/protocol.md)。

## 复跑

在 qec 目录中，QEC_AUTHOR_SOURCE 指向作者 aeca633 的完整仓库。依赖和设备见上方的码距 3 环境链接。第一条测试包含与作者原训练器的逐参数比较，第二条从头训练。第三条须有完整断点。最后一条只用归档预测和日志。训练中断时，先确认原进程已结束，在相同环境和输出目录重复第二条命令即可续跑，不删除锁文件。

```sh
python3 -B -m pytest -q tests/test_train_yan_scale.py tests/test_yan_scale.py
python3 -Bu scripts/train_yan_scale.py --distance 5 --device mps --source "$QEC_AUTHOR_SOURCE" --output replay/d5
python3 -B scripts/yan_scale.py --distance 5 --source "$QEC_AUTHOR_SOURCE" --data replay/d5 --out replay/d5-check
python3 -B scripts/yan_scale.py --distance 5 --out replay/d5-summary
```

不传 --distance 时仍为码距 3。两版程序对码距 3 公开归档的汇总结果一致。原码距 3 权重断点包含当次训练脚本的摘要，重放旧断点请在[当时版本](https://github.com/wq19901103wq/quantum-paper-lab-public/tree/93d8f18e35f056777a87ebf92428607f51fae3e3)执行原命令。请给两个码距使用不同的输出目录。
