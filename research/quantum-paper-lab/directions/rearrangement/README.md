# 原子重排

## 每个原子该送到哪个目标位点？

![同一组位点有两种匹配。最小总长得到 6 和 2 两段，MMH 得到 5 和 5 两段。](figures/minimax-matching.svg)

两幅图的格距相同。若同步搬运受最长路程限制，右边的分配把最长距离从 6 格降到 5 格。MMH 先求能覆盖所有目标的最小距离上限，再在该上限内最小化距离平方和。图中数字来自教学算例，论文对照使用下方运行文件。

[算法源码](scripts/assignment.py) · [和原论文的对照](MINIMAX_COMPARISON.md) · [分配距离与耗时](results/minimax-20261027/metrics.json)

## 本方向的实现与运行

直接复用 [HiPARS](https://github.com/caps-tum/HiPARS) 的 Python/C++ 规划器、[第三方 Tetris 核心](https://github.com/tim4431/aod_vs_ripa)、SciPy 匹配与 SB3 训练器。这里补论文任务适配、固定版本运行与结果记录，逐篇区分参考实现和完整复现。

[逐篇实现登记](PAPERS.md) · [早期运行记录（节选）](RESULTS.md) · [PPO 四组方法对照](PPO_METHOD_COMPARISON.md) · [MMH 分配与损耗对照](MINIMAX_COMPARISON.md) · [Tetris 并行位移对照](TETRIS_COMPARISON.md) · [代码目录](CODE_INDEX.md) · [第三方来源与许可](THIRD_PARTY.md)。

公共计算放在 `scripts/assignment.py`（二维输入、SciPy 匹配与距离统计）、`scripts/transport_metrics.py`（三种分配共用的同步直线间距和损耗预测）、`scripts/paper_1d.py`（初态、动作评估与统计）和 `scripts/ppo_training.py`（训练记录与诊断）；论文环境、方法差异、运行入口分别保留。总仓库 checkout 内可从[体系文档](../../docs/README.md)查看五方向关系。

## 已运行的范围

HiPARS 输入为二维二值占据数组和矩形目标区。运行上游 `Sorting.sort_sequentially` 或 `Sorting.sort_parallel`，记录初末占据、原始移动对象、规划时间，并检查目标填满与原子数不变。

目标已满直接返回 `already_filled`；原子不足返回 `insufficient_atoms`，两者均不调用 C++。真正调用后未得到完整方案保留为 `planner_failed`，最终占据不合法为 `invalid_result`。失败不会从结果中删除。

首轮 14 条记录：10 条规划成功，2 条无需搬运，2 条原子不足。所有真正需要搬运的样例均通过上述检查。另已接入 SciPy 最小费用匹配、AAAI 2026 MMH 两阶段分配与 SB3 PPO 1D 参考训练；PPO 短程训练未收敛。MMH 和两种距离基线已补同步直线间距与论文损耗预测；CNN 和全息网络的后续实现见下文，HiPARS 的原始范围不变。

Tetris 另直接调用第三方 MIT 核心，复用 `assignment.py` 的输入转换与 SciPy 顺序距离对照。两种图案各五规模、共 1,000 初态：985 选中原子计划回放成功，15 原子不足。原回放仅验证选中原子的离散批次；已在归档计划上补算分批连续间距、多余原子阻挡与运动段时间，并按原文 §III 常数换算顺序串行与 Tetris 总时间对照（紧凑 L=32 加速比 5.72、交错 1.89）。不表示被忽略的原子已被清除或完整阵列无碰撞。

PPM（Optics Express 33, 50034 (2025)）按论文 §2 完成纯软件参考实现：reduced 位置匹配（Manhattan 代价加对角罚、矩形源 0.01 沿行系数）、单转角路径规划、轨迹修正级联激活、最远优先同批并行调度。论文条件与归档 Tetris 同输入共 2,985 条：交错小阵列装配率 96/100（L=4）、L=8 65/97，密度升高后本地调度成功率下降；成功子集步数与位移和原文拟合同量级。作者源码未公开，调度细则为本地约定，详见 [PPM 对照](PPM_COMPARISON.md)。

CNN 分配（Appl. Sci. 14, 7877 (2024)）按论文 §2–§4 完成参考实现：SciPy Hungarian 生成最优标签（α=2 代价等价子矩阵）、数位拆分编码、小型 CNN 以 MSE+Adam 训练。10×10 单位置准确率 57.62%、13×13 14.36%、21×21 7.95%；CNN 前向较 SciPy 求解快 3.2–3.7 倍，准确率随规模下降的趋势与原文一致；本地数据集远小于论文，不逐点可比，详见 [CNN 对照](CNN_COMPARISON.md)。

AI 全息图生成（PRL 135, 060602 (2025)）已修正 WGS、扩展裁剪、SLM 相位投影及非零计时输入。小规模 CNN 相位误差标准差为 0.305812 rad，仍高于原文约 0.2 rad；原“4.5× 加速、支持恒定耗时”结论撤回。数据规模和效果不一致，不能用前向更快推断同等质量或端到端优势，详见 [全息 AI 对照](HOLOGRAM_AI_COMPARISON.md)。

新增 [QRM 象限重排](QRM_COMPARISON.md) 的功能仿真与失败诊断、[AtomFlow](ATOMFLOW_COMPARISON.md) 的作者 C++ 功能测试，以及 [Fast Assembly](FAST_ASSEMBLY_COMPARISON.md) 的原条件与缺项整理。各论文的原始算法、其他论文基线和本地补定分别记录，不把软件功能时间替代 FPGA 周期结果。

## 安装与构建

命令均在本方向目录执行。需 Git、Python、C++20 编译器与 OpenMP。已验证环境：macOS x86_64 Python 3.10.9、Apple clang 21、NumPy 1.26.4、LLVM OpenMP 21.1.8。Python 为 x86_64 时不能混用 arm64 的 Homebrew OpenMP。

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-build.txt
```

macOS x86_64：下载固定校验值的 OpenMP 至本方向 `.deps/openmp`，不更改系统依赖。需要 Xcode Command Line Tools 与包含 C++20 标准头文件的 SDK。

```sh
.venv/bin/python scripts/fetch_openmp.py
.venv/bin/python scripts/build_hipars.py --omp-prefix .deps/openmp
```

OpenMP 已下载时直接执行构建命令；下载脚本拒绝覆盖现存目录。若使用其他匹配架构的 OpenMP，可传入其 prefix。macOS arm64 未验证，不能运行上述 x86_64 下载器。

Linux 构建入口（本轮未验证，需已安装支持 C++20 的 GCC/G++ 和 OpenMP）：

```sh
.venv/bin/python scripts/build_hipars.py
```

构建脚本下载 `upstream.lock.json` 中固定提交及依赖；也可用 `--source /path/to/HiPARS` 复用已有的干净、同版本 checkout。构建只在 `.build/` 副本里做标准库兼容修改，不改上游算法或源 checkout。旧构建保留为备份；安装后实际导入扩展，才生成 `.build/manifest.json`。

扩展只安装进当前 `.venv`，不分发二进制 wheel。macOS 扩展记录本地 OpenMP 路径，因此搬动目录后应重新构建。

## 运行

```sh
.venv/bin/python scripts/run_baseline.py --output results/local-smoke.json
.venv/bin/python -m unittest discover -s tests -p test_baseline.py -v
```

输出文件若已存在会拒绝覆盖，可指定新文件名。`local-*.json` 默认不提交，归档结果可采用其他名字。规划失败或结果不合法会保留 JSON 并返回非零退出码。

指定自己的输入：

```sh
.venv/bin/python scripts/run_baseline.py \
  --suite configs/smoke.json --method sequential --output results/local-sequential.json
```

JSON 格式参考 `configs/smoke.json`。`occupancy` 只含 0/1，`target` 为 `[起始行, 结束行, 起始列, 结束列]`，结束位置不包含在目标内。样例工具限制每个数组最多 4096 格；该限制不代表已验证所有大小与几何的性能。

运行前核对已加载二进制的 SHA256、构建记录与源码锁定文件。报告保存全部输入、配置、版本和结果。上游并行实现内部设置 `NUM_THREADS=8`，不能声称单靠 `OMP_NUM_THREADS` 就能限制它。

## 怎样解读结果

- `planning_seconds` 是单次调用墙钟时间，包括 Python/C++ 接口，没有统计置信区间。
- `move_count` 的顺序模式是移动对象数，并行模式是搬运批次数，不能直接互比，也不能与 PPO 相邻动作数互比。
- 最终占据检查不能替代逐步轨迹、碰撞、AOD 波形或真实原子存活率验证。
- 本方向提供后续论文接入的传统基线。作者代码、训练权重、数据和装置的缺项分别写在 `PAPERS.md`，本轮未将任何论文标为已复现。

## 分配、PPO 与 Tetris 接入

使用独立的 Python 3.11 环境 `.venv-rl`，保留上面 HiPARS 的 `.venv`：

```sh
python3.11 -m venv .venv-rl
.venv-rl/bin/python -m pip install -r requirements-rl.lock
```

从总仓库运行：

```sh
python3 scripts/run_experiment.py rearrangement-assignment --output directions/rearrangement/results/local-assignment
python3 scripts/run_experiment.py rearrangement-minimax --output directions/rearrangement/results/local-minimax
python3 scripts/run_experiment.py rearrangement-ppo --output directions/rearrangement/results/local-ppo
python3 scripts/run_experiment.py rearrangement-ppo-comparison --output directions/rearrangement/results/local-ppo-comparison --timeout 1200
python3 scripts/run_experiment.py rearrangement-ppo-method-comparison --output directions/rearrangement/results/local-ppo-method --timeout 1200
```

默认 PPO 只训练 8,192 步并评估留出种子。已运行结果为随机策略 8/8 成功、确定性 PPO 0/8；当前不能视为有效重排策略。网络与环境按论文 1D 描述构造，优化与保存/加载直接复用 SB3；奖励未明确处的假设在结果记录中列出。分配基线直接使用 SciPy 的 Jonker–Volgenant 实现，不含移动调度。

`rearrangement-minimax` 按论文描述先最小化最长距离，再最小化该阈值内的距离平方和；与欧氏距离和、平方和基线共用 `assignment.py`。三组论文尺度各使用 20 个自建输入，完整条件和结果见 [MMH 对照](MINIMAX_COMPARISON.md)。分配成功不表示无碰撞搬运或硬件组装成功。

`rearrangement-minimax-transport` 复用已存分配，仅补算三种方法共用的同步直线间距与论文损耗公式，不重新匹配。默认读取 `results/minimax-20261027/` 中的 180 条 μm 尺度记录。从总仓库执行：

```sh
python3 scripts/run_experiment.py rearrangement-minimax-transport \
  --output directions/rearrangement/results/local-minimax-transport
```

新结果保留汇总和逐原子数组；旧结果不改写。三尺度 MMH 模型存活比例为 87.98%/52.08%/26.04%，原文为 87.51%/91.12%/83.20%。本地中、大尺度损失主要来自移动距离和总步数项；作者初态、TDH 目标函数与采样条件尚未确认，不能据此称已复现。

新增 `rearrangement-ppo-comparison` 复用上述旧权重继续训练 65,536 步，按论文口径分开统计成功、尝试动作与实际移动，并对 8 个规模各 1,000 初态运行 SciPy 定向匹配和相邻调度。详情及仍缺少的条件见 [PPO 原文对照](PPO_COMPARISON.md)。这是独立传统对照；作者 A* 尚未确认。

`rearrangement-ppo-method-comparison` 从同一 73,728 步权重运行默认、一步 TD critic、argmax 采集及组合四组，各追加 16,384 步。正式结果已归档，确定性均 0/1,000；阅读结果无需重训。[四组方法对照](PPO_METHOD_COMPARISON.md)区分原文描述、本地约定、共同实验条件与未完成原因。

PPO 评估和调度测试使用 `.venv-rl`，与 HiPARS 测试环境分开。在本方向目录执行：

```sh
.venv-rl/bin/python -m unittest discover -s tests -p test_paper_1d.py -v
```

Tetris 固定上游提交后使用相同 `.venv-rl`，不需要上游整个调度器的依赖。从总仓库执行：

```sh
git clone https://github.com/tim4431/aod_vs_ripa.git .upstream/tetris
git -C .upstream/tetris checkout 659a4de322a66cb072fe46df3c7ac2c5fb3f8e9a
python3 scripts/run_experiment.py rearrangement-tetris \
  --upstream .upstream/tetris --output directions/rearrangement/results/local-tetris
```

正文指标是各批最大单原子位移之和，不是批次数。默认 1,000 个无条件 Bernoulli(0.5) 初态保留全部失败，完整计划压缩存于 `cases.jsonl.gz`。条件、来源、一次运行与三个必要测试见 [Tetris 对照](TETRIS_COMPARISON.md)。
