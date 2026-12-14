# 纠错与神经解码：第三方来源与许可

![采样器、匹配器和作者权重各在哪里用？ 仿真电路，Stim 给出检测事件和逻辑真值 → 匹配解码，用 PyMatching 推断并对照逻辑翻转。另一路从作者实验归档，读取四轮存储数据和对应模型权重 → 神经集成，按归档规则合并预测，重算论文图表。](figures/third-party.svg)

[等待代价脚本](scripts/waiting_cost.py)复用 Clifft 0.7.0 / Stim 1.16.0 的旧模型与 shots，用 NumPy 1.26.4 组合独立有效通道，没有重新实现采样器或复制作者解码算法。两项实验仅作为时序与指标背景：Muniz 等 [arXiv:2506.09936v1](https://arxiv.org/html/2506.09936v1)、Lee 等 [arXiv:2606.24869v2](https://arxiv.org/html/2606.24869v2)；未采用其未取得的控制代码、逐次 herald 数据或物理参数标定。实际阅读范围和版本见[报告](WAITING_COST_COMPARISON.md)及知识索引。

## 魔态蒸馏

[仿真与对照](BRAVYI_KITAEV_COMPARISON.md)按 [Bravyi 与 Kitaev v2](https://arxiv.org/abs/quant-ph/0403025v2) 第 V、VI 节独立实现。2026-12-13 读取[预印本源包](https://arxiv.org/src/quant-ph/0403025v2)中三条折线和两条基线，保存[逐点坐标](results/bravyi-kitaev-20261213/comparison.csv)及[原文件摘要](results/bravyi-kitaev-20261213/metrics.json)，本地重画。下列独立工程只供交叉核对，均未复制源码入库。

- [Naohnakazawa/T-type-distillation](https://github.com/Naohnakazawa/T-type-distillation/blob/3c0ec959ab0f3f96a5613165d327f2e4ac138bb2/five_qubits_code_T_type_distillation.py)，Apache-2.0。读取五比特码的稳定子与线序，未运行 Qiskit 电路。
- [vishal1601-2005/magic-state-distillation-15to1](https://github.com/vishal1601-2005/magic-state-distillation-15to1/blob/ac1bda16bf4196f5769e8fb9fce3b1ba0780dab8/magic15/distill.py)，该版本未见明确许可。临时运行 `magic15/distill.py` 的接受串枚举与单轮概率计算，未采用其他电路或噪声模型。文件 SHA-256 为 `9cbe8db5b032ee8ebc8930b6fe4975413bf37b6a3fa0b8f6a130f05247e8d172`。

## 表面码编码电路

[Colmenarez 等图 5](COLMENAREZ_COMPARISON.md)直接读取下列原包中 `noisy_circuits` 的 450 条 Z 态电路，按 `plot_main.py` 的采样、解码和逻辑错误定义分批重跑。原电路未改。另用 `clean_circuits` 比较结构，给旋转 UEA 桥接位额外施加一次 X 噪声的版本只作[偏差诊断](results/colmenarez-fig5-20261213/diagnosis.md)。[预印本源图](https://arxiv.org/src/2601.05113)和期刊第 7 页用于读数，仓内曲线为本地重绘。下文单列的七条无噪声电路用于 Lahiri 与 Marquardt 的基线。

Luis Andrés Colmenárez Gómez，[*Unitary fault-tolerant encoding of Pauli states in surface codes*](https://doi.org/10.5281/zenodo.18014961)，Zenodo 第一版，2025-12-20，[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。[正式论文](https://doi.org/10.1038/s41534-026-01362-4)第 7 页提供数据来源。2026-12-13 从互联网档案馆的 [Zenodo 记录页](https://web.archive.org/web/20261208172152/https://zenodo.org/records/18014961)核对文件名、大小、MD5 和许可，从[文件快照](https://web.archive.org/web/20261208172153id_/https://zenodo.org/records/18014961/files/surface_code_encodings.zip)取得原包。

`surface_code_encodings.zip` 共 2,293,864 字节，MD5 为 `f5b7171cddd03482f0872dfca7bf9842`，SHA-256 为 `c9f3d465ee495d51e403725b28a0dcfb68d2a085a57734a0dfd2b657c5a7bd25`。原包保存在本地 `.upstream/zenodo-18014961/`。[七个原文件](references/zenodo-18014961/)均未修改，来自包内 `surface_code_encodings/clean_circuits/rotated_surface_code/` 的两个子目录。

- `measurement_encoding/Z/measurement_encoding_Z_L{d}.stim`，d = 3、5、7、9。
- `unitary_encoding_with_ancilla/Z/unitary_encoding_Z_L{d}_with_ancilla.stim`，d = 5、7、9。

[本地脚本](scripts/lahiri_surface_sources.py)只读入 Stim 电路，未执行原包的绘图程序。按 Lahiri 表 I 的门集拆分制备和测量，分离末端数据验证，在本地模拟 ME 的符号纠正。[各文件 SHA-256 和逐项结果](results/lahiri-surface-sources-20261213/metrics.json) · [处理范围与计时](LAHIRI_SURFACE_COMPARISON.md#原始电路与表-i-的对照)

## 算法与其他数据

优先直接调用固定版库或作者 checkout；仅对下面明确列出的短模块保留许可后 vendoring。`requirements.lock` 对应原 `.venv`；Snowflake 独立环境的实际依赖版本记录在其 `run.json`，Clifft 的 Python 3.12 环境记录在 [environment.txt](results/delayed-loss-20261101/environment.txt)，以下列出主要算法来源。

- Dolev Bluvstein、Alexandra Andrea Geim，[Surface code data and analysis](https://zenodo.org/records/15685795)，DOI [10.5281/zenodo.15685795](https://doi.org/10.5281/zenodo.15685795)：CC-BY-4.0；2025-06-24 发布、06-25 更新，ZIP MD5 `4c45c542b63a9bbcda7f2fbd85577eb8`。采用原 `DenseDecoder`、`MemorySimulator`、`Preprocess`、全部 100 个权重及实验 NPZ，重算神经集成、缓存 MLE 与混合分析；执行 Notebook cells 16/19/21/23 重画 Fig. 2d，cells 3/25/26/27 重画 Fig. 2e。原样图与仅修正 d3 MLE 区间引用的图分别保留，未改变曲线点值。作者源码未改动，125 个展开文件放在忽略跟踪的 `.upstream/surface-code-15685795/Zenodo/SurfaceCodeData/`；[文件清单](references/zenodo-15685795-sha256.json)保留 SHA-256。归档早于正式版，未重训或重建 MLE 求解器；[本地包装和结果范围](NEUTRAL_ATOM_DECODING_COMPARISON.md)分别说明。
- [Stim](https://github.com/quantumlib/Stim)：Apache-2.0；版本 `1.16.0`。d=3/5 表面码采样与真实 MWPM 解码已运行；ED8a 另复用无噪声 rotated_memory_z 的门序、detector 和 observable，噪声由本地包装按论文描述插入。参考固定版 [gen_surface_code.cc](https://github.com/quantumlib/Stim/blob/v1.16.0/src/stim/gen/gen_surface_code.cc)，保留本地时间边界约定。
- [Clifft 0.7.0](https://github.com/unitaryfoundation/clifft/tree/v0.7.0)：Apache-2.0，Python ≥3.12。采用 [delayed loss](https://unitaryfoundation.github.io/clifft/0.7.0/guide/delayed-loss/) 和 [leakage and loss](https://unitaryfoundation.github.io/clifft/0.7.0/guide/leakage-and-loss/) 的 `noncomp` 门取消、herald 及随机二值占位语义，直接调用安装包采样。原教程为三轮旋转表面码，本地改为四轮重复码并新增有限 Bayes 与消息调度；不是作者解码器复现，详见[对照报告](DELAYED_LOSS_COMPARISON.md)。
- Google Quantum AI，*Suppressing quantum errors by scaling a surface code logical qubit*，Nature 614, 676–681 (2023)，DOI [10.1038/s41586-022-05434-1](https://doi.org/10.1038/s41586-022-05434-1)：ED8a 的 ref. 131，读取 [arXiv:2207.06431v1 Fig. S11](https://arxiv.org/html/2207.06431v1)。仅参考邻接次序及末端测量，不复制图像/源码或采用完整 Google ZXXZ/CZ+H 噪声模型。
- [PyMatching](https://github.com/oscarhiggott/PyMatching)：Apache-2.0；版本 `2.4.0`。已运行 Stim 表面码最小权匹配解码。
- Tim Chan，[localuf](https://github.com/timchan0/localuf/tree/daf81a10ed5d201c0bcaf6a1d5cdc6563a06b96c)：[MIT](https://github.com/timchan0/localuf/blob/daf81a10ed5d201c0bcaf6a1d5cdc6563a06b96c/LICENSE)；3.4.4，提交 `daf81a10ed5d201c0bcaf6a1d5cdc6563a06b96c`（2026-04-15）。直接调用作者 `Surface`、`Snowflake`、`UF`、`Frugal.run`、`Forward.run`，未修改已跟踪源码。三个作者集成测试文件共 22 项通过；p=0.005、d=3/5 的连续流和底层修正已运行，未覆盖论文全网格、FM(Macar) 速度基线或原子丢失。checkout 在忽略跟踪的 `.upstream/localuf`，使用独立 `.venv-snowflake`；详见[运行报告](SNOWFLAKE_COMPARISON.md)与[环境记录](results/snowflake-stream-20261101/run.json)。
- [GraphQEC 作者实现](https://github.com/Fadelis98/graphqec-paper)：MIT；版本 `51c40743d9cb83a468c4512e34752ea807f1ce21`。作者 BB72 电路、BP+OSD 及发布的神经权重已运行；CPU 线性注意力实现与小样本条件分别记录在 GRAPHQEC_COMPARISON.md。
- [QCOP](https://github.com/hekimoghlu/QCOP)：MIT；版本 `6276164ac42da5e419f0dc68b5026224e2018a15`。已检查源码；演示错误率不能用作论文结果。
- [PyTorch benchmark utilities](https://docs.pytorch.org/docs/stable/benchmark_utils.html)、[官方教程](https://docs.pytorch.org/tutorials/recipes/recipes/benchmark.html)及 [Timer 源码](https://github.com/pytorch/pytorch/blob/main/torch/utils/benchmark/utils/timer.py)：2026-11-01 阅读，采用预热、显式线程数、分块测量、中位数与 IQR；本机直接调用 PyTorch 2.5.1 的 `Timer.blocked_autorange`，不复制实现。在线 stable 文档和 main 源码不标作 2.5.1 旧版文档；使用范围见[成本报告](NEUTRAL_ATOM_DECODING_COST_COMPARISON.md)。

- [Google Research Lion](https://github.com/google/automl/blob/b21d6ced9bc9b748e1c8ab9fdebf2c44c57e63ae/lion/lion_pytorch.py)：Apache-2.0，Google Research 2023；采用该提交原 86 行 PyTorch 优化器，保存为 `scripts/vendor/lion_pytorch.py`，许可见 `scripts/vendor/LION_LICENSE`。源码 SHA-256 `5ea5d205df80a0cf5f4794e50e3ffe27628e036c4d37664554a424f7b186f9fb`，用于 AlphaQubit 重建网络的诊断训练。
- [AlphaQubit 数据](https://storage.googleapis.com/gdm-qec/README)：软件 Apache-2.0、数据 CC-BY-4.0。读取 d=3 Pauli+ 的独立 train/eval/test 分片前缀；网络为按论文重建的 PyTorch 实现，不是作者网络源码，详见 [对照报告](ALPHAQUBIT_COMPARISON.md)。

## Sivak 等图 5a 的 Stim 重建

[对照报告](SIVAK_STIM_COMPARISON.md)使用 [Stim 1.16.0](https://github.com/quantumlib/Stim) 采样。取用 [InfiniData-Lab/qec-sparse-exploration](https://github.com/InfiniData-Lab/qec-sparse-exploration/tree/0610fa04fb09ba3eb5d1031c2cd58e8b59497eb2) 的 circuit、add_noise、error_model 三个模块，版本及 SHA256 见[脚本](scripts/sivak_stim.py)。两者均为 Apache-2.0。后者是独立重建，其噪声尺度参考过图 S8a。本地单独实现梯度、探测器依赖、基线统计和对照，未采用其控制器。下载的模块和许可证放在本机 .upstream 下。

[图 5b、5c](SIVAK_SCALING_COMPARISON.md)沿用同一版本的电路与加噪函数，独立计算局部依赖。未使用该仓库的训练结果。[读图脚本](scripts/read_sivak_fig5.py)从 [arXiv:2511.08493v4 源包](https://arxiv.org/src/2511.08493v4)的 figures/fig5.pdf 读取散点和红线，使用 PyMuPDF 1.28.2。报告中的图由本地脚本重绘。

[图 5b、5c 的独立训练](SIVAK_STATIC_COMPARISON.md)还使用该版本 error_model 中的 MultiParamError。每门 30 个控制量的灵敏度沿用其按 d=7 原图横轴定标的设置，另外两档由本地按控制量个数反比缩放。使用 [PyMatching 2.4.0](https://github.com/oscarhiggott/PyMatching) 解码。策略更新、采样调度、曲线对照和单位换算分析由本地实现。
