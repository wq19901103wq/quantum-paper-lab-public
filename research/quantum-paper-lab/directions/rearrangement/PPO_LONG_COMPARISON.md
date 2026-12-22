# 一维原子重排：PPO 续训至 139,264 步的四组方法对照

[方向入口](README.md) · [90,112 步四组对照](PPO_METHOD_COMPARISON.md) · [论文与 A* 对照](PPO_COMPARISON.md)

在[73,728 步 checkpoint](results/ppo-comparison-20261027/ppo_continued.zip) 上，将 `sb3_default`、`one_step_critic`、`argmax_collection`、`argmax_one_step` 四组各追加 **65,536 步**至 **139,264 步**，检验延长预算能否消除无效动作死循环并接近原文 Table 3 的 50 位点 PPO 结果（72±26 次搬运，A* 为 75 次）。

## 原文、模型与共同条件

沿用 [PPO 方法对照](PPO_METHOD_COMPARISON.md)的环境和超参数：50 位点一维阵列，独立装载率 0.6，填满中央 40%，不屏蔽无效动作，回合上限 10,000 次尝试。确定性评估使用 seed 19100–20099 的 1,000 个初态；随机诊断本轮扩大为 100 个初态（旧记录为 32 个，分母不同，分别列出）。论文 Table 3 报告 50 位点 PPO 为 **72±26 次搬运**，A* 为 **75 次**；原文未给训练步数与回合成功率，本地 SB3 默认实现与原文 Eq. 7 / Algorithm 2 的差异见方法对照。

## 原文与本次结果

| 分支 | 续训完成回合（成功/总数） | 确定性成功 / 1,000 | 随机成功 / 100（旧 / 32） | 随机成功回合平均搬运数 ± 标准差 | 与原文 PPO 72 的差值 |
| --- | ---: | ---: | ---: | ---: | ---: |
| `sb3_default`（抽样 + λ-return） | 12 / 16（旧 4/4） | 0 | 21 / 100（旧 24/32） | 93.05 ± 27.27（旧 113.21 ± 26.89） | +21.05 |
| `one_step_critic`（抽样 + 一步 TD） | 7 / 10（旧 2/2） | 0 | 67 / 100（旧 25/32） | 120.78 ± 26.79（旧 118.60 ± 24.32） | +48.78 |
| `argmax_collection`（argmax + λ-return） | **0 / 6**（旧 1/1） | 0 | 95 / 100（旧 24/32） | 119.59 ± 29.59（旧 114.54 ± 26.58） | +47.59 |
| `argmax_one_step`（argmax + 一步 TD） | **0 / 6**（旧 1/1） | 0 | 95 / 100（旧 28/32） | 118.82 ± 31.85（旧 114.54 ± 26.54） | +46.82 |

注：论文 A* 为 75 次；本地精确最短路在 50 位点可解初态上约 71.49 次，仅作补充参照。随机成功回合搬运数只统计成功子集，不代替论文的全样本计分规则。

## 结论与发现

1. **延长到 139,264 步仍未解除确定性死循环。** 四组在 1,000 个留出初态上的确定性成功率全部为 0。在 1,000 个初态的初始动作诊断中，`argmax_collection` 有 1,000 例全部输出位置 43，`argmax_one_step` 有 994 例输出位置 43，其中约 75% 为无效动作。
2. **按字面 argmax 采集会切断训练中的成功样本。** 两个 argmax 分支在追加的 65,536 步里各只走完 6 个训练回合，且 **6/6 全部因死循环超时**，没有一条成功轨迹进入后续更新；按分布抽样的两组分别有 12/16 和 7/10 回合成功。随机评估（从概率分布采样动作，能跳出死循环）中 argmax 两组达 95/100，提示确定性策略可能卡住。[随后补做的均匀对照](PPO_POLICY_COMPARISON.md)在 1,000 例中成功 973 例，单看抽样成功率不足以判断网络学会了什么。
3. **与原文 72±26 次仍有差距。** 成功子集的随机搬运数最低为 `sb3_default` 的 93.05 次，且四组的确定性策略均不可用。作者奖励聚合方式、完整训练回合预算及权重仍未取得，本论文保持部分复现。

## 复算

归档了四组的 `training-progress.json`、`training.monitor.csv` 与总 `metrics.json`（模型 zip 未入库，可用 `run_ppo_method_comparison.py --additional-timesteps 65536` 重新生成）：

```sh
python3 -B scripts/ppo_long.py \
  --metrics results/ppo-long-20261216/metrics.json \
  --output results/ppo-long-20261216/summary.json
python3 -B -m unittest discover -s tests -p 'test_ppo_long.py'
```

逐项数值见 [summary.json](results/ppo-long-20261216/summary.json) 与 [comparison.csv](results/ppo-long-20261216/comparison.csv)。
