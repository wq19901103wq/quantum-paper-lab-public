# Peters 修订图 4d 的单次更新运算成本

从控制器结构和算术规则独立计算了六种控制器每次前向更新的标量运算数。作者值来自[固定提交 ad938ca](https://github.com/math2peters/deep_RL_cavity_feedback_cooling/tree/ad938ca8c7643891f7e21e0e93caba17471b89c9) 的 `data/source_data_fig4/operations.json`（`scripts/reproduce_fig4.py` 第 91 行读取，SHA-256 `4cf2053b682bdae27aa92971a8903e58168a0bb7f4e45d5ca2dc5969348882c1`）。此前 [冻结仿真](CAVITY_COMPARISON.md)沿用作者给出的 9、71、406、1,519、12,175、39,893,504。本次没有用这些值倒推常数。控制器式子取自同版 `src/evaluation/benchmark_controllers.py` 和给定 Kalman Joseph 式，计数程序为 [peters_operations.py](scripts/peters_operations.py)，测试为 [test_peters_operations.py](tests/test_peters_operations.py)。

## 口径、来源与预算

- 按作者规则，标量 `+ - × ÷` 与初等函数（exp、sqrt、tanh、sin、cos、min/max）各一次。每个 MAC 计乘加 2 次，偏置各 1 次，LeakyReLU 按作者 basis 每单元 1 次。`depth_action(x)=2*sqrt(clip(x,0.001,1))-1` 按 `min·max·乘2·sqrt·减1` 计 5 次。作者没有逐项说明截断的计数方式。
- 在简化估算中，共享前处理计 9 次，包括归一化 2 次、两路滑动平均各 3 次、均值差 1 次。作者只写“约 10”，本程序不补未说明的常数。非学习控制器不加这项前处理。
- 图 4a-b 沿用 [AuthorFig4.json](results/cavity-full-20261102/AuthorFig4.json)，核对同目录 `Fig4.json` 最大数值差 0。指标定义沿用 [peters-sac-20261212/protocol.json](results/peters-sac-20261212/protocol.json)，取 546 μs 最终幸存轨迹轴向能量、全部回合存活率。没有新增仿真或训练，只读已有 45 组冻结评估（每组 1,000 回合）的汇总。单次计数只估计算术量。

## 逐项对照

| 控制器 | 作者 ops | 本次 ops | 差值（本次−作者） | 分项与说明 |
| --- | ---: | ---: | ---: | --- |
| 微分 | 9 | 11 | +2 | 低通 3 + 差值 1 + 深度输入 2 + 深度映射 5。差 2 与作者深度映射不计 clip 相符 |
| 仿射 | 71 | 72 | +1 | 28 MAC=56，偏置 1，tanh 1，前处理 9，深度映射 5。clip +2、前处理 −1，净 +1 |
| Kalman | 406 | 318 | −88 | 预测 114 + Joseph 更新 186 + 控制读出 13 + 深度映射 5。作者只给约 200 次乘法的估算 |
| 小 MLP | 1,519 | 1,520 | +1 | 720 MAC=1,440，33 偏置，32 LeakyReLU，tanh 1，前处理 9，深度映射 5 |
| 大 MLP | 12,175 | 12,176 | +1 | 5,952 MAC=11,904，129 偏置，128 LeakyReLU，tanh 1，前处理 9，深度映射 5 |
| 粒子滤波 | 39,893,504 | 39,893,509 | +5 | 作者 `particle_basis` 各层合计 39,893,504，再加统一深度映射 5 |

粒子滤波按作者估算逐层展开。预测率 `512×328×(107+21)=21,495,808`，预报率 `512×208×107=11,395,072`，预测/预报子步开销 `512×64×146=4,784,128`、`512×50×80=2,048,000`，高斯变量 164,352，似然 `512×12=6,144`，合计 39,893,504。其中每次求值和子步开销使用作者给的近似常数。每个高斯变量只计一次会低估生成成本。

## 对照代码后发现的差异

图 4d 绘图程序直接读取估算表。为检查估算覆盖哪些步骤，另读同版[控制器](https://github.com/math2peters/deep_RL_cavity_feedback_cooling/blob/ad938ca8c7643891f7e21e0e93caba17471b89c9/src/evaluation/benchmark_controllers.py#L167)、[环境](https://github.com/math2peters/deep_RL_cavity_feedback_cooling/blob/ad938ca8c7643891f7e21e0e93caba17471b89c9/src/rl_env/environment.py#L571)和[调参记录](https://github.com/math2peters/deep_RL_cavity_feedback_cooling/blob/ad938ca8c7643891f7e21e0e93caba17471b89c9/data/source_data_fig4/tuning.json)。下文只分析常规更新，不含重置和首次观测。结果保存在 `source_update`。

- Kalman 估算把 Q 和 R 当作已知，源码在每一步重新计算。按稠密运算，量程、计数解码、下限、平方和除法增加 8 次，构造 Q 增加 10 次。加入后为 336 次，仍比作者估计少 70 次。实际幅值分母是模长加常数，原估算用下限比较，两种写法均计一次。控制方向在初始化时计算。
- 学习策略的 9 次是简化前处理。逐项展开稳态输入路径，两次移动平均各 4 次，三次归一化各 3 次，居中及缩放再加 3 次，共 20 次。这里不复用公共分母，忽略不进入观测的方差计算。若仅换这一项，三个网络的估算都增加 11 次。
- 粒子滤波的高斯抽样数为 512×(1+64×5)=164,352，与表内相同。延迟 7.3 µs、爬升 0.5 µs、控制周期 27.3 µs，前瞻时长为 20.95 µs。前瞻步数为向上取整的 64×20.95/27.3，即 50。两个区间都在延迟与爬升结束时多切两段。每段四次漂移求值，首阶段复用。因此前瞻为 4×52=208 次，与作者相同。预测段每粒子调用漂移函数 4×66=264 次，扩散函数 2×64=128 次。作者表的 328 次没有说明怎样合并两类调用。不能直接把这两个函数的调用数换算成同成本的 328 次。

## 与图 4a-b 的帕累托关系（仅本地诊断）

只比较六个有反馈控制器，不计 `none`。能量越低、存活率越高、运算越少越好。支配指所有目标不差且至少一项严格更好。

- 标准工况三目标下六种方法各有优势。微分运算量最低，仿射存活最高、粒子能量最低、大网络能量次低。
- 高温工况非支配集为微分、小 MLP、大 MLP、粒子。微分以 11 次运算在能量（219.670 对 229.630/228.710 μK）和存活率（83.40% 对 81.80%/82.70%）上同时支配仿射和 Kalman。

两目标前沿见 [comparison.csv](results/peters-operations-20261216/comparison.csv)：运算-能量前沿标准工况为微分、Kalman、小 MLP、大 MLP、粒子，高温为微分、小 MLP、大 MLP。运算-存活前沿标准工况为微分和仿射，高温为微分和粒子。高温粒子存活率最高（86.04%），但运算 39.9M 高于小 MLP 且能量更高，在运算-能量两目标中被小 MLP 支配。这里仅描述公开冻结队列的算术成本与指标关系，不说明因果、加速比或设备时延。

## 保留例外与限制

高温仿射冷却曲线仍有 3/100 时点超出原同时容限（0、0.0273、1.2285 ms），沿用 [PETERS_AFFINE_COMPARISON.md](PETERS_AFFINE_COMPARISON.md)。`status_scope=execution`，`paper_reproduced=false`。

初等函数每个计一次，对使用 exp/sqrt/tanh 的控制器偏宽松。LeakyReLU 按作者 basis 计一项。Kalman 总数和粒子每步近似成本仍未完全解释。向量化、并行、内存和流水线时延均未测量。完整数值见 [metrics.json](results/peters-operations-20261216/metrics.json)，协议见 [protocol.md](results/peters-operations-20261216/protocol.md)，运行记录见 [run.json](results/peters-operations-20261216/run.json)。

## 复跑

在 control 目录用 Python 3 标准库执行以下命令。

```sh
python3 -B scripts/peters_operations.py --output replay/peters-operations/metrics.json
python3 -B -m unittest discover -s tests -p 'test_peters_operations.py' -v
```

程序同时写同目录 `metrics.json` 与 `comparison.csv`。两次运行到不同临时目录，两文件均逐字节相同。
