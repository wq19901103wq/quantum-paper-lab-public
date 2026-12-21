# 编译与调度

![GINE 图网络编码门与连线，PPO 策略选择改写或停止。每次改写后再作决定。](figures/adaptive-passes.svg)

[代码目录](CODE_INDEX.md) · [2 篇逐篇状态](PAPERS.md) · [早期运行记录（节选）](RESULTS.md) · [第三方来源与许可](THIRD_PARTY.md)。4 项运行记录；总仓库 checkout 内可查看[体系文档](../../docs/README.md)。

- **PPO/GINE 自适应 pass 选择**：直接复用作者 pass、奖励与搜索，以 SB3/PyG 补齐本地小规模训练；同集比较固定流程、搜索和三个策略 seed 的训练前后结果。[方法与原文对照](ADAPTIVE_COMPILATION_COMPARISON.md)列出完整设置与限制。
- **tket 优化 pass**：3 种 pass × 8 电路；保留早期工具基线，与上述训练任务分开记录。
- [50 比特限时对照](RLIONS_QV_COMPARISON.md#50-比特的限时实测)。本地学习组和固定权重组逐题按时完成，分别少用 13.226% 和 11.875% 的搬运步数。复跑搜索需 C++17。原版 RLIonS 的限时表现仍未知。
- **RLIonS 离子搬运仿真**。从初态执行 422 条 [MQT 序列](RLIONS_MQT_COMPARISON.md)和 6,024 条[量子体积序列](RLIONS_QV_COMPARISON.md)。表 I、图 4–6 的均值和表 III 吻合。图 3 的一项平均值超差，未重训策略。[图 4–6 的置信区间](RLIONS_BANDS_COMPARISON.md)有 164 个端点吻合、3 个超差，另缺 1 个原图顶点。
- **RLIonS 作者测试与归档重算**：5 个测试文件共 14 项通过；另从作者归档数据重算了 100 个问题 × 50 次 shuffle 的结果表，RL 在作者 100 秒预算内达到最优的比例为 62.22%。缺少发布的策略权重，未运行原 100 万 PPO 更新训练。[RLIonS 对照](RLIONS_COMPARISON.md)。

`circuit_tasks.py` 为新旧编译任务共用矩阵误差，并为自适应编译的环境与评估提供原生门计数；`adaptive_compilation.py` 负责图和任务环境，PPO 与 GINE 内核直接采用现有库。RLIonS 的运输任务保持独立。

## 环境与运行

命令在本方向目录执行。锁文件为 Python 3.11、macOS ARM CPU 解析结果；其他平台应单独解析依赖。

基础 tket/RLIonS 环境：

```sh
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements.lock
```

自适应编译使用独立环境，并固定作者源码：

```sh
python3.11 -m venv .venv-rl
.venv-rl/bin/python -m pip install -r requirements-rl.lock
git clone https://github.com/Quantinuum/rl-for-adaptive-circuit-optimisation.git \
  .upstream/rl-for-adaptive-circuit-optimisation
git -C .upstream/rl-for-adaptive-circuit-optimisation checkout \
  6d6ad91fda4a95eebeae0b2ce748747042cdfcbc
```

该仓库没有声明许可；源码留在忽略的外部 checkout，不打包进子仓库。它提供 pass、奖励与搜索，没有 PPO/GNN、数据生成器或权重。Quantinuum 后端使用离线 `H2-1` 配置，不提交设备任务；为保持输入布局，默认编译基线跳过末尾仅用于 QASM 的删位/重编号步骤。

随后在**总仓库**运行，输出目录必须尚不存在：

```sh
python3 scripts/run_experiment.py compilation-adaptive \
  --upstream directions/compilation/.upstream/rl-for-adaptive-circuit-optimisation \
  --output directions/compilation/results/local-adaptive --timeout 3600
python3 scripts/run_experiment.py compilation-tket \
  --output directions/compilation/results/local-compilation-tket
python3 scripts/run_experiment.py compilation-rlions \
  --upstream .upstream/compilation-rlions \
  --output directions/compilation/results/local-compilation-rlions
```

RLIonS 的克隆地址和提交见总仓库 `catalog/experiments.json`。所有上游已跟踪文件必须保持干净，依赖与作者源码均不打包。

自适应编译默认训练 64 电路、验证 16、测试 32、外推 16，另有零门输入；每族使用不同宽度，seed 7/19/43 各训练 2,048 步。结果保存输入/输出电路、逐次动作、时间、门数和三个模型。可在本方向目录直接执行小样本试跑（不生成统一入口的 `run.json`）：

```sh
.venv-rl/bin/python scripts/run_adaptive_compilation.py --smoke \
  --upstream .upstream/rl-for-adaptive-circuit-optimisation \
  --output results/local-smoke/metrics.json
```

`PAPERS.md` 从总仓库目录生成。小规模参考实现与论文完整复现分别记录；本方向尚无完整论文复现。
