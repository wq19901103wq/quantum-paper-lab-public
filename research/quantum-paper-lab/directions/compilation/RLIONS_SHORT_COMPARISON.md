# Schier 等表 II 的 0.1 秒重排

**比最优方案多用至少 3 步的比例为 2.20554%，原文为 1.82%。按归档重排，得到 1.82% 或更低的概率约为 0.355%。**

[计算约定](results/rlions-short-20261215/protocol.md) · [逐项对照](results/rlions-short-20261215/comparison.csv) · [完整指标](results/rlions-short-20261215/metrics.json) · [运行记录](results/rlions-short-20261215/run.json) · [程序](scripts/rlions_short.py) · [测试](tests/test_rlions_short.py)

## 对照条件

按 [原文 v1 表 II](https://arxiv.org/pdf/2605.22463v1) 和[既有对照](RLIONS_GAPS_COMPARISON.md)，6 比特 QV 共 100 题，每题 50 次无放回重排。用作者归档时间，首条必选，其后累积时间严格小于 0.1 秒才选。取最少搬运步数，减 SAT 最优值。四类占比允许误差为 0.005 个百分点，平均差距为 0.005 步。另算各项 95% 边际区间以解释随机性，不放宽容差。用每题最短三条时间和确定是否可枚举前两条，保留完整差距直方图。与既有固定种子结果分列。只重算公开归档，无新训练、权重选择或本机编译计时。

采用 [Schier 等的固定版数据](https://github.com/m-schier/rlions/tree/0ff54cb1252b3fda1a7024ac42c8ca355c486d01/Data/qv6_long)（[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)）并汇总成逐题直方图。[作者求值脚本](https://github.com/m-schier/rlions/blob/0ff54cb1252b3fda1a7024ac42c8ca355c486d01/eval_table_qv_sat_opt.py)及[原实现检索](RLIONS_COMPARISON.md)提供重排规则。原文另有启发式基线与其他时间预算，见[全表复算](RLIONS_GAPS_COMPARISON.md)。原训练为 PPO，100 万次更新 × 250 个环境 × 40 步，合计 100 亿环境步。本次未取得策略权重。

## 归档重排能产生多大的差别

SAT 最优值平均 48.52 步。归档中 778,389 条均已求解，最短耗时约 0.037850 秒，任何三条的合计都超过预算。对每题分别计算所有可能的前两条有序组合，依据时间预算取第一条或前两条中的较优者。每次重排内不放回，50 次重排相互独立。按题卷积得到 5,000 次结果中各项的边际分布。原文没有指定重排种子。

| 相对 SAT 的差距 | 论文表 II | 旧种子 20261102 | 归档期望 | 期望减论文 | 95% 边际区间 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 最优 | 47.24% | 47.26% | 47.22886602% | -0.01113398 | 46.98–47.48% |
| 多 1 步 | 36.28% | 36.00% | 36.24392369% | -0.03607631 | 35.84–36.66% |
| 多 2 步 | 14.66% | 14.50% | 14.32167292% | -0.33832708 | 13.88–14.76% |
| 超过 2 步 | 1.82% | 2.24% | 2.20553737% | +0.38553737 | 1.94–2.48% |
| 平均差距（步） | 0.71 | 0.72 | 0.71504282 | +0.00504282 | 0.7098–0.7202 |

前四项差值单位为百分点。五项期望均超出原容差。前三项与平均差距仍落在各自区间，超过两步的 91 次低于区间下端 97 次。在固定归档和上述重排规则下，出现 91 次或更少的概率为 0.3547%。这是看到差异后计算的单项概率，不能据此作五项联合判断或认定论文有误。

曾把离散累计概率到达分位点后的下一格误作端点。改用首个达到目标概率的格点，并用逐次卷积核对了五组区间。预算边界严格遵循累计时间小于 0.1 秒的条件。

## 复算

从本方向目录执行。使用 Python 3.11.15，输出到新目录。本次使用 NumPy 1.26.4。第一条从归档计数计算，第二条读取原数据，需要先将 RLIONS 设为上面所列固定版作者仓库的根目录。

```sh
python3 -B scripts/rlions_short.py --replay results/rlions-short-20261215/metrics.json --output results/rlions-short-replay/metrics.json
python3 -B scripts/rlions_short.py --upstream "$RLIONS" --output results/rlions-short-new/metrics.json
python3 -B -m unittest discover -s tests -p test_rlions_short.py
```
