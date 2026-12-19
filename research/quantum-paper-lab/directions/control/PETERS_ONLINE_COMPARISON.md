# Peters 图 7 的在线学习速度

旧模型图 7 从头训练 10,544 个回合，首次达到末箱平均奖励的九成在第 2,750 回合所在箱，较正文约 2,250 回合差 +500，超出 ±50 回合。图注写约 2,250 回合以上，正文给出近似值。按[开跑前的约定](results/peters-online-20261219/protocol.md)分开报告。旧模型这个训练样例与[修订图 4 的控制基准](PETERS_BLOCKS_COMPARISON.md)使用的噪声版本不同。

## 一条曲线跨了三个版本

[论文初版第 11 页](https://arxiv.org/pdf/2606.30765v1#page=11)把图 7 蓝线称为训练样例，第 12 页报告从随机策略开始约需 2,250 回合达到最终奖励的 90%。[初次公开的训练入口](https://github.com/math2peters/deep_RL_cavity_feedback_cooling/blob/e6729cf3952ee981956f57dae848c111b0e29fc9/src/training/train_network_simulation.py)与[更正腔噪声前的入口](https://github.com/math2peters/deep_RL_cavity_feedback_cooling/blob/3a8945ca5f5a372594f2c5f412664e9cde1b9b28/src/training/train_network_simulation.py)都将 SAC 种子设为 27。早先单凭 CSV 无法确定种子。这里沿用代码的默认值，日志本身没有记录产生它的训练种子。

核对三版 data/source_data_fig7/mlp_sim_training_log.csv，初次发布、更正前的 3a8945c 和[更正后 ad938ca](https://github.com/math2peters/deep_RL_cavity_feedback_cooling/commit/ad938ca8c7643891f7e21e0e93caba17471b89c9)与[本库归档](references/peters/mlp_sim_training_log.csv)逐字节相同。更正后的脚本重新生成了图 3、替换了图 4，没有提供改用新噪声后重算的图 7 在线日志。采用 3a8945c 的原模型、作者加速的 SRS2 及默认训练程序。[作者说明](https://github.com/math2peters/deep_RL_cavity_feedback_cooling/tree/3a8945ca5f5a372594f2c5f412664e9cde1b9b28)明确指出训练未锁定随机微分方程的随机增量。另跑作者的五回合配对测试，同随机数时两种积分器的离散输出和终止决定全部相同，连续量最大误差 6.5×10⁻¹²，限值 10⁻⁹。

## 比较结果

![上图为原图读数，下图为独立训练。奖励随完成回合数变化，灰色为预热。](results/peters-online-20261219/online.png)

横虚线是各自末箱奖励的九成，红线标记第一次达到该水平的箱中心，黄色范围为正文约 2,250 回合的半箱容差。上图的均值和误差棒取自图 7，阈值和首次达标位置按作者日志计算。

按时间步先拆分预热与训练，再每 100 回合分箱，保留最后一个不满箱。原日志在 350 回合有两个分属不同阶段的箱，独立重训在 250 回合有这样的两个箱，切分条件均为第 10,000 步。各箱统计日志中平均奖励及其样本标准误。没有用验证奖励替换在线值，也未按最高回报选取训练或截止时刻。下表每行取相应末段的九成作为阈值，偏差均为首次达到阈值的箱中心减正文 2,250 回合。只有末箱是主读法。

| 数据和窗口 | 最终奖励 | 九成阈值 | 首达回合 | 与正文差值 | ±50 回合内 |
|---|---:|---:|---:|---:|---|
| 作者末箱 | 323.26740 | 290.94066 | 2,650 | +400 | 否 |
| 本次末箱 | 293.24403 | 263.91962 | 2,750 | +500 | 否 |
| 作者末十箱 | 313.17215 | 281.85494 | 2,250 | +0 | 是 |
| 本次末十箱 | 303.51352 | 273.16217 | 2,750 | +500 | 否 |

[原日志复算](PETERS_TRAINING_COMPARISON.md)的 106 个均值及标准误都达到原图读数精度。本次独立训练有 107 个箱，与原图共有 105 个同阶段同中心的箱，0 个达到同图重画精度。[逐点对照](results/peters-online-20261219/comparison.csv)包含两侧所有箱，缺失值留空。相邻奖励有重叠，这些点不独立。一条样例无法估计跨训练种子的波动。

## 从八个环境恢复日志

第 2,250 回合所在箱有 25 个在线均值，原图奖励 285.68525，本次 246.65389，差 −39.03135。预热后 250 回合所在箱只有一项。该箱误差棒沿用[作者画图函数](https://github.com/math2peters/deep_RL_cavity_feedback_cooling/blob/ad938ca8c7643891f7e21e0e93caba17471b89c9/scripts/reproduce_fig7.py#L10-L16)设为零，单个样本无法估计波动。

[中断记录](results/peters-online-20261219/interrupted.json)的最后一个训练采样点为 699,984 步、7,404 回合，验证完成六轮。因没有完整回放和环境状态，沿用相同入口从头跑到预算结束。两个片段没有拼接，也没有按奖励高低选择训练。

[训练配置和验证均值](results/peters-online-20261219/budget.json)取自最终模型元数据与训练记录。申请 1,020,000 步，按 8 环境、每 256 向量步一批，共完成 1,021,952 步和 126,720 次更新，符合原预算。每 10 万步 100 个验证回合，十组均与验证监视器记录相符。按[八路完整回合的长度和奖励](results/peters-online-20261219/episodes.csv)计算每路累计步长，乘八得到并行总步数。按步数和环境编号排序。同一步完成的回合全部进入最近 100 个回合的缓存，日志每四回合记一次。重算的 2,636 项与[原始在线字段](results/peters-online-20261219/online.csv)同序，最大绝对差 1.14e-13，低于 10⁻⁹。未把验证回合或仍在进行的回合混入训练奖励。

## 复跑

在 control 目录使用 Python 3.11 标准库，默认按归档的回合重新计算。添加 `--plot` 可用 Matplotlib 3.7.2 生成上图。导入新训练记录时会比对[更正前的程序及依赖版本](results/peters-online-20261219/source.json)。

~~~sh
out=$(mktemp -d)
python3 -B scripts/peters_online.py --output "$out/result/metrics.json"
python3 -B -m unittest discover -s tests -p test_peters_online.py
~~~

从头训练需另取[作者更正前版本](https://github.com/math2peters/deep_RL_cavity_feedback_cooling/archive/3a8945ca5f5a372594f2c5f412664e9cde1b9b28.zip)并解压到新的工作目录，AUTHOR 指向解压后的工程根目录。此次为 Python 3.10.20、单线程 CPU、无交互绘图。每次独立训练的回合数、奖励和首达位置可能变化。

~~~sh
python3.10 -m venv "$out/venv"
py="$out/venv/bin/python"
"$py" -m pip install -r "$AUTHOR/requirements.txt"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MPLBACKEND=Agg
(cd "$AUTHOR" && mkdir -p logs && "$py" scripts/verify_sde_backend.py --episodes 5 &&
  "$py" src/training/train_network_simulation.py --run-name sample --no-live-plots)
"$py" -B scripts/peters_online.py --source "$AUTHOR" --output "$out/new/metrics.json"
~~~
