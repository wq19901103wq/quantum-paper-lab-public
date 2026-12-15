# GraphQEC 三角颜色码的预定对照

主目标为 [Hu 等预印本 v2 表 1](https://arxiv.org/pdf/2502.19971v2#page=15) 的 [[7,1,3]]，p=0.005，三轮，依次为 GraphQEC 0.0252、BP-OSD 0.0384、Concat-Matching 0.0364。同步比较[首次发布的计数](https://github.com/Fadelis98/graphqec-paper/releases/download/initial_submission/benchmark_result_data.zip)中三方法共有的 14 个噪声点（0.001 至 0.0075，步长 0.0005）。所有点均报告。GitHub [v2 数据](https://github.com/Fadelis98/graphqec-paper/releases/download/v2/full_acc_results.csv)单列，版本号和预印本版本独立，禁止替换主参照。

采用作者工程 51c40743d9cb83a468c4512e34752ea807f1ce21 的 TriangleColorCode、rmax=2、原电路噪声和探测器错误模型。按 TCd3_acc_release.json 加载 [Colorcode.zip](https://github.com/Fadelis98/graphqec-paper/releases/download/initial_submission/Colorcode.zip) 内唯一 TCd3/pretrain_latest 权重。只做推理，沿用 CPU 递推，不重训、不挑选权重。GraphQEC 与 Concat-Matching 读 ZX，BP-OSD 读 Z，按[作者配置](https://github.com/Fadelis98/graphqec-paper/blob/121405599013db25a669f3c9b7f48da10484ddff/configs/benchmark/bposd_acc/TCd3.json)取最小和 3000 次上限与 OSD-CS 10。Stim 1.15.0、ldpc 2.3.6、PyMatching 2.2.2。

每点按首发总量停止，神经网络从 8 万到 80 万次，单流 424242，每批至多 8 万次采样。两基线各 8 流，每流 1 万次，种子 424242 到 424249。与原作者分布式按失败数同步停止的差异需保留。相同输入仅计算一次确定性预测，逐 shot 按原顺序和各自逻辑真值计错。每点前 1000 个样本直接解码复核，若与查表不一致则停下检查。

沿用[BB72 锁版协议](../graphqec-locked-20261215/protocol.md)的逐点三倍合并标准误。单逻辑位 q=错误次数/N，每轮 f(q)=[1−(1−2q)^(1/3)]/2，标准误用 sqrt(q(1−q)/(N−1)) 乘 f'(q)。双方误差平方和开根后乘 3，绝对差小于此值记入范围，大于记超差，等于未定。比较未舍入计数，印刷差另列。只有 p=0.005 三个方法均通过且优劣顺序一致，才计为表 1 该码结果复现。单点判定不代表全曲线同时置信区间。

## 采样后的独立复核

初次对照发现 BP-OSD 有七点超差。补充将 12 个 Z 检测位和 1 个逻辑位的所有翻转概率按独立错误机制逐项做异或卷积，对 4096 个综合征穷举同一解码器。要求总概率归一误差小于 10⁻¹¹，逐位预测与原采样摘要完全一致。对首发和 v2 有同一 p 的行分别与无抽样误差的模型值比较，各用该行自身的三倍标准误。这个比较用于区分抽样波动和配置差异，不改变主表判定。

另从[图 S1 下排](https://arxiv.org/pdf/2502.19971v2#page=32)提取 d=3 的 14 个菱形和 14 个叉号，按对数刻度还原两个轴。取点后按横坐标递增匹配，要求首发计数映射位置与每个标记中心在两轴均相差不到 0.02 PDF 点（小于半线宽），再沿用上述三倍标准误逐点比较仿真和首发曲线。图 S1 的 d=3 不参与原文拟合。BP-OSD 仅在表 1 的三方法比较中出现于本次选取的目标。

## 表 1 的检查基选择

穷举后发现新版计数与 Z 检查的预测接近。首发标签没有给出 TCd3 的 BP 配置，首发 TriangleColorCode 默认检查基为 ZX。只在表 1 的 p=0.005 把 BP 输入从主配置的 Z 改为 ZX，保持迭代、阶数、软件、样本数和八流不变，要求输入摘要与同点 Concat-Matching 一致。沿用原三倍合并标准误。该诊断不重判主表，也不能据此认定原作者使用 ZX。
