# AlphaQubit：公开 Pauli+ 数据与网络训练诊断

本次重建论文的循环 Transformer，并读取作者公开 Pauli+ 数据。旧 `alphaqubit_ref.py` 是 GRU 草稿，不是 AlphaQubit；新实现见 [alphaqubit_model.py](scripts/alphaqubit_model.py)。当前运行是从零训练的有限诊断，尚未完成论文的 SI1000 预训练、Pauli+ 微调与配套基线。

来源为 [Nature 正文与 Methods](https://www.nature.com/articles/s41586-024-08148-8)、[公开全文](https://pmc.ncbi.nlm.nih.gov/articles/PMC11602728/)、补充材料和 [作者数据说明](https://storage.googleapis.com/gdm-qec/README)。此前将数据写成“未公开/无法取得”不准确：Google Cloud Storage 的公开地址可直接读取，GitHub 同名仓库不存在不代表数据不存在。网络源码和预训练权重仍未取得。

## 运行前的比较约定

| 项目 | 论文 | 本次诊断 |
| --- | --- | --- |
| 物理模型/输入 | XZZX/CZ 表面码；SI1000 预训练后在 Pauli+ 上微调；含软读出与泄漏信息 | 原 Pauli+ 数据，d=3、25 轮；未用通用 CSS/CX Stim 电路替代 |
| 方法 | 循环 Transformer，每稳定子保留状态；空间注意力和扩张卷积；多逻辑线读出 | 按 Methods/ED8 重建 PyTorch 网络，完整 scaling 尺寸，5,393,346 参数 |
| 主指标 | 每轮逻辑错误率 LEPR；原始逻辑观测的错误率 | 原标签 0 的每 shot 错误率 q，并换算 `(1−(1−2q)^(1/25))/2`；保留 Wilson 95% 区间 |
| 基线 | MWPM、相关 MWPM，另有模拟与模拟读出条件比较 | 匹配 Pauli+ 噪声的 DEM、相关解码及模拟读出基线尚缺；全零预测只作本地诊断 |
| 数据/预算 | 预训练最多 25 亿条；Pauli+ 每码距 1 亿训练、500 万测试；最多 10 epochs、15 seeds | 原 train/eval/test 第一分片前 4096/1024/2048 条；1024 updates、batch=8、单 seed |
| 训练 | Lion；β₂=.95；非 bias 衰减 1e−7；10000 步预热；辅助损失 .01；按阶段设置 LR/EMA | 复用 Google Lion；LR=1e−4、100 步预热、余弦降至 .1 倍；EMA 更新率 .01；无预训练 |
| 选择规则 | 预训练按 EMA 开发集 LER、微调按开发集 BCE 选择 | 初始状态及每 256 步用 1024 条开发集 BCE 选择 EMA；选定后才读取测试集 |

论文 d=11 的硬读出 LEPR 约 9×10⁻⁶、相关/无相关 MWPM 约 1.2×10⁻⁵/4.1×10⁻⁵，不能与本次 d=3 短训练直接比较。取得原数据和原尺寸网络不等于完成原训练预算。

## 数据约定及中间变量

每条输入为 `[26,8,4]`，前 25 行是循环、最后一行是终止测量；四特征依次是 measurement、detector、measurement_leakage、detector_leakage。作者标签 `[3]` 保留原顺序。d=3 原坐标按 `[y,x]` 排列，逻辑标签沿 y 递减；邻接标签异或与终端相应稳定子奇偶逐条一致。

终端有效稳定子索引为 1/3/4/6，其余 0/2/5/7 复制前一轮读出，不是独立终端测量；送入网络前将后者掩蔽。有效终端 leakage=1 是观测值，不能误当缺失值。三个数据前缀的奇偶不一致数均为 0。

| 作者分片前缀 | 条数 | 标签 0 为 1 的比例 | detector 均值 | 有效终端 leakage=1 比例 |
| --- | ---: | ---: | ---: | ---: |
| train | 4096 | .348388672 | .069809958 | .005432129 |
| eval | 1024 | .347656250 | .069381811 | .006835938 |
| test | 2048 | .354492188 | .068885662 | .005859375 |

这些是确定的分片前缀，不是论文随机抽取的训练子集。下载清单记录 URL、ETag、前缀选择与 SHA-256；数据位于完整工作区 `tmp/research-all/alphaqubit-data/`。TensorFlow-free 读取器逐 record 检查 TFRecord CRC，并解析 TensorProto；不下载整个数 GB 的分片。划分保持作者 train/eval/test 独立文件，未按测试表现重新选择数据。

## 重建细节与未明确的设置

![每轮嵌入当前测量并与上一轮状态合并。注意力、门控前馈层与扩张卷积更新各稳定子表示，状态传给下一轮。终测边界输入经掩蔽后参与最终更新，读出头由此预测逻辑翻转。](figures/alphaqubit-comparison.svg)

- 隐状态与嵌入按 `(state+embedding)/sqrt(2)` 合并；每块有多头注意力、GEGLU 和 3 个扩张残差卷积。宽 256、3 层、4 头、key 32、卷积通道 128、dilation 1/2/4、dense widening 5。
- 输入残差网络深 2；读出残差网络深 4、宽 32、widening 2；2×2 卷积后做空间池化。Methods 说明实验实际使用与预定逻辑线方向垂直的池化并表现更好，因此保留该操作；输出索引监督作者原标签顺序，不自行逆转标签。
- value 维度取 32、残差 MLP 使用两层 affine/GELU，是缺少源码时的本地补全；不能声称与作者计算图逐算子相同。scaling 设定省略 attention bias。
- 辅助头预测下一轮稳定子硬测量，阈值 .5、权重 .01；终止读出不纳入辅助目标，因 off-basis 终端目标未定义。此掩蔽细节尚缺作者实现对照。
- 微调原文使用相对预训练参数的衰减，本次无预训练，只能相对零衰减；EMA=.01 等局部设置均随运行记录保存。

## 执行与范围

入口 [train_alphaqubit.py](scripts/train_alphaqubit.py) 保存中间 BCE、梯度范数、LR、开发集错误率与所选步数；每 64 步保存含优化器、EMA、数据排列和 RNG 的断点。测试预测与标签另存，测试不参与选步。主机为 CPU、单线程；运行耗时和 RSS 从实际运行文件读取，不以预估替代结果。

数据与模型的 8 项测试已通过，包括坏 CRC/截断输入、末端掩蔽、泄漏值、逻辑标签顺序、循环前缀与梯度。完整尺寸 batch=8 的一次前向/反向约 2.4–2.9 秒，仅为启动前成本估计。

本次 1024 更新已完成，开发集 BCE 选择第 1024 步 EMA，选定 BCE 为 0.408569。测试集在选定后运行一次，结果见 [metrics.json](results/alphaqubit-diagnostic-20261102/metrics.json)。

| 同一测试集，d=3、25 轮 | 错误数/条数 | 每 shot 错误率 | 换算 LEPR | LEPR 的 Wilson 95% 变换区间 |
| --- | ---: | ---: | ---: | --- |
| 重建循环 Transformer | 507/2048 | 24.7559% | 1.34834%/轮 | [1.21262%, 1.50166%]/轮 |
| 本地全零预测参照 | 726/2048 | 35.4492% | 2.40880%/轮 | [2.15806%, 2.70416%]/轮 |

测试 BCE 为 0.425685，预测为 1 的比例为 18.0176%；标签 0 为 1 的比例为 35.4492%。总耗时 4204.56 秒，峰值 RSS 521.3 MB。时间包含本次训练与开发/测试评价，是多任务并发 CPU 条件下的实际墙钟，不代表单条在线解码时延。原标签与预测保存在同目录 `test-predictions.npz`。

这些数字说明重建网络在公开数据上学到了部分相关性。全零预测不是论文解码基线，因此尚不能证明优于 MWPM，原预训练/微调、d=5–11、原条件基线和多种子对照也仍未完成。

## 继续寻找可复用的原条件基线

2026-11-02 读取 [GCS 公开对象列表](https://storage.googleapis.com/storage/v1/b/gdm-qec/o?maxResults=1000&fields=items(name,size,md5Hash),nextPageToken)：共 601 个对象，完整列表无下一页，只有 README 与 600 个 Pauli+ TFRecord 分片，合计约 11.905 TB。没有发现 DEM、基线预测、网络源码或预训练权重。清单保存在完整工作区 `tmp/research-all/alphaqubit-gcs-listing.json`，没有为此下载全部数据。原文 Fig. 4 的相关 MWPM 使用针对 Pauli+ 调整的图及软信息，不能从公开测量记录直接假定出同一模型。

另审阅第三方 [overshiki/alphaqubit-reproduce](https://github.com/overshiki/alphaqubit-reproduce)，固定版本 `9acd2a232a44d8cb62cfd02123e9ca37d5f4fe8d`。它不是作者代码。`alphaqubit/stim_data.py` 的 `make_surface_code_circuit` 将 `si1000` 和 `pauli_plus` 都送入普通 Stim rotated-memory 生成器；门后、复位和测量错误为 p，轮前数据错误为 p/10。`apply_iq_noise` 额外独立采样泄漏标记并改变软读出值，没有建立作者 Pauli+ 的持续泄漏及串扰演化。`scripts/eval_baselines.py` 从这个简化电路生成 DEM 后调用 PyMatching。因此该项目可以作为实现参考，但其基线不能用于本次作者 Pauli+ 测试数据，不能据同名参数声称已对齐原文。
