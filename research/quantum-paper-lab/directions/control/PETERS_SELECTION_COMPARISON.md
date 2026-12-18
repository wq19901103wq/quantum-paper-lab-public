# Peters 修订图 4 从验证选模到冷却曲线

**整篇保留部分复现。** 12 根柱都在容限内，高温大 MLP 的能量仍最低。小、大 MLP 曲线各通过 100 点，仿射通过 97 点。用作者 PDF 逐点核对后，最接近通过的点仍超出 0.13764 μK。从训练检查点逐步重放后，没有发现本次选模、导出、配对或读图出错。

## 版本与预算

[arXiv:2606.30765](https://arxiv.org/abs/2606.30765) 的[第 6 页图 4](https://arxiv.org/pdf/2606.30765v1#page=6)包括失谐和光子数扫描等九幅图。这里固定[作者 ad938ca 版图 4](https://github.com/math2peters/deep_RL_cavity_feedback_cooling/tree/ad938ca8c7643891f7e21e0e93caba17471b89c9)，其中图 4c 为高温冷却曲线。[后续 af85637 版本](PETERS_KERNELS_COMPARISON.md)把冷却曲线移至图 4d。采用 [BenchmarkEnv 单原子腔反馈模型](CAVITY_COMPARISON.md#peters-sac-training)，噪声 domokos-corrected-v5，28 维观测、标量阱深控制。标准和高温分别是 440 μK、+25 MHz 与 800 μK、+12.5 MHz。小、大 MLP 隐层分别为 16×16、64×64，仿射无隐层。传统反馈含微分、Kalman、粒子滤波。无反馈仅作参照，该版图 4d 的[静态运算量](PETERS_OPERATIONS_COMPARISON.md)另列。

复用[从头训练](results/peters-sac-20261212/run.json)和[冻结复跑](results/cavity-full-20261102/array-comparison.json)，无新增训练。每工况每类 SAC 保留 11、22、33、44、55 全部五个种子。每份申请 1,020,000 步，按整批实际执行 1,021,952 步，大 MLP 更新 506,880 次，其余 126,720 次。共 30,658,560 步、7,603,200 次更新。验证从十万到百万步，每十万步重置种子 100001，跑 100 个确定性回合，按平均总奖励首次最高选模。每份另测 1,000 回合。

## 12 根柱与排名

原值来自[作者 Fig4.json](results/cavity-full-20261102/AuthorFig4.json)。每组依次列作者、本次、本次减作者和容限。能量为反馈后 546 μs 的最终幸存者均值，存活率分母含所有测试回合。两者均先算每个策略，再等权平均。六组的两项都通过。

| 工况 | 策略 | 能量（μK） | 存活率（%，差和容限为百分点） |
|---|---|---|---|
| 标准 | 小 MLP | 119.224 / 123.268 / +4.044 / 14.716 | 92.60 / 92.20 / −0.40 / 2.14 |
| 标准 | 大 MLP | 104.425 / 102.699 / −1.727 / 9.796 | 92.56 / 93.98 / +1.42 / 1.91 |
| 标准 | 仿射 | 144.259 / 137.237 / −7.022 / 11.560 | 93.22 / 92.76 / −0.46 / 1.58 |
| 高温 | 小 MLP | 199.217 / 207.954 / +8.737 / 18.300 | 82.74 / 83.22 / +0.48 / 1.78 |
| 高温 | 大 MLP | 167.241 / 178.923 / +11.683 / 16.579 | 82.60 / 83.00 / +0.40 / 3.03 |
| 高温 | 仿射 | 229.630 / 227.968 / −1.662 / 11.181 | 81.80 / 80.30 / −1.50 / 2.40 |

高温由低到高依次为大 MLP、小 MLP、粒子、微分、仿射、Kalman。传统三项从 5、1、1 份测试包重算，分别为 210.281、219.670、228.710 μK，与[原复跑汇总](results/cavity-full-20261102/Fig4.json)和作者值在显示精度下差为零。作者图中 Kalman 第五，仿射第六。原判据只要求大 MLP 严格第一，此项通过。

## 图 4c 与三处失败

[作者 PDF](https://github.com/math2peters/deep_RL_cavity_feedback_cooling/blob/ad938ca8c7643891f7e21e0e93caba17471b89c9/outputs/Fig4.pdf) 的 0、2.5 ms 和 0、500 μK 刻度给出坐标变换。读取三条 100 点矢量折线和阴影上下边。对每侧按最终幸存人数加权，合并组内和组间离差平方和求轨迹标准误。冻结复跑与 PDF 中线最大差 0.00000187 μK，标准误与阴影半宽之差均低于 0.000002 μK，符合 PDF 坐标六位小数的精度。作者 JSON 没有曲线。重新取得的原图与此前保留的图文件摘要不同，解压后的页面绘图指令均为 88,310 字节且逐字节一致。正式差值用与作者归档逐元素相符的冻结复跑双精度均值，PDF 读数仅供交叉检查。

| 策略与时间（ms） | 作者（μK） | 重训（μK） | 差（μK） | 容限（μK） | 判定 |
|---|---:|---:|---:|---:|---|
| 小 MLP 2.7027 | 75.37415 | 77.85573 | +2.48158 | 9.18106 | 通过 |
| 大 MLP 2.7027 | 70.81802 | 73.73108 | +2.91306 | 3.78121 | 通过 |
| 仿射 2.7027 | 91.61165 | 93.34300 | +1.73134 | 6.09524 | 通过 |
| 仿射 0 | 506.50652 | 494.48491 | −12.02161 | 9.77493 | 失败 |
| 仿射 0.0273 | 492.56438 | 481.07888 | −11.48549 | 10.19843 | 失败 |
| 仿射 1.2285 | 135.00059 | 129.24004 | −5.76055 | 5.62291 | 失败 |

沿用[训练前判据](results/peters-sac-20261212/protocol.json)和[本次约定](results/peters-selection-20261219/protocol.md)。PCG64(4026) 重抽 2,000 次。柱的两侧共用五行及一千列，容限为差值总体标准差的 1.96 倍。曲线只重抽配对训练种子，整条共用，每次取相对观测差的最大绝对标准化偏差。其 95% 分位依次为 2.606792、2.498010、2.572733，乘逐点总体标准差后按原规则加一个浮点间距判断。轨迹标准误只用于读图。旧脚本的逐点值和容限仅用于事后测试。

## 差异可追到哪里

- [训练入口](scripts/peters_sac.py)导出 best_model.zip，另存入选检查点的训练步数。从[归档记录](results/peters-sac-20261212/metrics.json)中只取每份十个验证均值、训练与测试元数据来核对选择。30 份首次最高都与记录相同，前两名的最小奖励差 0.128469。高温仿射依次选 60、90、90、90、60 万步。下文用原始训练文件复核选模。
- 按工况、策略和训练种子核对两套文件摘要，每份测试种子严格为 3000000 至 3000999。各自幸存数与曲线人数相同，第 20 号点也等于同份记录的幸存者能量均值。高温仿射两侧分别幸存 4,090 和 4,015，交集 3,656。只在作者侧幸存 434，只在重训侧幸存 359。[已有逐回合回放](PETERS_SURVIVAL_COMPARISON.md)显示共同幸存组起点能量相同，起点偏差来自最终入组原子不同。改取交集会改变考察对象。
- 仿射输出包含偏置和 tanh，阱深映射另有截断。[既有回放](results/peters-sac-20261212/diagnostics/replay_affine_curve.py)两侧使用同一 FrozenActor，分别重现归档。以往的测试包没有保留动作，本次在仿真过程中直接比较了导出前后的输出。
- 可复用的检查是先用单策略的 546 μs 逐回合均值对齐曲线时轴，再分别计算等权柱和按人数池化的曲线。直接把池化曲线第 20 号点当成组柱值会混淆两种权重。本次未发现旧程序犯此错误，也未发现可据作者规则修正的作图差异。

## 重放选模和动作

复跑前对照作者固定提交，所用本地副本中的 35 份代码、配置、许可及数据文件与下载包一致。作者代码按[原许可](references/peters/LICENSE.txt)使用。

[选模记录](results/peters-selection-20261219/selection.csv)按每个策略保存获胜步数、原始与重放的平均奖励、验证和测试回合数、存活数及相同字段数。检查分为三层。

1. 由作者训练目录的配置核对工况、策略、种子、实际步数、更新数、最佳与末次模型的 SHA-256。30 份训练各有 10 次验证，每次 100 个回合。用日志中 30,000 条原奖励重算 300 个均值，按首次最高取最佳。重新导出 30 个最佳模型，与[重训权重](references/peters/retrained.npz)按键对应，含层数字段的 170 个数组逐元素相同。与作者发布策略比较时，30 个层数字段一致，另 140 个权重与偏置数组都存在差异。
2. 用作者程序和环境逐一重放入选策略。3,000 个入选验证回合的奖励与步数逐条相同。30,000 个测试回合重新仿真，每组 9 个字段共 270 个数组与历史记录一致，包括最终存活、546 μs 能量、轨迹均值、离差平方和及噪声统计。这些是同一批测试种子的重放，不增加样本量。
3. [仿射动作比较](results/peters-selection-20261219/actions.csv)单查有偏差的高温仿射组。模拟器直接由本地 SAC 的最佳检查点驱动，同时在每一个相同观测上调用导出的 FrozenActor。5,000 个回合共调用 481,274 次，含 446,274 次实际反馈。所有动作的形状、数据类型和字节完全相同。直接用检查点驱动时，六个作图字段也与先前导出策略的记录逐元素一致。

起点的能量为什么在反馈开始前就有差异？[环境实现](https://github.com/math2peters/deep_RL_cavity_feedback_cooling/blob/ad938ca8c7643891f7e21e0e93caba17471b89c9/src/rl_env/environment.py)在步号 0 到 6 强制满阱深，图 4c 把第 6 步之后的能量画在 0 ms，步号 7 才第一次应用策略动作。按测试种子对齐时，两侧看到的起始历史相同。图上只保留最终幸存的轨迹，入组条件取决于后续动作。5,000 对初始历史的首次生效阱深全部不同。按最大阱深为 1 计，绝对差均值为 0.036254，最大为 0.312398。 这一比较只使用首个生效动作，此后两条轨迹的观测一般不同。

作者归档提供最佳策略、测试输出和规则，未附这 30 份训练各自的验证历史与中间权重。因此可定位到双方策略及幸存者集合不同，无法从归档反推出训练首次分歧发生在哪一步，也没有理由换种子或改变预定容限。

## 复跑

在 control 目录执行。[离线程序](scripts/peters_selection.py)只用随库测试记录、图 4a、4b 的 JSON 和[从作者图 4c 取出的曲线与阴影](results/peters-selection-20261219/fig4c.csv)。Python 3.11.15、NumPy 1.26.4 与训练环境 Python 3.10.20、NumPy 1.24.3 的 JSON 和 CSV 一致。程序打印 outside_tolerance 表示计算成功但未通过全部科学判据。

~~~sh
out=$(mktemp -d)
python3 -B scripts/peters_selection.py --output "$out/offline/metrics.json"
python3 -B -m unittest discover -s tests -p 'test_peters_selection.py'
~~~

[完整指标](results/peters-selection-20261219/metrics.json)保留选模、配对人数及临界值。[逐项对照](results/peters-selection-20261219/comparison.csv)包含 12 根柱、300 个时刻和 6 条排名记录。排名行的 passed 只判断大 MLP 是否严格第一，排名变化另列。参见[训练与曲线图](results/peters-sac-20261212/hot-curves.png)和[运行记录](results/peters-selection-20261219/run.json)。

如需从原图重新取数或在仿真器中重放，下载[作者固定版本](https://github.com/math2peters/deep_RL_cavity_feedback_cooling/archive/ad938ca8c7643891f7e21e0e93caba17471b89c9.zip)，将解压的工程根目录记为 AUTHOR。按下面的命令使用新建的 Python 3.10 环境。离线步骤与原图的对照无需运行训练器。

~~~sh
python3.10 -m venv "$out/venv"
py="$out/venv/bin/python"
"$py" -m pip install -r "$AUTHOR/requirements.txt"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
"$py" -B scripts/peters_selection.py --pdf "$AUTHOR/outputs/Fig4.pdf" --output "$out/from-pdf/metrics.json"
cmp "$out/from-pdf/fig4c.csv" results/peters-selection-20261219/fig4c.csv
"$py" -B scripts/replay_peters_selection.py --source "$AUTHOR" --work "$out/selected"
"$py" -B scripts/peters_affine_actions.py --source "$AUTHOR" --output "$out/actions.csv"
~~~

[策略重放](scripts/replay_peters_selection.py)和[动作比较](scripts/peters_affine_actions.py)默认使用公开的重训权重。若保存有同次[独立训练](scripts/peters_sac.py)的完整输出，这两条命令都可加 `--training "$TRAINING_OUTPUT/training"`，并指定新的输出位置。本次使用了这个选项。公开副本不含原始训练检查点和逐回合验证日志，省略该选项时只比较入选步数、验证平均奖励和重跑的测试数组，动作表中的 matched_export_calls 留空。逐步浮点一致性仅限本次软件与硬件条件。
