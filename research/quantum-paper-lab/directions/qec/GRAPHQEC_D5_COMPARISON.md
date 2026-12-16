# GraphQEC 表 1 的码距 5 三项通过，图 S1 匹配基线通过 69/70 点

把[码距 3 的空闲噪声修正](GRAPHQEC_VERSIONS_COMPARISON.md)固定后，直接预测 Hu 等[表 1 第 15 页](https://arxiv.org/pdf/2502.19971v2#page=15)的 [[19,1,5]]。三个解码器的每轮逻辑错误率与首发计数相容，顺序也一致。两个码距合计通过 6/6 项。神经网络使用作者发布权重。本次没有重训，尚未覆盖更大码距的网络、所有码族与速度。

[逐点对照](results/graphqec-d5-20261216/comparison.csv) · [判定与扩展顺序](results/graphqec-d5-20261216/protocol.md) · [计算汇总](results/graphqec-d5-20261216/metrics.json) · [复跑记录](results/graphqec-d5-20261216/run.json)

## 表 1 的每轮逻辑错误率

物理错误率 p=0.005，rmax=4。每种方法 80,000 次，按[式 S11](https://arxiv.org/pdf/2502.19971v2#page=26)将失败逻辑位比例 q 换成每轮错误率 [1−(1−2q)^(1/5)]/2。差值均取本次减参照，判定用未舍入首发计数和三倍合并标准误。对两次计数分别将比例的标准误经上述函数的一阶导数传播，再平方相加开方。

| 方法 | 论文印数 | 首发错误数 → 本次 | 首发换算 | 本次 | 相对印数 | 相对首发 | 允许差值 |
|---|---:|---:|---:|---:|---:|---:|---:|
| GraphQEC | 0.0143 | 5401 → 5319 | 0.01429708 | 0.01406707 | −0.00023293 | −0.00023001 | 0.00084157 |
| Concat-Matching | 0.0226 | 8245 → 8249 | 0.02255821 | 0.02257024 | −0.00002976 | +0.00001203 | 0.00109729 |
| BP-OSD | 0.0236 | 8580 → 8471 | 0.02356984 | 0.02323974 | −0.00036026 | −0.00033010 | 0.00112138 |

按补充材料 S5 对全部 37 个物理位加空闲噪声。BP-OSD 的 Z 电路补回 135 次单比特退极化作用，仅保留 54 个探测声明，另两种方法保留 90 个。与完整 ZX 电路删去 X 探测声明比较时，最初指令顺序不同。逐层检查发现是集合枚举次序不同。只对同层、同概率、彼此独立的单比特退极化靶点排序后，两份电路逐条一致。

公开配置目录缺少对应的模型配置。从首发压缩包的 TCd5/pretrain.json 取 model 段，核对 Tanner 图并严格加载 11,080,821 个参数。在 CPU 上一次解码整段综合征，78,289 个不同输入各求一次预测，按索引还原每次采样并分别对真值计分。前 1,000 次的预测与直接解码完全相同。没有依据误差选择权重或随机种子。

## 图 S1 左下的 Concat-Matching

![左侧比较原始计数与本地曲线，右侧按合并标准误标出唯一超差点](results/graphqec-d5-20261216/comparison.png)

在[图 S1 第 32 页](https://arxiv.org/pdf/2502.19971v2#page=32)按矢量标记中心和对数网格读数。新增 56 个点与原始计数换算值的最大坐标偏差为 0.001929 PDF 点，低于 0.02 的上限。码距 3 复用[已有的 14 个点](GRAPHQEC_COLOR_COMPARISON.md)。

| 码距 | 本次新增匹配采样 | 通过 | p=0.005 表 1 印数 | 本次 | 相对印数 |
|---:|---:|---:|---:|---:|---:|
| 3 | 0 | 14/14 | 0.0364 | 0.03626699 | −0.00013301 |
| 5 | 1,510,000 | 14/14 | 0.0226 | 0.02257024 | −0.00002976 |
| 7 | 2,640,000 | 13/14（追加后 14/14） | 0.0192 | 0.01946998 | +0.00026998 |
| 9 | 5,960,000 | 14/14 | 0.0185 | 0.01839544 | −0.00010456 |
| 11 | 15,740,000 | 14/14 | 0.0179 | 0.01811058 | +0.00021058 |

原唯一超差点为 d=7、p=0.0045。首批各 80,000 次中，首发 7,101 次出错，本次 7,538 次；每轮错误率从 0.01376672 到 0.01469469，差 +0.00092796，超过允许的 0.00073478，偏高 3.789 个合并标准误。

2026-12-16 按[事前约定](results/graphqec-figs1-d7-20261216/protocol.md)用不重叠的新种子 425242–425273 追加 32 万次，全部纳入。合并 40 万次共错 36,722 次，每轮错误率 **0.01428227**，比首发高 +0.00051554，落在合并标准误给出的 ±0.00056020 内（追加的 32 万次单独为 0.01417949）。该点在高样本量下与首发相容，保留首批 8 万次记录，不据此宣称全部 70 点都已逐点吻合。[追加运行记录](results/graphqec-figs1-d7-20261216/metrics.json) · [逐项差值](results/graphqec-figs1-d7-20261216/comparison.csv)

```sh
python3 -B scripts/graphqec_figs1_d7_extra.py --upstream <graphqec-paper> \
  --initial <full_acc_results.csv> --output results/graphqec-figs1-d7-20261216
python3 -B -m unittest discover -s tests -p 'test_graphqec_figs1_d7_extra.py'
```

匹配基线共 25,850,000 次，已含表中码距 5 的同一批采样。另两种方法共 160,000 次，本次新增共 26,010,000 次。每点沿用首发总量，基线按 10,000 次分块用种子 424242+j，网络用单流 424242。未还原作者多进程连续采样与同步停机。不同 p 复用种子，逐点判定不能解释为整组联合置信度。

## 复查唯一超差点的输入精度

[作者说明第 11 节](https://github.com/Fadelis98/graphqec-paper/blob/121405599013db25a669f3c9b7f48da10484ddff/REPRODUCTION.md)提醒，早期电路按浮点等分网格生成。回查[作者取点程序](https://github.com/Fadelis98/graphqec-paper/blob/51c40743d9cb83a468c4512e34752ea807f1ce21/graphqec/benchmark/evaluate.py#L89)和[对应配置](https://github.com/Fadelis98/graphqec-paper/blob/51c40743d9cb83a468c4512e34752ea807f1ce21/configs/benchmark/concat_matching_acc/TCd7.json)，这组 14 点中的 0.0045 和 0.0055 都比程序实际取值小一个浮点间隔。

用相同的 8 个种子，对每个码距的两点各做 80,000 对比较。10 组的探测器错误模型文本摘要都改变了，但 **800,000 对样本中，探测记录、逻辑真值与预测各有 0 对改变**。码距 7 的 0.0045000000000000005 与 0.0045 同为 7,538 次错误。舍入无法解释本环境与这批种子下的超差。配对复查沿用相同随机流，不增加主结果的独立样本数。

| 码距与原始记录 | p=0.0045 首发 | 四舍五入 / 等分 | p=0.0055 首发 | 四舍五入 / 等分 |
|---|---:|---:|---:|---:|
| [3](results/graphqec-d5-20261216/grid-3.json) | 7205 | 7227 / 7227 | 9051 | 9224 / 9224 |
| [5](results/graphqec-d5-20261216/grid-5.json) | 6657 | 6503 / 6503 | 9706 | 9714 / 9714 |
| [7](results/graphqec-d5-20261216/grid-7.json) | 7101 | 7538 / 7538 | 11921 | 12219 / 12219 |
| [9](results/graphqec-d5-20261216/grid-9.json) | 8097 | 8285 / 8285 | 14579 | 14841 / 14841 |
| [11](results/graphqec-d5-20261216/grid-11.json) | 9184 | 9124 / 9124 | 17369 | 17541 / 17541 |

## 先用作者计数重算四项阈值

[正文第 7 页](https://arxiv.org/pdf/2502.19971v2#page=7)给出四个印数。[式 S15](https://arxiv.org/pdf/2502.19971v2#page=27)给出函数形式。先用全部 d≥5 的 56 点按对数残差等权拟合，首发匹配基线得到 0.005773689，偏高 0.000474689。用 git ls-remote --symref 确认作者默认分支为 camera_ready，从[复跑说明第 5 节](https://github.com/Fadelis98/graphqec-paper/blob/121405599013db25a669f3c9b7f48da10484ddff/REPRODUCTION.md)追到 [legacy_fit 和筛选条件](https://github.com/Fadelis98/graphqec-paper/blob/121405599013db25a669f3c9b7f48da10484ddff/graphqec/benchmark/threshold.py#L339-L350)。沿用旧版初值 [0.05, 0.009, 0.15, 0.9]，对照目标固定为 arXiv v2 印数。

以下只对[首发计数的 132 行输入](results/graphqec-d5-20261216/threshold-inputs.csv)做[离线重算](results/graphqec-d5-20261216/thresholds.json)。用失败逻辑位数除以 k 和总次数，再按 rmax+1 轮换算。颜色码取 d≥5 且 p≤0.0055，网络缺 d=11、p=0.001 一行，保留缺失。BB 码取 p≤0.0075，其中网络在 n=144 还去掉 p≤0.002。允许差值为印刷末位的一半，即 0.0000005。

| 码族和方法 | 点数 | 原文 | 首发重算 | 差值 | 判定 |
|---|---:|---:|---:|---:|---|
| 颜色码 Concat-Matching | 40 | 0.005299 | 0.005298725 | −0.000000275 | 通过 |
| 颜色码 GraphQEC | 39 | 0.007101 | 0.007101435 | +0.000000435 | 通过 |
| BB 码 BP-OSD | 28 | 0.007582 | 0.007875737 | +0.000293737 | 超差 |
| BB 码 GraphQEC | 25 | 0.007619 | 0.007329307 | −0.000289693 | 超差 |

**独立仿真的匹配基线阈值仍未达标。** 同样的 40 点得到 0.005277896，相对论文差 −0.000021104。全部 56 点为 0.005753504，差 +0.000454504。[作者函数](results/graphqec-d5-20261216/author-fit.json)与固定 β 后独立做线性回归、搜索最小残差的结果相差小于 10⁻⁷。BB 码只有两个尺寸，分开拟合两条对数直线后直接求交也验证了重算结果。现有差异尚不能归因于求解器，也不能用公开表重算代替独立训练。

## 复跑

在 qec 目录，前两条命令用 Python 3.11 标准库重算归档计数和对照，画图另用 Matplotlib 3.11.2。

```sh
python3 -B scripts/graphqec_d5.py --output replay/d5/metrics.json
python3 -B -m unittest discover -s tests -p test_graphqec_d5.py
python3 -B scripts/plot_graphqec_d5.py replay/d5
```

从头采样使用[码距 3 的模拟环境](GRAPHQEC_VERSIONS_COMPARISON.md)，ldpc 固定 2.3.6，另装 pandas 3.0.6 和 Matplotlib 3.11.2。src 指向[作者仓库](https://github.com/Fadelis98/graphqec-paper/tree/51c40743d9cb83a468c4512e34752ea807f1ce21)的干净检出。另取上述 camera_ready 提交中 graphqec/benchmark 下的 threshold.py 和 paper_stats.py，按相同目录结构放入空目录 fit。脚本检查文件摘要。folder 指向 [Colorcode.zip](https://github.com/Fadelis98/graphqec-paper/releases/download/initial_submission/Colorcode.zip) 中的 TCd5，initial 指向[首发数据](https://github.com/Fadelis98/graphqec-paper/releases/download/initial_submission/benchmark_result_data.zip)中的 full_acc_results.csv。准备好 v2 PDF 和 Poppler 26.06。out 指向新目录，分块缓存只在相同代码、输入和环境下续用。Stim 采样可能随平台指令集改变。

```sh
mkdir -p "$out"
for m in GraphQEC BPOSD ConcatMatching; do
  python3 -B scripts/sample_graphqec_d5.py --upstream "$src" --folder "$folder" --method "$m" --output "$out/d5-$m.json"
done
for d in 5 7 9 11; do
  python3 -B scripts/sample_graphqec_matching.py --upstream "$src" --initial "$initial" --distance "$d" --output "$out/cm-$d.json"
done
python3 -B scripts/sample_graphqec_matching.py --upstream "$src" --initial "$initial" --extend --workers 6 --output "$out/cm-more.json"
pdftocairo -svg -f 32 -l 32 2502.19971v2.pdf "$out/s1.svg"
python3 -B scripts/read_graphqec_matching.py "$out/s1.svg" "$out/s1.csv"
python3 -B scripts/fit_graphqec_matching.py --source "$fit" --data "$out"
python3 -B scripts/graphqec_threshold_counts.py --source "$fit" --initial "$initial" --output "$out/thresholds.json"
python3 -B scripts/graphqec_d5.py --data "$out" --output "$out/metrics.json"
python3 -B scripts/plot_graphqec_d5.py "$out"
```

在同一个模拟环境中，可用归档的两份 comparison.csv 单独复跑浮点精度比较。脚本检查作者提交、配置与四位小数下的错误数。若平台生成的抽样不同，脚本会报告计数不一致。

```sh
for d in 3 5 7 9 11; do
  python3 -B scripts/graphqec_matching_grid.py --upstream "$src" --distance "$d" --output "$out/grid-$d.json"
done
```
