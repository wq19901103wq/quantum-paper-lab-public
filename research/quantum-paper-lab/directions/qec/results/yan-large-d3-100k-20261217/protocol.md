# Yan 等图 3a 的 Large 3D-CNN，码距 3、训练 10 万条

先固定图格、模型与判断规则，再开始训练。图 3a 只画了 Large。旧的 Small（16、32、4 通道，129,161 参数）保留为独立运行，禁止加载其权重、混合种子或填入本图。

- [出版版第 7 页](https://raw.githubusercontent.com/mlresearch/v306/main/assets/yan26g/yan26g.pdf#page=7)图 3a 左上角第一个蓝方块。主指标为每条样本发生逻辑错误的百分比。三次独立初始化全部纳入，报均值、最小值与最大值，同批 MWPM 只计一次。图上四个读数依次约为 1.8447%、1.7960%、1.9020% 和 1.6600%。按 PDF 矢量图对数轴换算，y=166.108845 和 71.367 分别为 1.4% 和 2%，四处 y 分别为 92.842182、99.944、99.944−0.37422×40.685637 和 120.861。读图允许上下各 0.5 个坐标单位，另列数值差。
- [第 18 页表 5](https://raw.githubusercontent.com/mlresearch/v306/main/assets/yan26g/yan26g.pdf#page=18)与[作者代码](https://github.com/GrahamYan/QEC-neural-decoder-benchmark/tree/aeca633b4c30022193dfe1b18a41e860d3496b87)逐层定义一致。比例 1，输入 24 个探测事件映射为两通道 4×4×4。通道 32、64、8，膨胀率 1、2、3，分类器 512→128→1，共 513,553 个可训练参数。残差块 dropout 为 0.1，分类头为 0.5。表 11 统一写 0.1，此处采用表 5 与作者实际构造函数共同指定的值。表 9 的 Small 参数量不作为目标。
- 第 24 页附录 D.1。Stim 旋转表面码 memory-Z，码距和轮数均为 3。Clifford 后、复位后、每轮之前和测量之前均取 p=0.005，逐项沿用作者生成函数。PyMatching 使用分解超边的探测器错误模型。训练集 100,000 条、作者用来选轮次的测试集 50,000 条，固定本地数据种子 20261102、20261103，初始化种子 17、29、43。另取 20261104 的 50,000 条独立最终测试，仅作补充。原始种子和逐次预测未公开。
- AdamW，权重衰减 0.001，峰值学习率 0.0005，预热 5 轮，余弦衰减至第 80 轮，最低 0.000001。BCEWithLogitsLoss，梯度范数裁剪为 1。每批 16,384，不拆分批归一化，累积两批。每轮 7 批、4 次更新，最后一个不足两批的梯度仍除以 2。按作者 train_decoder 逐轮用测试集准确率提升至少 0.00001 更新最佳模型。至少 100 轮，此后连续 10 轮无改善即停，最多 150 轮。作者未公开原图日志，沿用其公开选模规则，不能将选模集当成独立泛化结果。
- 三次共享测试样本，不将分母放大为 15 万。图上均值与 MWPM 的描述性相容范围分别取 3×100×√(2q(1−q)/50000) 个百分点加上读图误差，q 为对应原图值除以 100。此为本地同规模抽样参照，忽略训练波动，不能作为显著性检验。误差棒两端和独立测试另列。需完整三次、训练条件吻合、主均值及基线均在范围内，才报告该图格相容。未完成不判定，不从三次中挑最优种子。
- 沿用项目环境的 PyTorch 2.5.1，使用 Metal 后端、FP32、单设备。只在另取样本上做前向、反向和断点恢复测试。正式运行从头初始化，保留 CPU 与设备随机状态、优化器、最新及最佳参数。不同设备的舍入和随机序列可不同。

## 本地环境和复跑

[正式训练配置](signature.json)记录脚本、作者代码和样本的摘要。作者 requirements.txt 要求 PyTorch 2.9.1、NumPy 2.2.6、SciPy 1.15.3。本次用项目环境中的 2.5.1、1.26.4、1.12.0，Stim 1.16.0 和 Brevitas 0.12.1 与作者相同，另用 PyMatching 2.4.0。训练器用单设备、零个数据加载子进程。逐层核对、单轮参数对照和续训测试限于当前环境，不能证明不同设备和库版本产生完全相同的训练序列。

在量子纠错目录运行。先按项目依赖建立 Python 3.11 环境，另装 brevitas==0.12.1。将作者仓库检出到独立目录。下面的训练命令写入新目录，使用原目录重复执行时会核对配置并从最后一个完整轮次继续。无 Metal 的设备可改用 --device cpu 并指定另一个新目录。

```sh
git clone https://github.com/GrahamYan/QEC-neural-decoder-benchmark.git replay/yan-source
git -C replay/yan-source checkout --detach aeca633b4c30022193dfe1b18a41e860d3496b87
export QEC_AUTHOR_SOURCE="$PWD/replay/yan-source"
python3 -B -m pytest -q tests/test_author_neural.py tests/test_train_yan_large.py tests/test_yan_large_compare.py
python3 -B scripts/train_yan_large.py --source "$QEC_AUTHOR_SOURCE" --output replay/yan-large --device mps
python3 -B scripts/yan_large_compare.py --data replay/yan-large --check-raw --output replay/yan-comparison/metrics.json
```

最后一步需要三组完整记录。先按轮次复核选模和早停，再从每组的预测、标签与匹配结果重算配对计数。脚本拒绝用缺少种子、不同架构或不同数据的记录做图 3a 对照。
