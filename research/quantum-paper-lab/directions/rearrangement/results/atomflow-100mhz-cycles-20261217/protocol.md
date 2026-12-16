# AtomFlow 16×16 重排核 100 MHz 周期分析协议

本协议只看仓库内已归档的一手材料，不执行 HLS 综合或板级测量：`references/atomflow-hls/atomflow_controller.cpp`、`references/atomflow-hls/paper-sec4.txt`、`references/atomflow-hls/hls_config_atomflow.cfg`（`clock=10ns`，即 100 MHz），以及 `results/atomflow-cpu-compatible-20261102/metrics.json` 的 16×16 功能结果。论文表 I 给出 16×16（256 格点、125 个检测原子、96 个目标）：总时延 25.3 ms = 图像重建 2.4 ms + 控制接口 0.6 ms + 重排与搬运包输出 22.3 ms；100 MHz 下 1 ms = 100,000 周期，故重排对照值为 2,230,000 周期，首包到达 4 ms 对照值为 400,000 周期（其中图像 240,000、接口 60,000 周期，余 100,000 周期）。作者修订仓库测试的 16×16 为 26 次搬运、130 个 512-bit beat；每次 320 字节搬运包在 512-bit 总线上恰为 5 beat，因此论文 22 次搬运对应 110 beat。

## 参数与口径

主算例固定 `R=C=16`、`N=256`（网格格点）、`Z=256`（计算区格点，等于控制器要求的 `atomLocationsSize`）、`A=125`（检测占据）、`T=96`（目标占据）、`M_paper=22`、`M_repo=26`、每包 5 beat。作者 CPU 测试使用 `16×32=512` 物理网格和 `16×16=256` 计算区；网格尺寸只作敏感性，不替代论文 16×16 口径。

`paper-sec4.txt` 明确 S0–S2 的内层扫描/散列/压缩循环为 `PIPELINE II=1`，S3 为 `II=2`；S0 的 5×5 邻域掩码“每周期评估 25 个格点”，底层查找表 `ARRAY_PARTITION cyclic factor=2`；S2 的 Move Encoder 为 `UNROLL factor=2`，每步最多 16 行加 16 列选择、最多 4 步，`tlast` 每第五拍。`atomflow_controller.cpp` 可逐行确定控制器前缀的显式循环次数，但不包含 `sortLatticeByRowParallel_HLS` 的实现头/源文件；因此索引个数、列表实际长度分布、外层循环的启动/排空常数与内存延迟必须单列为待 HLS 综合报告确认的常数。

源码可确定与需综合确认分开：

- **源码可确定的循环界**：控制器 `atomLocationsSize` 检查循环（`II=1`）为 `Z`；`emissions_to_statearray` 为 `Z`（循环体有运行期整除/取模，未标 `PIPELINE`）；`load_target_geometry` 为 `Zr×Zc=Z`（未标 `PIPELINE`，每格一个 m_axi 读）；目标评分内层 `II=1` 为 `Z`。S0 扫格点、S1 扫走廊、S2 遍历列表、S3 供体搜索与 `II=2` 路由的趟数见下式。
- **需 HLS 综合/上游 sorter 源码确认**：各流水循环的 launch/drain 周期；未标 `PIPELINE` 的 `emissions_to_statearray` 整除/取模和 `load_target_geometry` 的 AXI-M 读 II；`Array2D::resize` 是否清零写 BRAM；S0–S3 每索引外层循环是否被流水、单索引额外开销；每索引列表容量/实际扫描长度及是否重复全表扫描；AXI-Stream FIFO 背压与 PS 取包/轮询开销；`sortLatticeByRowParallel_HLS` 内部未被本目录两份文本覆盖的额外循环。论文明确不做中间 DDR 写回、状态与目标装入 BRAM；控制器也不写 DDR。

## S0–S3 与控制器周期公式

以下为**源码/正文趟数口径**（每拍 1 个元素按正文 II 注释），不是 HLS 实测。

- 控制器显式循环：`C_ctrl = C_val + C_state + C_target + C_score = Z+Z+Z+Z = 4Z`。图像重建（2.4 ms）与 `emissions` 拷贝按表 I 单列，不计入重排核；若计入总 AP_START 另加论文 240,000 周期。
- **S0 分类**：扫描格点 `S`（论文 16×16 为 `N=256`），`A` 个占据格点做 5×5 邻域判断，`T` 个目标/`A` 个原子写入三张按索引列表。理想并行（正文“25 sites per cycle”）下 `C_S0,low = S`；保守串行 25 邻域且写入不重叠时 `C_S0,up = S + 24A + (A+T)`；若仅按 cyclic factor=2 两端口估算 25 读需 13 拍，则 `S+12A+(A+T)`，作为中间界记录。
- **S1 通道清理**：`I1` 个索引顺序处理，每索引走廊长度 `Lc`（16×16 取 16），选择缓冲最多 16 项、落地更新最多 16 项。`C_S1 = I1×Lc + M1×(16+16)`。索引数正文未给数值：低界取单轴 `I1=16`，高界取双向专用通道 `I1=16+16=32`；S1 搬出次数 `M1` 低界 0、图 8 公开轨迹的 5 次出界移除作中值、高界 `min(I1,M)`。
- **S2 通道排序**：每个索引对 `usableAtoms`/`unusableAtoms`/`targetSites` 原地压缩并填充。丢弃最多扫 `A`，散列/停靠并清出不可用原子扫 `A`（两类原子划分总数为 `A`），填充扫 `A+T`，若压缩另起一趟再扫 `A+T`。故 `C_S2,low = A+T`（融合单趟），`C_S2,up = A + A + (A+T) + (A+T) = 4A+2T`。每索引外层启动/排空常数不在源码趟数内。
- **公共 Move Encoder/流输出**：每个搬运包 320 字节 = 5 个 512-bit beat，`C_enc = M×(5 + C_pack)`。低界 `C_pack=0`（仅 5 拍流）；高界每步最多 32 个选择×4 步、`UNROLL factor=2`，`C_pack=(4×32)/2=64`，即 `69M`。此公共项含 S1/S2/S3 全部搬运的打包与流输出。
- **S3 缺额解决**：仅当 S2 结束仍有 `D` 个未填目标时启动；`D=0` 时 `0`。若启动，每个缺额索引搜索有盈余 `usableAtoms` 的供体索引，再以 `II=2` 的 4 步双肘路由搬运。高界按逐原子重扫列表：`C_S3,up = 2×[I_def×I_high + D×(A+T)]`（取 `D=T=96`、`I_def=I_high=32`）；启动低界按一次供体搜索与一批列表扫描：`C_S3,invoked,low = 2×[I_low + A + T + 1]`。总区间低界按 S3 跳过 0，高界按 S3 启动的最坏扫描。
- **汇总**：`C_total,low = C_ctrl + C_S0,low + C_S1,low + C_S2,low + C_enc,low`；`C_total,up = C_ctrl + C_S0,up + C_S1,up + C_S2,up + C_S3,up + C_enc,up`；另给 S3 跳过的高界。首包前源趟数上界取控制器前缀 + S0 + S1 + S2 + S3 最坏 + 单包编码（保守到即使首包等到 S3 最坏结束仍成立）。

## 与 2,230,000 / 400,000 周期对照及诊断

按上述公式在脚本中计算并输出 `metrics.json` 与 `comparison.csv`。若源趟数只有数万周期而上界仍远低于 2,230,000，则：

1. 用 `gap = 2,230,000 - C_total,up` 计算缺口，并除以 22/26 次搬运、256 格点、110/130 beat、22×256 次逐搬运全网格扫描、22×I_high×256 次逐索引全网格扫描、65,536 次满容量 256×256 扫描，给出各候选机制所需的每项周期阈值。
2. 单独核对 AXI/DDR：初装 `targetGeometry_mem` 在源码中是 `Z=256` 次标量读且未标 `PIPELINE`，若综合成标量 AXI 事务，按 100–300 周期/次也只增加约 25.6k–76.8k 周期一次；论文明确中间无 DDR 写回，512-bit 流 110/130 beat 在 1 拍/beat 下仅 110/130 周期。除非每 beat 约 2 万拍背压或每包约 10 万周期的 PS/FIFO 排空/轮询，流本身不能解释缺口。
3. 优先列为待查：上游 `sortLatticeByRowParallel_HLS` 的未流水化外层索引循环、按固定最大容量（如 256×256 列表/数组）重复扫描或清空、每搬运重复扫描全网格/全列表；其次为 PS 取包/解码或 AXI-Stream FIFO 背压；DDR 写回与纯流带宽不支持作为解释。结论只给区间与候选阈值，不反拟合常数、不声称复现 22.3 ms。

## 运行与验收

先固定本协议，再用 Python 3 标准库运行：

```sh
python3 -B scripts/atomflow_100mhz_cycles.py --output replay/atomflow-100mhz-cycles/metrics.json
python3 -B -m unittest discover -s tests -p test_atomflow_100mhz_cycles.py
```

输出确定性 UTF-8 LF `metrics.json`（含公式、阶段、敏感性、对照与诊断阈值）及同目录 `comparison.csv`，不含耗时或私人路径。正式结果写入 `results/atomflow-100mhz-cycles-20261217/`，`run.json` 记录退出码、命令、状态与文件 SHA-256。验收仅指该理论周期模型自洽、可复算，且明确列出需 HLS 综合报告才能确定的常数；不等于在 FPGA 上测得了 2.23M 周期。
