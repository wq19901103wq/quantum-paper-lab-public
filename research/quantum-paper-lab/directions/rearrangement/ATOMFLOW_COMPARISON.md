# AtomFlow：作者 C++ 功能仿真

作者图像分析、重排和控制器已在 CPU 上连通，11 项原测试全部通过。五组图像输入在带暂存区的布局中均填满目标；16×16 无暂存区只填满 89/96 个目标，作者测试将此作为预期的部分完成情形。该运行覆盖算法与数据流功能，尚未重现论文的周期延迟和资源结果，整篇保留为部分复现。

## 原文目标与采用范围

![相机像素怎样变成搬运指令？ 相机图像，作者测试向量提供已知输入 → 位点占据重建，得到哪些位置有原子 → 重排与控制器，考虑目标和暂存区，生成移动指令 → CPU 回放，核对目标填充，硬件周期和资源单列。](figures/atomflow-comparison.svg)

论文 [arXiv:2607.11490](https://arxiv.org/abs/2607.11490) 研究相机图像到搬运指令的完整链路。指标包括占据识别、目标填充、首指令延迟、相邻指令间隔、全流程延迟与 FPGA 资源。本次直接运行[作者工程](https://github.com/caps-tum/ATOMFLOW) `88131bebec39e611aa83d9d8ffd1dfc5eb86986a` 的控制器测试，不涉及学习或训练预算。

保留作者 C++ 算法、浮点/整数运算和测试向量，使用 [Xilinx HLS arbitrary precision types](https://github.com/Xilinx/HLS_arbitrary_Precision_Types) `200a9aecaadf471592558540dc5a88256cbf880f`（Apache-2.0）。本地仅补顺序 FIFO 与按 word 寻址的 burst 内存接口；FIFO 不限深度，不模拟时钟、阻塞、DDR 延迟或并行调度。Apple libc++ 与 Xilinx 可选 `std::complex` 特化冲突，编译时排除未使用的 complex 包装，原整数类型保留。作者源码未修改，未将第三方整仓源码加入研究仓库；作者根目录许可未声明，`Image_analysis` 子目录有独立许可。

## 实际结果

结果见 [metrics.json](results/atomflow-cpu-compatible-20261102/metrics.json)，命令、版本和退出码见 [run.json](results/atomflow-cpu-compatible-20261102/run.json)，完整中间输出见 [testbench.log](results/atomflow-cpu-compatible-20261102/testbench.log)。

| 输入图像 | 检测区 | 完整网格 | 检测原子数 | 填充/目标 | 搬运数 |
| --- | --- | --- | ---: | ---: | ---: |
| 10×10 | 10×10 | 10×32 | 54 | 36/36 | 18 |
| 12×12 | 12×12 | 12×32 | 65 | 48/48 | 18 |
| 16×16 | 16×16 | 16×32 | 125 | 96/96 | 26 |
| 24×24 | 24×23 | 24×31 | 258 | 228/228 | 39 |
| 28×28 | 28×28 | 28×32 | 382 | 336/336 | 60 |

五组 `created_atoms=0`、控制器状态为 1。16×16 图像的发射量范围 31610.1–33824，阈值 32717.1，检测占据为 125/256；带暂存区时输出 26 次搬运、130 个流数据 beat。另一个无暂存区测试输出 23 次搬运，填充 89/96，返回预期的 `ERR_SORT`。较早代码中的 92/96 不能替代当前修正守恒后的结果。测试还覆盖输入保护、搬运回放、原子守恒和序列化。

Apple clang 21、C++14、`-O1` 编译用时 67.34 秒，测试进程用时 5.974 秒。这是多组 CPU 功能测试总耗时，不是单次控制器延迟。前两次编译失败保留在 `atomflow-cpu-20261102` 和 `atomflow-cpu-sdk-20261102`，分别为头文件与 complex 特化兼容问题。

## 与论文仍差什么

归档摘要的 16×16 数字为总计 25.3 ms、首指令 4 ms、间隔 1 ms；修订仓库列出图像 2.4 ms、首指令 3.3 ms、间隔 0.16 ms、总计 7.2 ms。它们属于不同版本，本次没有用 CPU 时间拟合其中任何一个。还需使用与对应版本一致的调度/接口约束开展时序仿真与资源估计；无需购置或重建真实板卡。当前五个固定输入也不能推出随机装载下的总体装配概率。

作者仅支持 `psfSupersample=1`，此时投影偏移为零。非零偏移路径的字节/位换算值得另查，但不在这次有效输入路径中，不能将其解释为本次结果的原因。

## 运行方式

在完整项目根目录运行，两个作者工程需先按上述提交准备：

```sh
python3 research/quantum-paper-lab/directions/rearrangement/scripts/run_atomflow_cpu.py \
  --source tmp/research-all/atomflow \
  --ap-types tmp/research-all/hls-ap-types \
  --output research/quantum-paper-lab/directions/rearrangement/results/atomflow-new-run
```

输出目录必须尚不存在，旧结果不覆盖。执行会编译并运行原测试；运行所需相机文件从原源码路径定位。

## 100 MHz 重排核周期对照

在 100 MHz（`hls_config_atomflow.cfg` 的 `clock=10ns`）下，逐行核对 `atomflow_controller.cpp` 与论文 §IV-B 后，源码可确定的显式循环趟数给出 16×16（256 格点、125 原子、96 目标）重排核 **1,867–52,407 周期（0.0187–0.524 ms；S3 跳过时上界 7,927 周期）**。论文表 I 的重排与搬运包输出为 22.3 ms = **2,230,000 周期**；首包 4 ms = 400,000 周期，扣除图像 2.4 ms（240,000）和控制接口 0.6 ms（60,000）后余 100,000 周期。作者修订仓库的 26 次搬运、130 个 512-bit beat 只把源趟数上界推到约 52,811–56,651 周期。

| 项目 | 源码趟数下界（周期） | 源码趟数上界（周期） | 论文/中值（周期） |
| --- | ---: | ---: | ---: |
| 控制器显式前缀（4Z） | 1,024 | 1,024 | — |
| S0 5×5 分类（II=1；串行 25 邻域上界） | 256 | 3,477 | — |
| S1 通道清理（II=1） | 256 | 1,216 | — |
| S2 通道排序与原地压缩（II=1） | 221 | 692 | — |
| S3 缺额解决（II=2；跳过 / 启动上界） | 0 | 44,480 | — |
| Move Encoder + 5 beat 流 | 110 | 1,518 | — |
| 合计（S3 跳过 / 启动上界） | 1,867 | 7,927 / 52,407 | 2,230,000 |
| 首包（图像+接口后残差） | 1,541 | 5,786（含 S3 绝对上界 50,958） | 400,000（残差 100,000） |

因此源码扫描量只有数万周期，仅为 2.23M 的至多 2.35%（少 2,177,593 周期，约 98,982 周期/搬运）。论文明确无中间 DDR 写回；22/26 个 320 字节搬运包只是 110/130 个 beat（1 拍/beat 下仅 110/130 周期），纯流带宽或 DDR 写回不能解释缺口。要补足 2.18M 周期，需要综合报告才能确定的非流水化外层索引循环/重复满表扫描（约 386.6 周期/格点若每搬运重扫 256 格，或约 33.2 次 256×256 满容量扫描）、控制器未标 `PIPELINE` 的标量 AXI 读延迟（初装 256 次读按 100–300 周期仅 25.6k–76.8k 周期一次），或约 0.99 ms/包的 PS/AXI-Stream FIFO 取包与背压开销。提供的参考材料没有 `sortLatticeByRowParallel_HLS` 细部与 HLS csynth 报告，不能反拟合这 2.23M 周期，也不能据此声称复现了板级时延。

本次是理论周期模型对照，不替代上文的作者 C++ 功能仿真（其原始 [testbench.log](results/atomflow-cpu-compatible-20261102/testbench.log) 与 [metrics.json](results/atomflow-cpu-compatible-20261102/metrics.json) 保留不变），也不是 FPGA 时序仿真或上板实测。

- [周期分析协议与 S0–S3 公式](results/atomflow-100mhz-cycles-20261217/protocol.md)
- [指标](results/atomflow-100mhz-cycles-20261217/metrics.json)
- [逐项对照](results/atomflow-100mhz-cycles-20261217/comparison.csv)
- [运行记录](results/atomflow-100mhz-cycles-20261217/run.json)
- [脚本](scripts/atomflow_100mhz_cycles.py) · [测试](tests/test_atomflow_100mhz_cycles.py)

独立复核（Codex Astra）见 [ASTRA_ATOMFLOW_REVIEW.md](ASTRA_ATOMFLOW_REVIEW.md)：首包到末包排空占 213 万周期（95.5%），控制器初始化读取与除法至多 9.3 万周期可排除为长尾主因；满容量逐包扫描或 PS 取包等待可达百万周期量级，需插桩区分。
