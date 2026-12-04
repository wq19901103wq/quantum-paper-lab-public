# 代码结构与公共接口

[文档导航](README.md) · [函数与模块目录](CODE_INDEX.md)

![知识库怎样把论文、代码和一次运行连起来？ 知识索引，主题关联文档、论文和实验 ID → 分为「论文目录，保存来源、实现状态和可复用项目」和「实验与运行目录，定位方向脚本、运行命令和输出路径」两路 → 读一次具体比较，回到报告、源码、run.json 和 metrics.json。](assets/guide-architecture.svg)

## 仓库分工

```text
quantum-paper-lab/
├── README.md                 总入口、安装与当前进展
├── PAPERS.md                 逐篇状态总索引（生成）
├── docs/                     研究体系、结构、运行与开发说明
├── catalog/
│   ├── papers.json           论文版本、源码关系、实现范围与缺少条件
│   ├── projects.json         第三方项目、许可与版本
│   ├── experiments.json      实验 ID、方向、脚本、环境与上游提交
│   └── runs.json             已归档运行及指标文件位置
├── scripts/                  总入口、清单读取和文档生成
└── directions/               五个研究方向的源码与报告
    └── <direction>/
        ├── README.md         本方向安装与用法
        ├── PAPERS.md         本方向论文说明（生成）
        ├── CODE_INDEX.md     从源码注释生成的接口目录
        ├── RESULTS.md        结果解读与限制
        ├── THIRD_PARTY.md    复用来源、许可与本地适配
        ├── scripts/          运行脚本、任务环境与公共计算
        ├── configs/          有独立配置的实验使用此目录
        ├── tests/            必要的计算回归样例
        └── results/          归档的命令、日志、指标与模型
```

上游 checkout、`.venv*`、`.build` 和 `.deps` 留在本地且不打包进源码。并非每个方向都有全部目录；没有实际需要时不创建空层次。现有脚本路径保持可用。

总仓库只负责文献关系、运行入口、方向版本和文档。每个方向拥有自己的计算模块与依赖环境，可以独立 checkout；不能用 `../../...` 导入另一个子仓库的 Python 实现。跨方向复用先采用已有依赖或文件格式，待实际出现稳定接口时再考虑独立包。

## 已共用的计算

| 模块 | 使用者 | 输入 → 输出 | 假设与边界 |
| --- | --- | --- | --- |
| [assignment.py](../directions/rearrangement/scripts/assignment.py) | 传统二维分配、MMH 与 Tetris 的输入/顺序对照 | 二值占据/目标矩形 → 坐标；坐标/目标函数 → 一一分配、最长距离、距离和/平方和、规划秒数 | MMH 先最小化最长距离，再最小化平方和；允许多余原子是本地扩展；没有轨迹、碰撞或损耗模型 |
| [transport_metrics.py](../directions/rearrangement/scripts/transport_metrics.py) | 欧氏距离和、平方和、MMH 的已存分配；Tetris 的已存批次 | 初末坐标 → 同组/跨组连续最小间距；MMH 另计算移动/交叉损耗与预计存活数 | 几何沿用输入长度单位，复用 SciPy；Tetris 包含静止选中原子和多余原子。损耗公式仅用于 MMH 等分配模型，不能直接套到 Tetris |
| [paper_1d.py](../directions/rearrangement/scripts/paper_1d.py) | 三个 PPO 运行入口；1D 传统对照 | `seeded_inputs`：规模和 seed → 初态；`evaluate_episode`：初态和动作函数 → 成功、动作数、搬运数、奖励；`summarize` → 统计 | 保留失败初态；冻结且仅依赖状态的确定性策略才允许循环快进；一步搬运与尝试动作分开 |
| [ppo_training.py](../directions/rearrangement/scripts/ppo_training.py) | 续训对照与四组方法对照 | SB3 callback → 完成回合与进度；策略/初态 → 动作诊断；固定奖励样例 → 折扣回报 | 不修改策略、不掩码动作；奖励反例只说明本地相加解释的激励 |
| [detection_protocol.py](../directions/imaging-readout/scripts/detection_protocol.py) | 五种传统检测与 CAPS | 合成图像/标签、校准分数 → 阈值；预测/标签 → FP、FN、分母、错误率 | 校准与测试 seed 分开；输入为 `(frames, sites)`；阈值为严格 `>`；同分取最小候选 |
| [optimization.py](../directions/control/scripts/optimization.py) | 无噪声基线与带噪优化器对照 | 目标对象记录调用；`run` 调用现成优化库，EI 配置显式列出 | 最小化、边界 `[-3,3]`；初始化计入预算，CMA/PSO 支持最后非整批调用；不代表真实装置 |
| [rydberg_control.py](../directions/control/scripts/rydberg_control.py) | 里德堡 IU/TU、随机动作、固定脉冲及 CMA-ES 搜索 | 四能级模型/四维动作 → 密度矩阵、占据积分、回报；固定脉冲 → 四基态和六叠加态重叠 | 复用 QuTiP/SciPy；搜索可只传播四基态，最终补六叠加态并用完整 Lindblad 重算；无泄漏重归一化，基态分数不是过程保真度 |
| [circuit_tasks.py](../directions/compilation/scripts/circuit_tasks.py) | tket 基线、PPO/GINE 编译对照 | 原生电路 → 双比特门数；矩阵对 → 去全局相位误差；固定 seed → 四族小电路 | 原生门为 ZZPhase/Rz/PhasedX；生成器是本地示例，非作者训练集 |
| [decoder_metrics.py](../directions/qec/scripts/decoder_metrics.py) | Stim/PyMatching 与 GraphQEC/BP+OSD | `(shots, logical_observables)` → 错误数、未纠正错误数、分母；计数 → Wilson 区间 | 一个 shot 内任一逻辑位错只计一次块错误；置信区间要求独立 shot |

`catalog_io.py` 只是把原来文档生成器中的清单读取逻辑移出，让文档和看板读取同一份数据；本次没有扩展清单规则。`run_experiment.py` 继续共用输出目录、进程超时、环境记录和日志保存，不另建运行框架。

`run_minimax_transport.py` 直接读取旧 `metrics.json` 与 `assignments.npz`，不再调用匹配求解器；论文的损耗系数和默认步长留在 `transport_metrics.py` 的明确参数与注释中。匹配目标和搬运评分分开，后续分配算法可复用同一评分口径。

`run_tetris.py` 共用 `assignment.py` 的坐标转换与 SciPy 顺序距离对照；`tetris.py` 直接按文件加载第三方 `plan_tetris`，适配失败原因和选中原子的离散批次回放。完整计划压缩存入 `cases.jsonl.gz`，不复制上游算法。

`run_tetris_transport.py` 读取上述归档，不重跑规划或匹配；`tetris_transport.py` 按固定原子身份逐批更新位置，调用公共几何公式比较移动原子彼此、移动与静止选中原子、移动与多余原子的连续间距。跨组距离只算当前批次有关的原子对，避免每批重复所有静止原子对。结果保存为 `transport.jsonl.gz`，清除全部多余原子仅作为明确的软件假设，清除路径和耗时没有实现。行列阶段顺序执行、每批同步插值；运动段时间不含硬件流水线，未混用 MMH 的损耗系数。

`run_tetris_timing.py` 同样只读归档：`tetris_timing.py` 把已存批次与独立分配按论文 §III 常数（30 μs/格、35 μs/转移、相机与像素行延迟）换算成顺序串行和 Tetris 总时间，顺序口径与 Tetris 同价（每移动对也付转移与起始开销），输出加速比和五点规模标度拟合。起始开销是求和上限、未建模流水线重叠，属软件换算而非硬件计时。

`run_ppm.py` 直接按论文文字描述实现 PPM：`ppm.py` 用 SciPy `linear_sum_assignment` 做 reduced 位置匹配（Manhattan 代价、对角加罚 L、矩形源 0.01 沿行系数），单转角路径规划避开未激活静态原子，被静态封死的配对按轨迹修正级联激活阻挡原子；调度取最远原子优先、同线相容原子同批执行（同向保序、反向区间不相交、扫掠不穿静止者）。匹配与调度细则中论文未公开的部分是明确的本地约定；输出装配成功率与步数/位移/最长路径，失败保留在分母。

`run_cnn_assignment.py` 按论文 §2–§4 实现 CNN 分配：`cnn_assignment.py` 用 SciPy Hungarian 在原子×目标子矩阵上求最优标签（等价替代论文带 M 罚的全矩阵），按论文做数位拆分编码，`AssignmentCNN` 是通道数明确记录的小型参考网络（MSE + Adam）；评估复用论文 Table 1 的口径（单位置准确率与 ≥98%/≥99%/无缺陷样本比例），并计时对照 SciPy 求解与 CNN 前向。数据集规模与训练预算是本地默认值，远小于论文。

`run_hologram_ai.py` 按论文 Fig.3 实现 AI 全息图生成：`hologram_ai.py` 在 SLM 分辨率网格上做相位型 Gerchberg-Saxton 迭代（远场光镸处约束 sqrt(w)·e^{iφ}，非光镸区按 feedback 衰减），监督为移位远场全图；`HologramCNN` 为 3 输入卷积 + 3 残差块 + 输出卷积的全卷积网络，振幅 L1 + 相位 L2 损失。与论文的差异明确记录：不做 8× 计算空间上采样与中心裁剪，网络宽度/轮数/数据集为本地默认。评估给出光镸相位误差 std、归一化幅度相对误差、强度不均匀度、派生全息图相位型可行性与全局位置偏差，并计时对照 WGS、检验前向耗时随光镸数的平坦性（常数时间口径）。

`optimizer_benchmark.py` 为带噪对照提供独立的景观/噪声随机流和评分：观测损失决定推荐点，真值仅事后评估；`run_optimizer_benchmark.py` 复用公共算法适配器，保存每组调用轨迹与重复统计；绘图只读已存指标。GP 与 EI 直接调用 sklearn / BayesianOptimization，不另写算法内核。

`run_rydberg_control.make_model` 供主训练和后续对照共用 TRPO 设置，`log_std_init` 默认仍为 0。`run_rydberg_exploration.py` 复用该构建器、训练回调、原动力学和固定脉冲评分，只调整初始探索标准差；旧基线读归档，首批拆解从现成 rollout buffer 取得原始动作、奖励、critic 值和 advantage。最终动作边界记录沿用 `run_rydberg_diagnostics.action_trace`，没有另写 TRPO 或物理模型。

`run_rydberg_gate_objective.py` 只读 14 条旧固定脉冲和零驱动，共用 `Dynamics.advance(exact=True)` 传播 16 个逻辑矩阵单位，末端投影形成四维通道。`logical_channel` 返回 QuTiP superoperator；`channel_outputs` 接受复输入矩阵；`gate_metrics` 调用现成 process_fidelity，并以 (4Fe+Tr E(I)/4)/5 保留泄漏计算 Haar 均值。输出后单控制位理想相位只作解析诊断，不修改原脉冲或训练目标；通道、Choi 与相干矩阵按每条脉冲归档。

## 调用关系

```text
catalog/experiments.json
  → scripts/run_experiment.py
  → 方向自己的 Python 环境 + scripts/run_*.py
  → 本方向公共计算 + 论文任务适配 + 固定版本第三方算法
  → 新目录中的 metrics.json、run.json、run.log

catalog/papers.json + projects.json + runs.json
  → catalog_io.load_catalog
  → render_catalog.py / export_dashboard.py

自有 scripts/*.py 的签名与注释
  → render_code_index.py → docs/CODE_INDEX.md + 各方向 CODE_INDEX.md
```

## 保留论文差异的位置

重排的状态转移与相加奖励在 `ppo_environment.py`；argmax 采集、一步 TD critic 及 BatchNorm 诊断在 `ppo_method.py`；原文参数与未明确条件在 `configs/ppo-*.json`。这些内容影响论文含义，不塞进通用 evaluator。HiPARS 二维规划仍使用作者接口，不强制包装成 PPO 动作。

编译方向的 `circuit_tasks.py` 为新旧任务共用矩阵误差，为自适应编译的环境与评估提供原生门计数，另含本地小电路生成器。`adaptive_compilation.py` 负责图特征、Gymnasium 任务和 SB3/PyG 适配；作者 pass、奖励和搜索直接从外部 checkout 导入。`run_adaptive_compilation.py` 负责固定对照、三个 seed 的训练前后评估与归档；默认编译流程只跳过 QASM 输出的删位/重编号步骤，保留全部门优化。RLIonS 的运输任务仍独立。
