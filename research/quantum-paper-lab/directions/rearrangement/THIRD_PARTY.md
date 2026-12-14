# 原子重排：第三方来源与许可

优先直接调用固定版库或作者 checkout；保留源码副本时注明版本与许可，不另写同一算法。环境锁文件固定传递依赖，以下列出主要算法来源。

- [HiPARS](https://github.com/caps-tum/HiPARS)：LGPL-2.1；版本 `79173b22e10d2afac901c44d6f2e327414bea15c`。顺序与并行基线已运行：10 次规划、2 次已满、2 次原子不足。
- [SciPy](https://github.com/scipy/scipy)：BSD-3-Clause；本方向 PPO 环境版本 `1.13.1`。直接使用 `linear_sum_assignment` 和 `maximum_bipartite_matching`；MMH 阈值搜索按论文正文适配，HK/Jonker–Volgenant 求解调用 SciPy。二维分配与 MMH 共用 `scripts/assignment.py`；`scripts/transport_metrics.py` 复用 `pdist`/`squareform` 计算同步直线间距，并按论文公式补移动/交叉损耗预测，三种分配共用。1D 另保留定向可达费用和相邻调度，不复制或重写匹配、距离运算算法。
- [Stable-Baselines3](https://github.com/DLR-RM/stable-baselines3)：MIT；版本 `2.7.1`。已接入重排 PPO 和旧权重续训；训练、优化器状态与权重存取均由 SB3 完成，效果仍需按论文口径核对。
- [aod_vs_ripa Tetris](https://github.com/tim4431/aod_vs_ripa)：MIT，Copyright (c) 2026 tim4431；固定提交 `659a4de322a66cb072fe46df3c7ac2c5fb3f8e9a`。直接按文件加载 `src/scheduler/tetris/core.py` 的 `plan_tetris`，不复制算法，也不导入其整个调度项目。论文作者源码尚未确认；这是第三方参考实现，局限与选中原子约定见 [Tetris 对照](TETRIS_COMPARISON.md)。[固定版许可](https://github.com/tim4431/aod_vs_ripa/blob/659a4de322a66cb072fe46df3c7ac2c5fb3f8e9a/LICENSE)。

# 第三方来源与许可

![顺序规划和最小费用分配各由谁承担？ HiPARS，接收初始占据和目标阵列 → 顺序或并行计划，回放执行后检查最终占据。另一路从SciPy 匹配，接收原子与目标间的代价矩阵 → 源点到目标的分配，交由路径与间距计算继续评估。](figures/third-party.svg)

## HiPARS

- 来源：<https://github.com/caps-tum/HiPARS>
- 固定提交：`79173b22e10d2afac901c44d6f2e327414bea15c`
- 上游许可：LGPL-2.1，原文保存在 [licenses/HiPARS-LICENSE](licenses/HiPARS-LICENSE)。
- `configs/hipars.cfg` 原样复制该提交的 `scripts/sortingConfig.cfg`，保留上游许可。
- Python/C++ 算法从原仓库下载后在本地编译，本仓库不另行实现算法，不提交编译库。
- 唯一源码兼容修改在构建副本 `resorting_cpp/include/sort.hpp`：添加 `<bit>`，将私有 `std::__popcount` 替换为标准 C++20 `std::popcount`。补丁及前后 SHA256 写入构建记录。
- macOS 使用 spdlog 自带的 `SPDLOG_USE_STD_FORMAT` 编译选项，避开固定版 fmt 与本机 clang 的兼容问题；没有修改 spdlog/fmt 或规划逻辑。
- 适配层对目标已经填满、原子不足的输入提前返回；其余输入调用上游接口。上游返回 `None` 或抛出 Python 异常时保留原因。

## HiPARS 的构建依赖

版本在 `upstream.lock.json` 固定；完整源码及各自许可随上游子模块下载。

| 项目 | 提交 | 上游许可入口 |
| --- | --- | --- |
| Eigen | `fa201f1bb3e2c05271cfc00ceda7b6a0228c4af5` | [COPYING.README](https://gitlab.com/libeigen/eigen/-/blob/fa201f1bb3e2c05271cfc00ceda7b6a0228c4af5/COPYING.README)，主要 MPL-2.0，部分文件另有兼容许可 |
| pybind11 | `8b48ff878c168b51fe5ef7b8c728815b9e1a9857` | [LICENSE](https://github.com/pybind/pybind11/blob/8b48ff878c168b51fe5ef7b8c728815b9e1a9857/LICENSE)，BSD-3-Clause |
| spdlog | `51a0deca2c825f1d4461655a18bb37d6df76646d` | [LICENSE](https://github.com/gabime/spdlog/blob/51a0deca2c825f1d4461655a18bb37d6df76646d/LICENSE)，MIT；bundled fmt 自带许可 |

## macOS OpenMP

`scripts/fetch_openmp.py` 使用 conda-forge 的 LLVM OpenMP 21.1.8 osx-64 包。下载 URL 和 SHA256 固定在脚本中，解包只取所需普通文件；包元数据保存在 `.deps/openmp/package.json`。库不提交到 Git。

- [固定下载地址](https://api.anaconda.org/download/conda-forge/llvm-openmp/21.1.8/osx-64/llvm-openmp-21.1.8-h472b3d1_0.conda)
- 包 SHA256：`2a41885f44cbc1546ff26369924b981efa37a29d20dc5445b64539ba240739e6`
- [LLVM 21.1.8 OpenMP 上游许可](https://github.com/llvm/llvm-project/blob/llvmorg-21.1.8/openmp/LICENSE.TXT)：Apache-2.0 WITH LLVM-exception，另见文件内说明。

以上声明只记录第三方组件的实际来源，不替换其各自许可。

## atommovr 图 4

- 作者工程：[bernienlab/atommovr](https://github.com/bernienlab/atommovr)，固定提交 `cca2553985bb9d81b19cae9b83074df4816502f9`。主工程 MIT，原许可保存在 [AtomMovr 许可](licenses/AtomMovr-LICENSE)。
- 按该提交下载 Python 源码、测试、环境配置和 `paper_figures.ipynb`，逐文件记录 Git blob 与 SHA256，见 [来源记录](licenses/AtomMovr-SOURCE.json)。图 4 沿用上游原文件，当时未下载或编译 PPSU2023、bottled 等 C 子项目，也不把主工程 MIT 推及这些组件。
- 图 4 直接使用作者 `Hungarian()`、`BCv2()`、`UniformVacuumTweezerError`、运动计时与 `Benchmarking._run_benchmark_round`。Hungarian 的匹配调用 SciPy；本次独立环境的 SciPy 为 1.17.1，不覆盖本方向其他实验的环境。
- 本地脚本只拆分参数网格、保存结果、重画图，并为作者未指定 rng 的初态重采补入可记录的随机流。没有改变损耗参数、路径规划、成功定义或样本预算。与直接调用作者 `Benchmarking.run` 的七项输出对照见 [测试](tests/test_atommovr_fig4.py)。
- 环境：Python 3.11.15、atommovr 0.2.0；完整依赖见 [requirements-atommovr.lock.txt](requirements-atommovr.lock.txt)。作者实际生成原图的依赖版本与随机种子没有取得，不能把本地锁文件视为原图环境。
- 作者数据 `fig4_final_260505.nc` 独立重算，新仿真另存；来源、原图范围与结果见 [图 4 对照](ATOMMOVR_COMPARISON.md)。


## atommovr 图 3 和表 1

本轮从相同的作者提交编译 PPSU2023，调用其瓶颈匹配求解器计算时间下界。C 组件按上游单独许可使用，本仓库保存运行脚本、输入与结果。[作者 PPSU2023](https://github.com/bernienlab/atommovr/tree/cca2553985bb9d81b19cae9b83074df4816502f9/PPSU2023) · [图 3 复跑说明](ATOMMOVR_FIG3_COMPARISON.md)

图 3 原图由 Nikhil K Harle、Bo-Yu Chen、Bob Bao、Hannes Bernien 发布于 *Quantum* 10, 2177，按 CC BY 4.0 使用。保存原 SVG 以读取理论下界，从作者 NetCDF 提取其余三条曲线的均值。本文的并排对照图使用新绘制的曲线。[论文与许可](https://doi.org/10.22331/q-2026-07-29-2177) · [输入来源与哈希](results/atommovr-fig3-author-20261210/run.json)
