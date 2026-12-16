# GraphQEC 表 1 的五个颜色码与三种解码器

沿用[首发电路和基线](GRAPHQEC_BP_COMPARISON.md)，本次补齐 Hu 等[表 1，第 15 页](https://arxiv.org/pdf/2502.19971v2#page=15)中码距 7、9、11 的 GraphQEC 网络。在物理错误率 p=0.005 下，新增 12 万、16 万、16 万次推理，合计 44 万次。另有 96 万次来自已归档的两列基线和码距 3、5 的网络。按逻辑位每轮错误率比较。[指标](results/graphqec-networks-20261216/metrics.json) · [逐项数据](results/graphqec-networks-20261216/comparison.csv) · [判定约定](results/graphqec-networks-20261216/protocol.md) · [复跑环境](results/graphqec-networks-20261216/run.json)

![左图比较首发计数换算的曲线和本次仿真散点，右图为本次减首发的差值除以合并标准误。](results/graphqec-networks-20261216/comparison.png)

**网络列通过 5/5 个码距，三种解码器共通过 15/15 项。网络错误率在 5 个码距上低于两个基线。**

| 码距 | 方法 | 次数 | 首发错误数 → 本次 | 论文印数 | 本次 | 差值 | z | 通过 |
|---:|---|---:|---:|---:|---:|---:|---:|---|
| 3 | GraphQEC | 80,000 | 5738 → 5914 | 0.0252 | 0.02596688 | +0.00076688 | +1.693 | 是 |
| 3 | BP-OSD | 80,000 | 8536 → 8583 | 0.0384 | 0.03867721 | +0.00027721 | +0.380 | 是 |
| 3 | Concat-Matching | 80,000 | 8113 → 8088 | 0.0364 | 0.03626699 | -0.00013301 | -0.207 | 是 |
| 5 | GraphQEC | 80,000 | 5401 → 5319 | 0.0143 | 0.01406707 | -0.00023293 | -0.820 | 是 |
| 5 | BP-OSD | 80,000 | 8580 → 8471 | 0.0236 | 0.02323974 | -0.00036026 | -0.883 | 是 |
| 5 | Concat-Matching | 80,000 | 8245 → 8249 | 0.0226 | 0.02257024 | -0.00002976 | +0.033 | 是 |
| 7 | GraphQEC | 120,000 | 7426 → 7327 | 0.00935 | 0.00921696 | -0.00013304 | -0.841 | 是 |
| 7 | BP-OSD | 80,000 | 9583 → 9506 | 0.0192 | 0.01901125 | -0.00018875 | -0.594 | 是 |
| 7 | Concat-Matching | 80,000 | 9581 → 9709 | 0.0192 | 0.01946998 | +0.00026998 | +0.983 | 是 |
| 9 | GraphQEC | 160,000 | 8113 → 8141 | 0.00591 | 0.00592686 | +0.00001686 | +0.225 | 是 |
| 9 | BP-OSD | 80,000 | 10618 → 10866 | 0.0168 | 0.01730315 | +0.00050315 | +1.818 | 是 |
| 9 | Concat-Matching | 80,000 | 11528 → 11454 | 0.0185 | 0.01839544 | -0.00010456 | -0.527 | 是 |
| 11 | GraphQEC | 160,000 | 7798 → 7629 | 0.00464 | 0.00453481 | -0.00010519 | -1.395 | 是 |
| 11 | BP-OSD | 80,000 | 11882 → 12044 | 0.0158 | 0.01602167 | +0.00022167 | +1.136 | 是 |
| 11 | Concat-Matching | 80,000 | 13215 → 13343 | 0.0179 | 0.01811058 | +0.00021058 | +0.860 | 是 |

差值相对印数。z 以未舍入首发计数为参照，容差为三倍合并标准误。式 S11 的换算和标准误计算见[基线对照](GRAPHQEC_BP_COMPARISON.md)。首发表中标准误采用 N 作分母。独立两批的比较沿用此前约定，以 N−1 估计样本方差。两种分母分别复算，15 项判定均相同。固定预算比较，不重复抽样挑选。

## 从发布文件找模型

在 GitHub [initial_submission 的 Colorcode.zip](https://github.com/Fadelis98/graphqec-paper/releases/download/initial_submission/Colorcode.zip) 中，按码距读取 TCd7、TCd9、TCd11 的 pretrain.json 和 pretrain_latest/model.safetensors，分别固定摘要。模型参数量依次为 11,085,429、28,028,273 和 28,039,793。先核对配置中的码族和码距，再比对权重内保存的 Tanner 图关联矩阵，去掉编译器的键名前缀，严格加载权重。权重与原论文 PDF 不随代码分发。

[首发标签](https://github.com/Fadelis98/graphqec-paper/tree/93466f4a79ae7596a570ddb54bd7947a0ed9f09b)提供对照表和权重。推理代码固定为 [51c4074](https://github.com/Fadelis98/graphqec-paper/tree/51c40743d9cb83a468c4512e34752ea807f1ce21)，采用[已有的 CPU 后端](scripts/graphqec_cpu.py)。通过 git ls-remote 找到发布标签后，用 git ls-tree 核对两版 graphqec/qecc/color_code，目录对象相同（eb6e1bac7e12c75e0457a818897bc4ba8fecb7b6）。两版网络代码有变化，未据此假定整个仓库一致。作者[新版说明第 11 节](https://github.com/Fadelis98/graphqec-paper/blob/121405599013db25a669f3c9b7f48da10484ddff/REPRODUCTION.md#11-known-differences-and-caveats)提及码距 11 的旧表数值问题。[复算首发的 7,798 次错误](GRAPHQEC_STATISTICS_COMPARISON.md)得 0.004640103，能按原表精度舍入到本次比较的 0.00464。

用 ZX 电路保留 d 轮的全部综合征，每个码距按种子 424242 连续抽样，每次至多 80,000。将确定的输入切成不重叠的连续 1,000 条记录，每批推理 50 条。每个码距的前 100 条再以 25 条一批计算，要求所有逻辑预测相同。分块输出带有全部输入、模型、代码和环境的摘要，只有每一块恰好出现一次且全部元数据一致时才合并。两次中断分别保留了 351 和 394 块。第一次按编号重新分配剩余 89 块，第二次只分配缺失的 46 块。每次生成输入都沿用原始随机流及调用顺序，合并时比对每块的全量输入摘要。已归档的块只计一次。这是独立抽样和发布模型的 CPU 推理，不能据此推断原训练轨迹、GPU 时延或其他码族的成绩。

## 复跑

从 qec 目录运行。归档复算只依赖 Python 3.11 标准库。绘图使用 Matplotlib 3.11.2。

```sh
python3 -B scripts/graphqec_networks.py --output replay/network/metrics.json
python3 -B -m unittest discover -s tests -p test_graphqec_networks.py
python3 -B scripts/plot_graphqec_networks.py replay/network
```

从头推理需要[此前的网络模拟环境](GRAPHQEC_D5_COMPARISON.md)和[本次使用的作者代码](https://github.com/Fadelis98/graphqec-paper/tree/51c40743d9cb83a468c4512e34752ea807f1ce21)的干净检出 src。models 为解压后含各 TCd 目录的路径，out 为独立的新目录。输入指纹会随 Stim 构建与处理器而变。并行复跑可让各进程共用 out，给同一码距的所有进程指定相同的 --workers K 和互异的 --rank 0 到 K−1。中断后同参数续跑会跳过已核对的完整分块。

```sh
for d in 7 9 11; do
  python3 -B scripts/sample_graphqec_large.py --upstream "$src" --folder "$models/TCd$d" --distance "$d" --output "$out/blocks"
done
python3 -B scripts/graphqec_networks.py --cache "$out/blocks" --output "$out/metrics.json"
```
