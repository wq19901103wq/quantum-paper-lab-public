# BB72 在同一软件版本下的九点对照

[Hu 等论文](https://arxiv.org/abs/2502.19971v2)的[前次九点对照](../../GRAPHQEC_TAIL_COMPARISON.md)在四点使用 Stim 1.16.0 / ldpc 2.4.1（A），五点使用作者锁定的 Stim 1.15.0 / ldpc 2.3.6（B）。本次在 B 下补做前四点。另有 p=0.005 先前的 A 版结果，因此可比较两个版本的共五点。

## 模型

固定 ETHBBCode `[[72,12,6]]` 的 Z 检查，5 轮 syndrome，电路级噪声与作者探测器错误模型。解码器为作者 BP+OSD（minimum sum，最多 3000 次，OSD-CS 阶数 10），每批 25 次。全程不训练、不选权重。程序只做离线统计，主计算只用 Python 3.11 标准库。产生新采样需作者工程和第三方依赖，见[复跑](#复跑)。

## 预算

每点两侧各 80000 次，即 8 个随机流、种子 424242 至 424249、每流 10000 次，批大小 25，全部样本纳入。9 点合计 72 万次。其中补算四点使用 `scripts/graphqec_bposd_budget.py --rates .0035 .004 .0045 .0075` 在锁定版本下补做，落到本目录 `raw/`，结构与 `graphqec-tail-20261215/raw` 相同，记录按 `[.0035, .004, .0045, .0075]` 排列。其余五点沿用既有归档，不重抽。随机流初始种子固定为作者配置主种子 424242，每流加一。按发布表样本量停止，不重建分布式同步、累计失败数停止或断点恢复。

## 基线

逐点参照为作者 [full_acc_results.csv](https://github.com/Fadelis98/graphqec-paper/releases/download/initial_submission/benchmark_result_data.zip) 含表头第 7 至 15 行，SHA-256 为 `b1cab7acaafb7eb2b128b566cd14d606c5185910c4380b2f17e97974e40028b5`，对应工程提交 `51c40743d9cb83a468c4512e34752ea807f1ce21`。每点固定 8 万次。论文表 1 只含 p=0.005 的舍入值 0.00665，本次采用未舍入的作者 CSV 计数。每点的作者错误块数、错误位总数与按本文公式计算的作者错误率逐项核对，任何不符即报错。

## 选择规则

- **固定版本的九点主表**：补算四点取 `results/graphqec-locked-20261215/raw`（`--raw`，版本 B），p=0.005 取 `graphqec-band-20261215/locked`（`--locked`），p=0.0055 取 `graphqec-neighbor-20261215/raw`（`--neighbor`），p=0.006/0.0065/0.007 取 `graphqec-tail-20261215/raw`（`--tail`）。全部要求 run.json 状态为 `passed`、提交、来源摘要、配置一致且版本为 Stim 1.15.0 / ldpc 2.3.6。主表记录论文值、锁定版本地值、差值与三倍合并标准误判定。
- **五点跨版本差**：版本 A（Stim 1.16.0 / ldpc 2.4.1）计数分别取 `graphqec-band-20261215/raw`（0.0035/0.004/0.0045）、`graphqec-band-20261215/table1`（0.005 主种子）、`graphqec-bposd-budget-20261211`（0.0075）。版本 B 即上面的锁定版本结果。逐点给出版本 B 减版本 A 的跨版本差、相对论文差的两种版本各自判定。
- **逐种子比较**：9 点主表保留每 10000 次流的每逻辑位每轮错误率与标准误。跨版本 5 点另列每流错误位总数、错误块数及每逻辑位每轮错误率的 A/B 差。
- 版本切换同时更换 Stim 与 ldpc，并可能改变解码工作进程数、编译和 CPU 调度，因此**跨版本差不能解释成纯解码器差异**。同种子的配对是假设而非同一噪声序列的证明，逐种子计数全部列出。另用两套版本重建完整的综合征和逻辑观测数组，按两者的摘要配对，再比较错误位数直方图。

## 允许偏差

令 K 为单次抽样中出错的逻辑位数，q=ΣK/(12N)，主指标为每逻辑位每轮错误率 (1−(1−2q)^(1/6))/2。按 K 的样本方差用一阶传播估计本地标准误。作者只有错误块数与错误位总数，固定这两项后让出错块 K 尽量均匀或尽量靠拢 1 和 12，得到作者标准误的上下界。绝对差小于较窄的三倍合并标准误记为**范围内**，大于较宽的记为**超差**，之间或等于任一侧界记为**未定**。只逐点描述，不做联合显著性推断。

## 复算

在 qec 目录用 Python 3.11 标准库复算归档数据。绘图需要 Matplotlib。主表为 comparison.csv 的九行 locked，另五行 pair 为两个版本的差值，不重复计入主表的样本数。

```sh
python3 -B scripts/graphqec_locked.py --output replay/bb72/metrics.json
python3 -B scripts/graphqec_streams.py --folder results/graphqec-locked-20261215 --output replay/bb72/matches.json
python3 -B scripts/plot_qec_comparison.py bb72 replay/bb72/comparison.csv replay/bb72/comparison.png
python3 -B -m unittest discover -s tests -p 'test_graphqec*.py'
```

如要重新采样，按[作者工程与数据](../../GRAPHQEC_BAND_COMPARISON.md#复跑)准备 G、CSV，分别用 A 和 B 环境的 Python 解释器设置 PY_A、PY_B。脚本在工作目录外读取作者工程。两版都用 Python 3.11.15、NumPy 1.26.4。原始输入的顺序和版本会影响摘要，不同平台的重放结果可能不同。

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
D=$(mktemp -d)
"$PY_B" -B scripts/graphqec_bposd_budget.py --upstream "$G" --author-csv "$CSV" --output "$D/raw" --rates .0035 .004 .0045 .0075 --workers 6
"$PY_A" -B scripts/graphqec_streams.py --upstream "$G" --output "$D/stim116.json"
"$PY_B" -B scripts/graphqec_streams.py --upstream "$G" --output "$D/stim115.json"
python3 -B scripts/graphqec_locked.py --raw "$D/raw" --output "$D/metrics.json"
python3 -B scripts/graphqec_streams.py --folder "$D" --output "$D/matches.json"
```
