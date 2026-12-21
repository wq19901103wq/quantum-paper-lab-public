# GraphQEC 表 1 中的 BB72 和 BB144

**BB72 网络的每位每周期错误率为 0.0015098，论文为 0.00153，按首发计数判为相容。BB144 基线的每位每周期错误率为 0.0018612，论文为 0.00174，按首发计数判为相容。BB72 基线首批 8 万次超差，追加 32 万次后按整次统计进入容限。** 固定样本量，没有重训或恢复原始多进程分配。[BB144 网络的 40 万次推理](GRAPHQEC_BB144_COMPARISON.md)已完成，每逻辑位每周期错误率为 0.0000949776。

[Hu 等，预印本 v2 表 1 第 15 页](https://arxiv.org/pdf/2502.19971v2#page=15) · [首发计数包](https://github.com/Fadelis98/graphqec-paper/releases/download/initial_submission/benchmark_result_data.zip) · [运行前约定](results/graphqec-bb72-20261216/protocol.md) · [逐项差值](results/graphqec-bb72-20261216/comparison.csv) · [运行环境](results/graphqec-bb72-20261216/run.json)

## 同样的 8 万次，比较什么

物理错误率为 0.005。每个码有 12 个逻辑位。BB72 与 BB144 的 rmax 分别为 5、11，按作者 [get_lfr](https://github.com/Fadelis98/graphqec-paper/blob/51c40743d9cb83a468c4512e34752ea807f1ce21/graphqec/benchmark/utils.py#L59-L66) 取 r=rmax+1。把平均错位比例 q 代入式 S11 的逆式 p=[1−(1−2q)^(1/r)]/2。单位为每逻辑位每周期的错误概率。首发 full_acc_results.csv 含表头第 227、10、31 行分别对应下表三项。[前次整理的表 1](references/graphqec-table1.csv)可核对错误位数和印刷值。

| 码与方法 | 论文 | 首发计数换算 | 本次 | 本次减论文印数 | 本次减首发 | 三倍合并标准误范围 | 判定 |
|---|---:|---:|---:|---:|---:|---:|---|
| BB72 GraphQEC | 0.00153 ± 0.00002 | 0.001529884 | 0.001509789 | -0.000020211 | -0.000020095 | 0.00016956 至 0.00020363 | 相容 |
| BB72 BP-OSD | 0.00665 ± 0.00004 | 0.006646519 | 0.007096571 | +0.000446571 | +0.000450052 | 0.00037458 至 0.00044407 | 超差 |
| BB144 BP-OSD | 0.00174 ± 0.00001 | 0.001737875 | 0.001861158 | +0.000121158 | +0.000123283 | 0.00013052 至 0.00015670 | 相容 |

**BB72 的两种解码器排序与论文一致。** 按每逻辑位每周期的错误率，首批 8 万次 BP-OSD 是网络的 4.700 倍，按下文合并后的 [40 万次基线](results/graphqec-bb72-bposd-400k-20261216/comparison.csv)重算为 4.580 倍，印刷值给出 4.346 倍，首发未舍入计数给出 4.344 倍。这个倍率是补充比较，基线的偏高会放大它。

**为什么网络的错块数更多，主指标反而更低？** 8 万次中，网络比首发多了 17 个错块，但每个错块平均错 5.490 位，低于首发的 5.624 位，合计少错 114 位。图右给出每个错块中错误位数的分布。

**BB144 基线只在按整次计算的既定标准下相容。** 本次比首发高 0.00012328，接近三倍合并标准误下界 0.00013052。如果把同一次解码的 12 位分别看作独立试验，按首发 CSV 与本次的相应标准误合并，三倍仅约 0.00005405。该近似下两者超差。BB72 基线比首发高 0.00045005，连按整次计算的上界 0.00044407 也超过了。

图左对照未舍入的首发计数与本次结果。图右的分母为各组至少错了一位的样本数。

### BB72 BP-OSD 追加 32 万次后的 40 万次对照（2026-12-16）

按[事前约定](results/graphqec-bb72-bposd-400k-20261216/protocol.md)，沿用相同 Z 检查电路与 BP-OSD 参数，用不重叠的新种子 424250–424281 追加 32 万次。合并旧 8 万后共错 31,632 块、192,378 位。下表差值取本次减首发，判定仍用按整次计算的三倍合并标准误。

| 样本量 | 本次每轮错误率 | 首发换算 | 差值 | 三倍合并标准误范围 | 判定 |
|---|---:|---:|---:|---:|---|
| 首批 80,000 次 | 0.007096571 | 0.006646519 | +0.000450052 | 0.00037458 至 0.00044407 | 超差 |
| 追加 320,000 次（单列） | 0.006869009 | 0.006646519 | +0.000222490 | — | 补充 |
| 合并 400,000 次 | **0.006914480** | 0.006646519 | **+0.000267961** | 0.00028125 至 0.00036878 | **相容** |

合并值比论文印数 0.00665 高 +0.00026448，仍略高于印数末位范围；按整次统计进入容限，按 12 位独立的近似仍偏严。整篇 GraphQEC 仍缺原预算重训与其他码族，保留部分复现。[40 万次指标](results/graphqec-bb72-bposd-400k-20261216/metrics.json) · [逐项差值](results/graphqec-bb72-bposd-400k-20261216/comparison.csv)

```sh
directions/qec/.venv/bin/python -B directions/qec/scripts/graphqec_bb72_bposd_extra.py \
  --upstream tmp/research-all/graphqec-paper \
  --output directions/qec/results/graphqec-bb72-bposd-400k-20261216 --workers 2
```

![每位每周期错误概率与一次解码中同时出错的逻辑位数](results/graphqec-bb72-20261216/comparison.png)

- BB72 神经网络沿用 [BBcode.zip](https://github.com/Fadelis98/graphqec-paper/releases/download/initial_submission/BBcode.zip) 的首发权重，28,032,689 个参数。按[复现配置](https://github.com/Fadelis98/graphqec-paper/blob/51c40743d9cb83a468c4512e34752ea807f1ce21/configs/benchmark/repro/BB72_acc_release.json)核对图关联表，再严格加载。ZX 基、432 个探测位、单流种子 424242。只抽一次 80,000 条，按 125 条解码。首 125 条拆成每批 25 条时逻辑预测逐位相同。[此前 1,024 条](results/graphqec-nn-20261102/metrics.json)得到 0.001716332，未并入。无训练、选种或挑选权重。CPU 后端沿用原网络算式，没有验证其和 CUDA 逐位等价。
- BB72 的 BP-OSD 直接采用[锁定版本的八流直方图](results/graphqec-band-20261215/locked/metrics.json)。BB144 新增 8 个流，各 10,000 次，种子 424242 至 424249，936 个探测位。两种码均使用 Z 检查、min-sum 至多 3,000 次和 OSD-CS 阶数 10。首发工程的 BP-OSD 配置只有 BB72。按[后续公开配置](https://github.com/Fadelis98/graphqec-paper/blob/121405599013db25a669f3c9b7f48da10484ddff/configs/benchmark/bposd_acc/BB144_high.json)核对 BB144 的算法和轮数。沿用 BB72 流划分对齐首发预算，未套用新版四节点调度。
- 三项固定样本均全部计入。两种解码器的基、输入和流划分不同，不能逐条配对。BB144 的网络列按原表另计 400,000 次。另见[五种颜色码全部 15 项](GRAPHQEC_NETWORKS_COMPARISON.md)。

## 为什么需要每次的错位数

每次解码的 K 个错误可以同时出现。对 N 次独立样本，以 K 的样本标准差除以 12√N 得 q 的标准误，再乘 (1−2q)^(1/r−1)/r。首发表缺逐次直方图，用总错块和总错位数约束 ΣK²。错位尽量均分给失败块时取下界，尽量集中在少数块且其余失败块各保留一位时取上界。与本次标准误平方相加再开根，乘三。差值的绝对值小于下界算相容，超过上界算超差，中间及边界保留未定。独立抽样为比较假设，未恢复作者的具体数据流。

| 码与方法 | 错位数，首发 → 本次 | 错块数，首发 → 本次 | 本次错块率 | 本次标准误，按整次 | 本次按独立位近似 |
|---|---:|---:|---:|---:|---:|
| BB72 GraphQEC | 8,745 → 8,631 | 1,555 → 1,572 | 1.96500% | 0.00004104 | 0.00001630 |
| BB72 BP-OSD | 37,034 → 39,453 | 6,116 → 6,486 | 8.10750% | 0.00009188 | 0.00003627 |
| BB144 BP-OSD | 19,642 → 21,007 | 3,524 → 3,806 | 4.75750% | 0.00003216 | 0.00001296 |

[原始分块摘要与直方图，BB72](results/graphqec-bb72-20261216/bb72.json) · [BB144](results/graphqec-bb72-20261216/bb144.json) · [整表和两种标准误](results/graphqec-bb72-20261216/metrics.json)。每个块含连续 1,000 条样本。程序检查分块序号、种子、输入、模型、脚本和计数后再合并。另从电路独立生成 BB72 的一个输入流和 BB144 的八个输入流。将每个流的探测事件矩阵、逻辑观测矩阵按行转为字节后依次拼接，9 份 SHA-256 均与推理时保存的一致。

## 从首发标签发现停止条件的变化

从论文定位作者仓库，按发布标签导出同版的配置、代码和计数表。首发和本次运行版的电路源码有变化。实际为两种码的 Z、ZX 各生成一次电路和探测错误模型，两个版本的四组摘要逐组完全相同。同一个码省去 DETECTOR 声明后，Z 与 ZX 的展开操作序列也相同。见[首发结果](results/graphqec-bb72-20261216/release.json)和[当前计算版本](results/graphqec-bb72-20261216/current.json)。

[首发循环](https://github.com/Fadelis98/graphqec-paper/blob/93466f4a79ae7596a570ddb54bd7947a0ed9f09b/graphqec/benchmark/evaluate.py#L70-L94)将批量和目标都按进程均分，逐进程累加错误位数。[另一版](https://github.com/Fadelis98/graphqec-paper/blob/51c40743d9cb83a468c4512e34752ea807f1ce21/graphqec/benchmark/evaluate.py#L404-L461)看跨进程的错误块数。两者不能混用。对 BB72 网络，首发记录为 8,745 个错位、1,555 个错块。前者超过 5,000，后者没有。仅凭总和不能确定两个进程各自何时停止。

另用[首发 BB72 基线配置](https://github.com/Fadelis98/graphqec-paper/blob/93466f4a79ae7596a570ddb54bd7947a0ed9f09b/configs/benchmark/bposd_acc/BB72.json)独立执行该版循环的计数规则。逐流等价模拟八进程，首批各 1,250 次，分别错了 576、609、556、613、589、577、607、621 位，均超过每流 125 位的目标。合计 10,000 次中有 777 个错块、4,748 个错位。比首发结果表少 70,000 次。作者实际运行参数仍未确定。故这组数据只用于排查，和固定 80,000 次分开。

## 复跑

在 qec 目录从已提交的分块计数复算。Python 3.11 标准库即可。绘图另需 Matplotlib 3.11.2。

```sh
python3 -B scripts/graphqec_bb72.py --output replay/bb/metrics.json
python3 -B -m unittest discover -s tests -p test_graphqec_bb72.py
python3 -B scripts/plot_graphqec_bb72.py replay/bb
```

重新生成输入和预测时，使用 [GraphQEC 运行环境](GRAPHQEC_D5_COMPARISON.md)。本次为 Python 3.11.15、NumPy 1.26.4、SciPy 1.12.0、Stim 1.15.0、ldpc 2.3.6、PyTorch 2.5.1、einops 0.8.1、safetensors 0.8.0。src 为作者仓库干净检出目录，含首发标签对象且 HEAD 为下述 cur。weights 为首发 BBcode.zip 解压后包含 BB72 的目录。权重、原仓库和论文全文不随本项目分发。

```sh
set -e
cur=51c40743d9cb83a468c4512e34752ea807f1ce21
old=93466f4a79ae7596a570ddb54bd7947a0ed9f09b
out=replay/bb-raw
mkdir -p "$out/initial"
git -C "$src" archive "$old" graphqec configs | tar -xf - -C "$out/initial"
python3 -B scripts/sample_graphqec_release.py --upstream "$src" --revision "$cur" --output "$out/current.json"
python3 -B scripts/sample_graphqec_release.py --upstream "$out/initial" --revision "$old" --output "$out/release.json"
python3 -B scripts/sample_graphqec_bb72.py --upstream "$src" --checkpoint "$weights/BB72/pretrain_latest/model.safetensors" --output "$out/nn"
for i in 0 1 2 3 4 5 6 7; do
  python3 -B scripts/sample_graphqec_bb144.py --upstream "$src" --rank "$i" --output "$out/bp"
done
python3 -B scripts/graphqec_bb72.py --nn "$out/nn" --bp "$out/bp" --source "$out" --output "$out/metrics.json"
```

BB72 可用 --workers K 并行，分别指定 --rank 0 至 K−1。BB144 按八个种子独立运行。每块写入临时文件后再改名。中断后在相同目录恢复，只有输入和配置相同的完整块才会跳过。Stim 的随机流可能随架构和构建变化。
