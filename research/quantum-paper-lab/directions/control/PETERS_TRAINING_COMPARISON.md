# Peters 图 7 的仿真奖励何时达到最终值的 90%

[论文第 11 页图 7](https://arxiv.org/pdf/2606.30765v1#page=11)给出从随机策略开始训练的 SAC 仿真曲线。**原图的 106 个蓝点和对应的标准误全部复算成功。** 第 12 页正文所说的约 2,250 回合取决于最终奖励的统计窗口，作者没有说明这一点。

| 指标 | 原文或图中读数 | 作者仿真日志复算 | 差值 |
| --- | ---: | ---: | ---: |
| 预热和训练两段的点数 | 4 + 102 | 4 + 102 | 0 |
| 第 2,250 回合所在箱的平均奖励 | 285.68525 | 285.67983 | −0.00541 |
| 该箱标准误 | 0.64374 | 0.64531 | +0.00157 |
| 首次达到 90%，按最后一箱算 | 约 2,250 | 2,650 | +400 回合 |
| 首次达到 90%，按最后十箱均值算 | 约 2,250 | 2,250 | 0 回合 |
| 总步数，正文预算与日志末行 | 1,020,000 | 1,021,736 | +1,736 |

[逐点对照](results/peters-training-20261215/comparison.csv)中横坐标、奖励均值和标准误的最大绝对差分别为 0.180 回合、0.01541 和 0.00692，均小于[事先设定](results/peters-training-20261215/protocol.md)的 0.5、0.05 和 0.05。两种读法下最终奖励分别为 323.26740、313.17215，对应的九成阈值为 290.94066、281.85494。图注只说至少约 2,250 回合。主读法符合这个下限，但超出正文近似值半箱。最后十箱属于敏感性比较，不能据此确定作者窗口。

## 从日志找到图中的重复横坐标

[作者绘图脚本](https://github.com/math2peters/deep_RL_cavity_feedback_cooling/blob/af8563734883c9922476a176fb42d72713aafc60/scripts/reproduce_fig7.py)从[同版配置](https://github.com/math2peters/deep_RL_cavity_feedback_cooling/blob/af8563734883c9922476a176fb42d72713aafc60/scripts/params.yaml)读取时间分界和箱宽。沿这两处找到[仿真日志](references/peters/mlp_sim_training_log.csv)及其[许可](references/peters/LICENSE.txt)。原图独立读取蓝色误差棒的两个端点，用六个横轴刻度和五个纵轴刻度定标，保留[原图读数](references/peters/fig7.csv)。没有使用橙色实验数据。

先按 10,000 步分开预热和训练，再各按每 100 回合分组。第 350 回合附近同一个横坐标上有两个点，浅蓝 3 条记录，深蓝 22 条。把 2,622 条记录一次分箱会丢掉其中一个点。输入是日志中已有的平均奖励，误差棒是组内样本标准差除以记录数平方根，相邻记录可能有重叠。最后一组仍纳入比较。

本项仅复算作者仿真轨迹。没有从该日志单独恢复训练种子或每轮参数，也没有把验证集检查点当成在线训练曲线。已有[独立训练](results/peters-sac-20261212/comparison.md)和[新版摩擦曲线](PETERS_KERNELS_COMPARISON.md)分开评价，高温仿射策略的三个时刻仍超差。

## 复算

在 control 目录使用 Python 3.11 标准库。默认使用已读出的图点。

```sh
python3.11 -B scripts/peters_training.py --output replay/peters/metrics.json
python3.11 -B -m unittest discover -s tests -p test_peters_training.py
```

重新取点需要 Poppler 的 pdftocairo。使用上述论文 v1，SHA-256 为 `ee1705e9cf88b36bdbb062cd2b19dad87ef11cef74883ac02b509b6b8af8daf5`。

```sh
python3.11 -B scripts/peters_training.py --pdf 2606.30765v1.pdf --output replay/pdf/metrics.json
cmp references/peters/fig7.csv replay/pdf/fig7.csv
```
