# GraphQEC 图 S1 的码距 7 网络

在 [Hu 等预印本 v2 图 S1 右下角](https://arxiv.org/pdf/2502.19971v2#page=32)最右一档 p=0.0075，作者网络的首发计数换算为每轮逻辑错误率 **0.03420106**。本次使用相同的 80,000 次预算，出现 **15,653** 次逻辑错误，每轮 **0.03423384**，差 +0.00003279，按三倍合并标准误判为**相容**。加上表 1 的旧点，本地推理覆盖这条曲线的 2/14 个噪声点。

[事前约定](results/graphqec-d7-endpoint-20261220/protocol.md) · [本地计数](results/graphqec-d7-endpoint-20261220/metrics.json) · [图中两点的差值](results/graphqec-d7-endpoint-20261220/comparison.csv) · [运行记录](results/graphqec-d7-endpoint-20261220/run.json)

![左图为论文十四个标记，圆圈只标出本地推理的两点。右图把这两点和对应的旧匹配基线并列。](results/graphqec-d7-endpoint-20261220/comparison.png)

## 与两版发布计数分别比较

| p=0.0075 的参照 | 参照计数 | 参照每轮错误率 | 本地减参照 | 允许绝对差 | z | 相容 |
|---|---:|---:|---:|---:|---:|---|
| 首发，主判据 | 15,641/80,000 | 0.03420106 | +0.00003279 | 0.00130055 | +0.076 | 是 |
| 更新表，另列 | 106,700/547,000 | 0.03410310 | +0.00013074 | 0.00098458 | +0.398 | 是 |

图中标记还原为 0.03420546，本地减标记为 +0.00002838，纵向偏差 0.0122 个排版点。读图误差单列，主判据使用未舍入的首发计数。

同一物理错误率下，[本地匹配基线](results/graphqec-d5-20261216/comparison.csv)为 22,714/80,000，每轮 0.05647532。网络低于匹配基线，绝对差为 0.02224147。两项按各自整批错误率比较，没有逐样本配对。p=0.005 的旧网络为 0.00921696，匹配基线为 0.01946998。不能从两点推得整条曲线的阈值。

## 如何定位这一点

[原图](https://arxiv.org/pdf/2502.19971v2#page=32)左下角是 Concat-Matching 的菱形，右下角是网络的叉号。按 [[37,1,7]] 的颜色提取右下角 14 个标记，用网格恢复两个对数轴，再按物理错误率对应发布表。[逐点读数与两版计数](results/graphqec-d7-endpoint-20261220/reference.csv)保留了行号。首发每轮错误率与标记的最大纵向偏差为 0.0019 个排版点，更新表最大为 0.2612 个排版点。两版分开列出。

首发网络曲线合计 35,600,000 次。其中 p=0.001 单点就有 24,480,000 次。本地只有 [p=0.005 的表 1 网络结果](GRAPHQEC_NETWORKS_COMPARISON.md)和本次 p=0.0075 达到各自首发样本量，分别为 120,000 和 80,000 次。其余 12 点仍缺 35,400,000 次推理。已有匹配基线覆盖另一个面板。

## 推理与计分

- 固定 [GraphQEC 源码 51c4074](https://github.com/Fadelis98/graphqec-paper/tree/51c40743d9cb83a468c4512e34752ea807f1ce21)和[首发权重](https://github.com/Fadelis98/graphqec-paper/releases/download/initial_submission/Colorcode.zip)。沿用[表 1 的模型加载](scripts/sample_graphqec_large.py)和 [FLA 的 CPU 实现](scripts/graphqec_cpu.py)。核对 TCd7 配置、权重和 Tanner 图，严格载入 11,085,429 个参数。没有重新训练、筛选模型或比较 CUDA 时延。
- ZX 检查基，rmax=6，每个样本 252 个探测位，输出一个逻辑位。6 个进程使用相同种子 424242 和同一批输入，各自仅推理分配到的 1000 条连续样本块。总计 80 块，按编号合并。输入摘要和模型摘要必须相同。每批 50 条，前 100 条再用批量 25 核对，重复预测不计入分母。[分块计数和预测摘要](results/graphqec-d7-endpoint-20261220/blocks.json)
- 按[补充式 S11、S13](https://arxiv.org/pdf/2502.19971v2#page=27)，设错率 q=k/N，首发表的每轮逻辑错误率对应 r=rmax+1=7。用 (1−(1−2q)^(1/7))/2 换算。标准误为 √[q(1−q)/(N−1)] / [7(1−2q)^(6/7)]。比较用两个独立样本标准误平方和的平方根。固定次数推理没有重建作者分布式动态停止的过程。
- 用[首发表](https://github.com/Fadelis98/graphqec-paper/releases/download/initial_submission/benchmark_result_data.zip)第 288 行和[更新表](https://github.com/Fadelis98/graphqec-paper/releases/download/v2/full_acc_results.csv)第 253 行。论文版本 v2 和代码仓库发布标签 v2 分别指不同材料。本次使用 Stim 1.16.0，表 1 旧点使用 1.15.0。不同构建和处理器上抽到的具体样本可能不同。

## 复跑

在本目录使用 Python 3.11。归档重算只用标准库，绘图用 Matplotlib 3.9.4。重算时同时核对 80 块是否有重漏、两版计数和同点匹配基线。

```sh
data=results/graphqec-d7-endpoint-20261220
python3 -B scripts/graphqec_d7_s1.py --output replay/d7/metrics.json
python3 -B scripts/plot_graphqec_d7.py "$data"
python3 -B -m unittest discover -s tests -p 'test_graphqec_d7_endpoint.py'
```

从头运行时准备上述仓库、解压后的 TCd7 文件夹和两版 CSV。使用[已有 CPU 环境](GRAPHQEC_D5_COMPARISON.md)，本次为 NumPy 1.26.4、PyTorch 2.5.1、Stim 1.16.0、SciPy 1.12.0、einops 0.8.1、safetensors 0.8.0。读取原图另用 Poppler 26.06.0。原始权重和论文 PDF 不随本记录分发。

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
out=replay/TCd7
python3 -B scripts/graphqec_d7_endpoint.py --upstream graphqec-paper --folder TCd7 \
  --initial initial/full_acc_results.csv --updated updated/full_acc_results.csv \
  --workers 6 --output "$out"
pdftocairo -svg -f 32 -l 32 2502.19971v2.pdf "$out/s1.svg"
python3 -B scripts/graphqec_d7_s1.py --folder "$out" \
  --extract "$out/s1.svg" initial/full_acc_results.csv updated/full_acc_results.csv \
  --output "$out/recomputed/metrics.json"
python3 -B scripts/plot_graphqec_d7.py "$out"
```
