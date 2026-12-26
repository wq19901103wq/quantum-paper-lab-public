# 纠错与神经解码

## 纠缠提纯与信道编码

- [Gutiérrez 等的逐门噪声与 Steane 码伪阈值](GUTIERREZ_PSEUDO_THRESHOLDS_COMPARISON.md)。部分复现。表 VI 相干 Z 的三次、四次标度符合。系数原文 558、7870，本次 168、4067.125。表 XII 的失真、距离阈值原文 7.92、39.8 毫弧度，本次 11.016、60.673。含推断设置，作者未确认。

- [Lewenstein 等的纠缠见证优化](LEWENSTEIN_ENTANGLEMENT_WITNESSES_COMPARISON.md)。完整复现（横坐标网格为推断设置，作者未确认）。50 档各有 8 个独立零积态。图 1、2 的 200 个值全过 1 pt 和 0.15 pt，最大差 0.09856 pt 以内。两种容噪量同时在 b=0.27 取网格峰值 0.00346374 和 0.00357692。 一般随机秩三投影未算。

- [Dennis 等的拓扑量子存储](DENNIS_TOPOLOGICAL_MEMORY_COMPARISON.md)。完整复现，限 v1 自身数值。按原连通常数支持 1.14% 充分条件。五个尺寸各 6000 次，时空最短链失败 64、12、2、0、0 次。约 11% 来自引文，熵零点在所引误差范围外。

- [Gottesman–Kitaev–Preskill，振子量子比特编码](GKP_CODEWORDS_COMPARISON.md)。完整复现。Δ=0.5、0.25 的误码率为 1.21915% 和 5.35165×10⁻⁷，符合约 1% 和低于 10⁻⁶。图 2 恢复奇偶两族峰，九个峰与高斯包络最大差 3.94×10⁻⁶。九个错误子空间正交。图 2 为分布和包络对照。式 (39) 是量级估计，Δ=0.25 的二阶矩光子数 7.51492，估算 16，二者不可当成恒等式。

- [Glancy 与 Knill，振子编码误差分析](GLANCY_KNILL_GKP_COMPARISON.md)。完整复现。图 6、7 的无错概率 0.9 和 0.99 分别对应 Δ=0.214371、0.148873，光子数 10.39168、22.06547，对原文 10.4、22.1 差 −0.00832、−0.03453。先解析积掉一个变量复核，两档概率误差均小于 10⁻⁹。旧求和截断漏掉梳齿。原文第 4 页按无错概率指定光子数。若先把 Δ 舍入到 0.149 再代回，得到 22.02706，差 −0.07294，未过 ±0.05。此项作为提前舍入的敏感性对照。

- [Knill、Laflamme 与 Zurek 的级联容错阈值](KLZ_THRESHOLDS_COMPARISON.md)。完整仿真复现。17 个计数和 4 个保守阈值按显示精度相符。32 种误差共轭保持封闭。表 II 严格相等 7/9，允许相位 8/9，图 1 下半 8/16 列符合。

- [AGP 距离三纠错码的阈值与辅助态制备](AGP_THRESHOLD_COMPARISON.md)。完整仿真复现（含推断设置，作者未确认）。三张矩阵 84 格按印刷精度吻合。CNOT 和辅助态分别为 35235、2330 对，定理 3 的下界成立。式 (35) 的倒数比式 (36) 低 5.71×10⁻¹⁰，旧临界率容差 1/4。

- [HHPW 低空间开销魔态蒸馏](HHPW_COMPARISON.md)。完整复现（含推断设置，作者未确认）。图 5.1 九种电路的 27 项资源和阶数、9 项首项系数均与附表相符，曲线 53/54 点通过。协议 23 的最高噪声点 4.2710×10⁻⁹ 对原图 2.7939×10⁻⁹，重复十批仍超差。

- [DiVincenzo 等，猫码](CAT_ERRATUM_COMPARISON.md)。表 I 的 15 行和图 9 的 43 项达标。图 8 用同一采样网格、限幅样条和方端帽，1,259 个位置均在半线宽内（含推断设置，作者未确认）。内 3 外 5 的阈值为 0.809747905，原文 0.81112，差 −0.001372095。原连续曲线通过 1,014/1,259，仅加样条通过 1,256/1,259。勘误未改注 [36]，3×5 与直接散列的优劣次序仍和原注相反。

- [Shor 与 Smolin，分块纯化](SHOR_CHART_COMPARISON.md)。完整复现（含推断设置，作者未确认）。表 I 的 16 种输入均吻合。表 II 用步长 0.000060 扫描、遇半取偶，14 个印数全部吻合。图 3 按 0.0001 取点，202 个实线正产率节点和 832 个图形位置均符合。表和图分别推断，作者的工作簿和制表程序未取得。连续根按原 ±0.00005 通过 9/14，同横坐标产率按半线宽通过 609/832。

- [Fern 等的级联纠错码，临界值两侧的收敛结果](FERN_THRESHOLDS_COMPARISON.md)（含推断设置，作者未确认）。七个阈值两侧的收敛方向均符合。等轴时 15 位码门槛 0.850432423，25 位码为 0.916208433。四阶系数末档与原式差 −1.62×10⁻¹¹。

- [MEK 正式刊版的图 6 与表 1](MEK_JOURNAL_COMPARISON.md)。刊版图 5、6 的 1,638 个点和图 7 的 28 项读数达标。图 6 的 AA、AAAA 在横纵各放宽半个线宽后仍与表 1 舍入区间分离。

- [Fern 等七位 CSS 码为何第一步下降后仍能收敛](FERN_SOURCE_COMPARISON.md)。取原文系数 7 时，七档首分量都先下降，在第 14 至 107 级达到目标。按原半末位判据通过 4/9 项。

- [BDSW 五对纠错搜索为什么会越跑越短](BDSW_FIRST_HIT_COMPARISON.md)。第 6.3 节最短电路为 11 步、6 个 BXOR。长批预计出现 53.73 次该成本，已有记录中出现 60 次，最终选中 9 步、6 个 BXOR，差 −2 步、0 个 BXOR。

- [Fern 等的广义 Shor 码在等轴信道下的纠错范围](FERN_EQUAL_AXES_COMPARISON.md)。同一物理位上的翻转可相关。等轴参数在 0.850432423 到 0.916208433 两个临界值之间时，只有 15 位码能恢复恒等信道。精确区间左开右闭。

- [Bennett 等的递推与 hashing](BDSW_HASHING_COMPARISON.md)比较不同轮次的净产率。输入保真度为 0.60 时，标准递推在第 8 轮切换，改进版在第 5 轮切换。图 7–9 的 731 个有效点全部吻合。
- 同篇[图 18 的五对纠错电路](BDSW_FIVE_COMPARISON.md)重现表 3 全部 16 行。原矩阵与电路在第二列有两处差异，造成两组测量无法唯一确定恢复操作。
- [DiVincenzo、Shor 与 Smolin 的猫码](CAT_CAPACITY_COMPARISON.md)重现表 I 和图 9。内外码长均为 5 时临界保真度最低，但输入保真度为 0.81 时，内 5 外 3 的传输率更高。
- [Fern 等的七比特 CSS 与广义 Shor 码](FERN_PRECISION_COMPARISON.md)中，满精度通过 4/9 项，54 种统一取整方案至多解释 6 项。轴根印数区间内的最小导数仍比允许上界高 4.67×10⁻⁷。

- [Shor–Smolin 图 3 节点与表 II 的来源](SHOR_NODES_COMPARISON.md)。图 3 四条实线的正率节点外推与表 II 相符，但这四项原已通过。全表仍为 9/14，原图同横坐标 609/832。k=6 的超差不能用图表共用的固定产率步长解释。

## 魔态蒸馏和纠缠提纯

- [Bravyi–Kitaev](BRAVYI_KITAEV_COMPARISON.md) 的五进一和十五进一协议在输入错误率为 15% 时效果相反。[两条曲线](results/bravyi-kitaev-20261213/curves.png)分别在 17.2673% 和 14.1480% 处与输入基线相交。
- [Bravyi–Haah](BRAVYI_HAAH_COMPARISON.md) 在同一错误率目标下比较所需输入数。表 I 的 28 行和图 3 的 56 个点均吻合。[附录 B](BRAVYI_HAAH_CLASSIFICATION.md)另查了为什么该构造要达到距离 5 至少需要 49 位。
- [Meier、Eastin 与 Knill](MEK_COMPARISON.md) 的图 5–7 所列曲线吻合，表 I 有三行超差。先做十进二还是十五进一，取决于[目标错误率](results/mek-20261214/optimal.csv)。 [本轮对照](MEK_TABLE_CHAIN_COMPARISON.md)中，表 I 共 26/30 格、7/10 行达标。即使放宽共同初始错误率，按原式仍至少有四格超差。
- [Bennett 等](BBPSSW_COMPARISON.md)的式 (7)–(10) 达标，图 1 的一个端点超差。[Deutsch 等](DEJMPS_COMPARISON.md)的两幅图达标。另对 22,100 组初始保真度高于 1/2 的分布做了[收敛扫描](results/dejmps-basin-20261214/metrics.json)，其中 8,006 组在收敛前曾下降。比较协议存留率时，需说明是固定轮次还是固定输出保真度。 [本轮对照](DEJMPS_BASELINES_COMPARISON.md)中，图 1、2 的 132 点和 22,100 组收敛均达标。初始保真度在 0.50 至 0.55 时，同跑十轮的三种双对基线倍率至多 30.234789，变长分组至多 25.195658，均达不到正文约千倍。

### 复跑 Bravyi–Haah、Bennett 和 Deutsch 三项仿真

从本目录运行。安装依赖后可离线复算。三个入口分别写入新目录，论文原图的坐标从归档读取。各篇报告也给出了从原始材料重新取数的步骤。

```sh
python3.11 -m venv .deps/purification
.deps/purification/bin/python -m pip install numpy==1.26.4 matplotlib==3.9.4
out=$(mktemp -d)
for study in bravyi-haah bbpssw dejmps; do
  .deps/purification/bin/python ../../scripts/run_experiment.py "qec-$study" --output "$out/$study"
done
python3.11 scripts/bravyi_haah_classification.py | cmp - results/bravyi-haah-20261214/classification.json
```

## 怎样从多轮有噪测量判断逻辑信息是否翻转？

- [Sivak 图 5c 的学习速度能否在三档控制参数下同时复现？](SIVAK_SENSITIVITY_COMPARISON.md)。码距 3、5、7 下，先导训练每门 1、10 个参数的学习速度分别比图 5c 红线低 29.85%、29.75%，沿用的 30 参数组低 1.28%。

![AlphaQubit 在一轮内整合各稳定子的读数，用循环隐状态连接各轮，在终止测量后预测逻辑翻转。](figures/alphaqubit-rounds.svg)

稳定子测量提供错误的线索。同一轮里，Transformer 让不同位置交换信息。到了下一轮，它将新读数和上一轮留下的状态合并。这里的独立实现使用作者公开 Pauli+ 数据做短训练，论文的预训练和原条件基线仍见对照报告。

[算法源码](scripts/alphaqubit_model.py) · [和原论文的对照](ALPHAQUBIT_COMPARISON.md) · [测试集逻辑错误率](results/alphaqubit-diagnostic-20261102/metrics.json)

## 本方向的实现与运行

[代码目录](CODE_INDEX.md)；总仓库 checkout 内可查看[体系文档](../../docs/README.md)。

`scripts/decoder_metrics.py` 共用按 shot 计数的逻辑块错误与 Wilson 区间；码构造、噪声和各解码算法分别保留。Snowflake 的连续流另按每 d 轮逻辑翻转频率统计，不套用独立 shot 的区间。

复用已有库和作者工程，分别保留基线、作者部分复现与本地参考实现。[逐篇实现登记](PAPERS.md) · [早期运行记录（节选）](RESULTS.md) · [第三方来源与许可](THIRD_PARTY.md)。

- **魔态蒸馏**。独立模拟 Bravyi 与 Kitaev 的五进一和十五进一，输入错误率阈值分别为 17.2673% 和 14.1480%。输入 15% 时两种方案的变化方向相反。见[原文与仿真对照](BRAVYI_KITAEV_COMPARISON.md)和[分界点及成功概率](results/bravyi-kitaev-20261213/curves.png)。
- **表面码逻辑零态制备**。按 Colmenarez 等图 5 重采 450 条作者电路。无辅助位编码在原图可成对比较的 111 组中都优于测量编码。旋转布局带辅助位的曲线偏低，另查了桥接位噪声次数。见[表 1 和图 5 对照](COLMENAREZ_COMPARISON.md)及[逐点结果](results/colmenarez-fig5-20261213/comparison.csv)。
- **中性原子作者归档解码**：复用 Zenodo 的全部 100 个模型，重算四轮、d=3/5 的六种方法，12 项 LEPR 和 6 项抑制比与归档一致，并重画 Fig. 2d/2e；2e 保留作者原图及只修正阴影引用的图。MLE 使用缓存，未重新训练或运行求解器；正式版与归档配置不同。见[结果与限制](NEUTRAL_ATOM_DECODING_COMPARISON.md)和[运行约定](NEUTRAL_ATOM_DECODING_PROTOCOL.md)。
- **ED8a 轮数仿真**：按论文 Pauli 噪声模型描述，复用 Stim/PyMatching 完成 d=3/5/7/9、1–20 轮、2,560 万 shots。d3/d5 的绝对水平和四→二十轮变化与原图不符，另两组较接近；未分解匹配图的端点诊断能让三组 20 轮比值进入读图范围，但作者配置未确认，“最多约 17%”仍未完整重现。它不包含神经/MLE 比较；见[主报告](NEUTRAL_ATOM_DECODING_COMPARISON.md)与[原始指标](results/neutral-atom-rounds-20261101/metrics.json)。
- **解码收益与成本扩展**：固定 K=1/2/5/10 前缀，比较原 LEPR、两遍 CPU 调用与存储。五模型减少存储和本次单条调用耗时，但 d=5 错误率退步；完整 MLE/Hybrid 在线成本仍未知。见[结果与限制](NEUTRAL_ATOM_DECODING_COST_COMPARISON.md)和[运行约定](NEUTRAL_ATOM_DECODING_COST_PROTOCOL.md)。
- **实时解码条件研究**：结合作者末端读出依赖和公开实时实验，区分持续处理与反馈截止时间；现有计时尚不能证明在线能力。见[适用条件与预算算例](../../docs/NEUTRAL_ATOM_REALTIME_DECODING.md)，本次没有新增运行。
- **逐轮解码实际运行**：直接调用 Snowflake 作者 localuf，在 p=0.005、d=3/5 上与原 FM(UF) 基线各跑三条连续流，并保存逐层输入和底层图边修正。两个点的翻转频率较低，本机 Python 仿真更慢；中性原子延迟丢失尚未适配，CUDA-Q 仍仅完成源码阅读。见[结果与限制](SNOWFLAKE_COMPARISON.md)、[运行约定](SNOWFLAKE_PROTOCOL.md)和[方法比较与教学例子](../../docs/NEUTRAL_ATOM_STREAMING_DECODING.md)。
- **晚到丢失标记模拟**：复用 Clifft/Stim，在四轮重复码中比较无标记、有标记及不同提交时刻。等待至标记到达可恢复离线答案，旧 60,000 shots 的收益区间跨零；完整有限历史与理想 herald 不代表 Snowflake 或装置适配。见[结果与中间轨迹](DELAYED_LOSS_COMPARISON.md)和[固定设置](DELAYED_LOSS_PROTOCOL.md)。
- **等待代价模拟**：复用已有样本，区分只有等待方案额外存储与双方共同截止；小幅解码收益可能被独有的存储损耗抵消。公开测量反馈实验的时序与本地有效通道分开说明，见[报告](WAITING_COST_COMPARISON.md)及[设置](WAITING_COST_PROTOCOL.md)。
- **实际等待条件研究**：整理擦除反馈、电子响应及等待损耗的公开实验，区分时序预留、实测分布和等时空闲对照；仍缺同任务的逻辑存储标定。见[资料与适用范围](../../docs/NEUTRAL_ATOM_WAITING_CONDITIONS.md)，本次只补文档。
- **等待收益稳定性**：预先固定的新 200,000 shots 支持同模型中的平均小幅收益，十个种子仍有一个退步；额外存储损耗可能抵消改善。旧样本单列，模型内重复概率与新采样分开说明。见[结果与限制](WAITING_STABILITY_COMPARISON.md)和[固定设置](WAITING_STABILITY_PROTOCOL.md)。
- **Stim + PyMatching**：d=3/5、4 种噪声，共 16,384 shots，记录逻辑错误和 95% 区间。 通用表面码基线，不是 AlphaQubit、元 RL 或神经解码器复现。
- **作者 BB72 神经解码 + BP/OSD**：已在 CPU 运行作者权重，三种噪声各 1,024 shots；本地三点网络均优于 BP+OSD，但原文统计预算、多码族和重训练尚未完成。逐逻辑位每轮和块错误率分开，见 [GraphQEC 对照](GRAPHQEC_COMPARISON.md)。
- **AlphaQubit 公开数据诊断**：按正文重建循环 Transformer，在公开 Pauli+ 数据上训练 1,024 更新；测试每 shot LER 1.348%/轮，全零预测参照 2.409%/轮。未取得作者预训练权重、DEM 与同条件 MWPM 基线，不能与原文 Fig. 4 对齐。见[AlphaQubit 对照](ALPHAQUBIT_COMPARISON.md)。
- **神经解码器软件基准**已用作者实现运行两个小型 MLP 训练配置，并对照表 19 的匹配解码错误率和表 9 的三类网络参数量。逐项结果、CNN 参数差异与尚缺的 TCN 训练见[神经解码对照](NEURAL_DECODERS_COMPARISON.md)。
- **持续/元 RL 解码**：完成原规模和十种子预算的平稳 MWPM 对照；精确电路与 CMDA 仍缺。见 [平稳基线与原文条件](ADAPTIVE_RL_COMPARISON.md)。
- **RL 控制量子纠错**。[Qiskit 旧对照](QEC_RL_STEERING_COMPARISON.md)只测一个熵系数，慢漂移下改进约 +0.13，快漂移下约 −0.89。[Stim 重建](SIVAK_STIM_COMPARISON.md)按图 S8 分开比较带探索和均值策略，核对图 5a 的仿真临界频率。图 5b、5c 的[原图复算](SIVAK_SCALING_COMPARISON.md)和[独立训练](SIVAK_STATIC_COMPARISON.md)分别报告阈值和学习速度。

## 环境与运行

命令在本方向目录执行。已验证 Python 3.11、macOS ARM CPU；锁文件为该平台解析结果，CUDA 或其他平台应单独解析，不能假定完全兼容。

```sh
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements.lock
```

Snowflake 使用独立 `.venv-snowflake`，不使用上面的 `requirements.lock`。在本方向目录，将 [localuf](https://github.com/timchan0/localuf) 放在 `.upstream/localuf`，checkout 固定提交 `daf81a10ed5d201c0bcaf6a1d5cdc6563a06b96c`（3.4.4）后准备环境：

```sh
uv venv .venv-snowflake --python .venv/bin/python
uv pip install --python .venv-snowflake/bin/python .upstream/localuf pytest pytest-mock
```

以上是本次安装方式，不保证以后解析出同一组依赖；实际版本见[正式运行环境](results/snowflake-stream-20261101/run.json)。准备目录的 `cached-requirements.txt` 仅作记录，本次未据此重装。已有环境和结果可直接使用，无需重复安装或采样。

晚到丢失模拟单独使用 Python 3.12 的 `.deps/loss-env`（Clifft 要求 ≥3.12），版本见[环境记录](results/delayed-loss-20261101/environment.txt)。它直接运行，不使用统一 runner；在本方向目录执行，输出目录须尚不存在：

```sh
.deps/loss-env/bin/python scripts/delayed_loss.py --output results/delayed-loss-repeat
```

已有正式样本、轨迹和指标可直接读取，无需重复采样。

等待代价使用同一环境，直接复用上述样本；输出目录也须不存在，不走统一 runner：

```sh
.deps/loss-env/bin/python scripts/waiting_cost.py --input results/delayed-loss-20261101 --output results/waiting-cost-repeat
```

稳定性分析也复用已有数据；`.deps/loss-env` 已安装 SciPy 1.16.3。以下只重新分析旧 60,000 与新 200,000 shots，不采样，输出目录须不存在：

```sh
.deps/loss-env/bin/python scripts/waiting_stability.py --output results/waiting-stability-repeat
```

新采样的历史命令与外层运行记录要求见[稳定性报告](WAITING_STABILITY_COMPARISON.md#实际运行与复用范围)。

ED8a 也直接运行脚本；已有结果可直接读取。若需独立重采样，在本方向目录执行，输出目录必须尚不存在：

```sh
MPLCONFIGDIR=/private/tmp/qec-matplotlib .venv/bin/python scripts/neutral_atom_rounds.py --mode full --output results/local-neutral-atom-rounds
```

随后在总仓库运行下列入口，输出目录必须尚不存在：

```sh
python3 scripts/run_experiment.py qec-mwpm --output directions/qec/results/local-qec-mwpm
python3 scripts/run_experiment.py qec-graphqec --upstream .upstream/qec-graphqec --output directions/qec/results/local-qec-graphqec
python3 scripts/run_experiment.py qec-neutral-atom-decoding --output directions/qec/results/local-author-decoding --timeout 1800
python3 scripts/run_experiment.py qec-neutral-atom-decoding-cost --output directions/qec/results/local-decoding-cost --timeout 900
python3 scripts/run_experiment.py qec-snowflake-stream --upstream directions/qec/.upstream/localuf --output directions/qec/results/local-snowflake-stream --timeout 900
```

中性原子解码需先按[归档准备说明](NEUTRAL_ATOM_DECODING_PROTOCOL.md#取得归档与复跑)取得固定 ZIP 并展开；已有运行数据可直接读取，不必重复下载或推理。

成本扩展还依赖已归档的 `results/neutral-atom-decoding-20261101-r2/` 逐模型输出，并调用原模型测量 CPU 成本；不是重新训练。已有结果齐备，读取报告不必复跑。

作者 checkout 的克隆地址和精确提交见总仓库 `catalog/experiments.json`。通常在总仓库的 `.upstream/<实验 ID>` 克隆、checkout 指定提交；本次 Snowflake 位于 `directions/qec/.upstream/localuf`。上游已跟踪文件必须保持干净。依赖与作者源码均不打包进子仓库。

旧 GraphQEC 基线固定先验噪声 0.001，在 0/0.001/0.005 下评估；后续作者网络对照另用 0.003/0.005/0.0075，不能混合为同一运行。FLA 递推已有 CPU 推理适配，保留作者权重；未支持训练或完成原 CUDA 数值对照。QCOP 演示未训练且错误率定义不符合逻辑解码评估，未纳入成功实验。

`PAPERS.md` 从总仓库目录生成。每个结果保留运行范围与未完成原因；合成数据、作者随仓数据和新运行结果分别记录。
