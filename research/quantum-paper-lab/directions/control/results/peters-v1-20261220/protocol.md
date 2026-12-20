# Peters 等单原子冷却的原文对照约定

本次锁定 [arXiv:2606.30765v1](https://arxiv.org/pdf/2606.30765v1) 与作者[更正噪声前的代码 3a8945c](https://github.com/math2peters/deep_RL_cavity_feedback_cooling/tree/3a8945ca5f5a372594f2c5f412664e9cde1b9b28)。修订仓库 ad938ca、17e0ea0、af85637 的不同基准分别保留。论文主张是强化学习能根据光子计数调制光阱实现冷却，且仿真训练的策略在失谐与光强变化下有较高综合性能。先从原图和配置确定目标，按作者整批输出与新仿真分别计分，不混用。

- 图 1、2 的实测示例、图 3 中的实验数据和图 7 的实验训练曲线单列。图 5 为原理图。图 6 按原版透射率曲线复核固定能量和温度标定，保留原比较精度。
- 图 3a、b 用原始 MLP 的理想和受扰两组比较，按原版 CSV 与图中网格核对。不得用修订版的 1000 回合扫描冒充初版。图 4a–f 使用 3 个冻结控制器，即仿真训练 MLP、实验训练 MLP、微分器。22 个失谐点与 21 个光子数点，每个控制器每点 4000 个独立回合。首轮以标称失谐 +25 MHz 走通三种控制器，确定单点实际耗时和数值范围，不依结果挑点或重抽。复用原环境和 SRS2 步长、7 帧和确定性动作。图间实际复用的策略与同一批输入不能重复计数。
- 比较成功完成回合占比、指数拟合的冷却时间和第 20 个样本的轴向能量。时间取作者代码索引 19 即 518.7 μs，另列严格 20 步 546 μs 的影响。保留逐时点贡献回合数。依原脚本过滤不足 200 个样本的能量和不可靠的拟合。对原始发布仿真轨迹的汇总复算使用同版脚本和独立公式交叉核对，能量与存活率数值绝对差不超过 1e−6，拟合时长差不超过 0.1 μs。新抽样对照取三倍合并标准误，拟合误差沿用作者口径，逐点报告。任一侧缺值均列出。
- 图 4g–i 为两种控制器的摩擦统计，各 40000 回合，按作者轨迹转折点规则计算，用原图两侧峰和约两倍峰高关系对照，考察曲线和分布。表 I 独立重算全部 36 个分数，按印刷末位 ±0.0005 逐格比较，并检查各组总体排序。发布汇总数据再分析与端到端新仿真分开；仅重算表格不能判定整篇通过。
- 图 7 按已有[独立训练约定](../peters-online-20261219/protocol.md)核对 102 万步、预热、重复验证与首达回合。作者原图与日志按原读图精度核对。正文首达沿用末箱奖励的九成、2250±50 回合。补充比较所有共同尾窗，报告两条曲线能否在同一定义下同时通过，不用挑出来的窗口更改原判定。
- 汇报每个目标实际运行量、结果来源、未完成范围与失败项。若仍缺主目标或超差，保留部分复现。

作者 v1 图 3 的两份理想存活率 CSV 与图 4 的仿真 MLP 在全部 43 点数值相同，故只跑一份。受扰曲线按二项误差与分数反推每点 4000 次。共 172×4000 次扫描和两组 40000 条摩擦轨迹，合计 768000 次。按参数、控制器和回合固定不同随机流，保留作者摩擦初态种子 42+i。作者未固定的 SRS2 随机增量改用同分布可重放的随机流。复用只读的确定性策略。逐回合调用作者模拟器。受扰高斯抽样若产生负光强等无效物理值则标记失败并报告，不另抽样补齐；如发生，另列保留失败在分母的结果。

正式采样前的适配检查发现，原版每回合 SAC.load 在环境构造后会重设 NumPy 全局种子。用缓存时也在同一位置恢复策略内的种子。另用独立子流指定原本由系统随机化的热初态，摩擦实验保持作者的初态。试跑批次不入账。18 个固定样例逐步比对原调用，全部一致后才开始计入本批结果。若两侧都有图线但某个位置超差，保留原判定，不追加种子择优。

在正式摩擦轨迹开始前，按图 4 的坐标刻度补充读图限值。g、h 各有 50×50 箱，PDF 两图速度范围各异，分别从轴端和刻度反算，按色标反推每箱近似计数。只对照同一坐标上归一化分布，报告总变差距离，限值 0.10（最多十分之一的概率质量需要重新分配）。另列作者仓库共享速度轴的结果。i 按各自速度极值作 49 箱。左右峰位置限一个箱宽约 0.02 m/s，峰值及共同范围内曲线的均方根差各限纵轴四分之一大刻度 50 m/s²，峰值比对正文「约两倍」限 1.8–2.2。以上为本轮读图约定，作者未给统计容差。图 3、4a–f 的 PDF 折点与原始归档核对另用半个印刷点的纵向读图精度，不能替代新仿真的误差标准。

## 运行与复算

图 3 受扰组按原文第 12 页和环境的 noisy_measurements 设置。光子数和阱深高斯相对标准差为 25% 和 10%，两个横向偏移各为 2.03 μm，径向温度 180 μK，探测效率减半，相关失谐漂移尺度 κ/6，保留泊松计数。理想组同样有环境固有噪声。标称点为 +25 MHz、33 光子。原子按经典三维随机动力学演化，原版腔噪声模型只用于复核初版主张。图 4g–i 按作者 README 每种控制器各收 4 万回合，每条最多 20 个位置过零点。保留丢失前可用的轨迹。同方向两个过零点的速度差除以时间差得到加速度，横坐标取两速度均值。

下列命令从 control 目录运行。用仓库里的压缩数组重新拟合、计分、核对图 7 和输出逐点差值，只需本方向的 Python、NumPy、SciPy、Pillow，出图再安装 Matplotlib。目录里的两个压缩输入分别保存作者 CSV 汇总及新采样统计量。原版论文图线和色标读数另在 paper.npz。所有数组均可用 allow_pickle=False 打开。归档带有[原作者许可](../../references/peters/LICENSE.txt)。

```bash
python -B scripts/peters_v1.py --output replay/scores/metrics.json
python -B -m unittest discover -s tests -p 'test_peters*.py'
```

全量重跑需另备 Python 3.10、作者 requirements.txt、Pillow 和 Poppler 的 pdftocairo、pdfimages。[作者快照](https://codeload.github.com/math2peters/deep_RL_cavity_feedback_cooling/zip/3a8945ca5f5a372594f2c5f412664e9cde1b9b28)解压目录记为 AUTHOR，原版 PDF 路径记为 PAPER。仅在可信作者快照上加载模型。保留原文件，另建输出目录。作者生成表 I 的脚本会写 outputs，若直接运行请在副本上执行。下列流程不依赖新写出的表。

```bash
export MPLBACKEND=Agg OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
D=replay/v1
mkdir -p "$D"
python -B scripts/digitize_peters_v1.py "$PAPER" "$D/paper.npz"
python -B scripts/check_peters_v1.py --source "$AUTHOR" --output "$D/paired.json"
python -B scripts/prepare_peters_v1.py --source "$AUTHOR" --output "$D"
python -B scripts/peters_transmission_calibration.py --source "$AUTHOR" --paper-pdf "$PAPER" --output "$D/fig6"
cp "$D/fig6/metrics.json" "$D/calibration.json"
python -B scripts/sample_peters_v1.py --source "$AUTHOR" --output replay/batches --workers 10
python -B scripts/prepare_peters_v1.py --batches replay/batches --output "$D"
python -B scripts/peters_v1.py --inputs "$D" --output "$D/metrics.json"
python -B scripts/check_peters_v1.py --source "$AUTHOR" --score "$D/local.npz" --output "$D/author_local.csv"
python -B scripts/peters_v1_uncertainty.py --batches replay/batches --output "$D"
python -B scripts/plot_peters_v1.py --folder "$D"
```

扫描中断时使用同一环境、相同脚本和目录续跑。每块 200 回合，以轴、设定值、策略和回合号区分随机流。作者未记录的高斯初态和 SRS2 增量无法逐个回放。图 7 沿用[原训练记录及复跑方法](../../PETERS_ONLINE_COMPARISON.md)，作者日志重画见[图 7 原图对照](../../PETERS_TRAINING_COMPARISON.md)。单次独立训练与冻结策略评估分别计量，未按新结果重选权重。

points.csv 的 PDF 栏为原图折点，author 栏为同版未舍入汇总。误差相对后者计算。missing 和 added 分别为少画和多画的点，neither 为两侧都没有显示的网格位置。冷却时间一栏的样本量为参与拟合的时点数，标准误来自拟合协方差。图 3 理想组与图 4a、d 重合。表 I 使用图形附加筛选前的数据。宽度以各自有效定义域的 1000 点线性插值和穿越区间左端点为准。半峰存活率、1.5 倍最低时间和能量分别界定宽度。每个分数是相对最优峰值和相对最大宽度的几何平均。两个扫描方向之间、三个指标之间也分别取几何平均。

失谐扫描完成后追加一次误差诊断，不更改原判定。作者拟合只输入逐时点标准误，同一回合在多个时间都有贡献。对两个轴的每个控制器各 20 块完整轨迹，轮流留出一块，剩余 3800 回合按相同规则重算时间常数。仅当 20 次都通过原拟合筛选才给出删组 jackknife 标准误。没有作者逐回合轨迹，不替作者重估误差，不能拿这项诊断替换三倍合并标准误。
