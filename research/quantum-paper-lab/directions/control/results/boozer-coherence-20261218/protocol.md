# Boozer 图 12c、d 双偏振相干项可行性协议

## 来源、模型与既有材料

原文采用 A. D. Boozer 等，*Theoretical analysis of the single-atom laser*，arXiv `quant-ph/0309133v2`（2004-05-26），图 12 第 15 页，绿色常相位理论曲线；索引稳定条目 `boozer-laser-comparison` 与本方向 `boozer-polarization-comparison`。知识索引和既有 `BOOZER_POLARIZATION_COMPARISON.md` 已记录检索范围；本次不联网，不重新搜索或运行作者代码。该归档没有作者提供的 `⟨a†b⟩` 序列或可复用作者实现。

原图读数与 `na,nb` 来自 `results/boozer-modes-20261216/comparison.csv`，其中 `paper` 是原图逐顶点像素标定，`na,nb` 是 32 原子态、双偏振腔模常相位稳态解的同一 99 个网格点。点数为 12c 51、12d 48。具体模型、通道和仍未知的失谐/矩阵元约定沿用 `BOOZER_MODES_COMPARISON.md` 及 `results/boozer-modes-20261216/protocol.md`：`I₄=13`、`x=7I₃/(9I₄)`、`θ=π/2`、`g:κ:γ=16:4.2:2.6`。本次只离线代数分析，不重新求解稳态。

## 对照、指标与规则

沿用原图纵轴满幅 2% 的绝对误差 `e=0.000118005`，不按结果更改。原方法主曲线仍是双偏振平均 `(na+nb)/2`；每点原值、平均值及差值继续逐行保留于 `comparison.csv`。本次扩展对照输出强度

`I(w)=w na+(1-w) nb + 2√(w(1-w)) Re⟨a†b⟩`, `0≤w≤1`, `|⟨a†b⟩|≤√(na nb)`.

对同一个跨点固定 `w`，每点相位和允许幅度可独立选择。于是可达强度区间为 `[(√(w na)−√((1−w)nb))², (√(w na)+√((1−w)nb))²]`；点可行当且仅当该区间与 `[paper−e,paper+e]` 相交。代码令 `s=√(w/(1−w))`，将两项改写为二次不等式，求其在 `s≥0` 的全部闭区间并求交；因此报告逐点全部可行区间、面板及合并 99 点的共同交集，以及任意 `w` 可覆盖的最大点数。根点保留为单点区间。

另固定等权 `w=1/2`，报告每点达到原读数容差带所需的最小归一相干幅度 `|⟨a†b⟩|/√(na nb)`，并列各面板最大值与最差点。若分母为零且目标容差不可达，结果记 `null`。该量是相干幅度要求，不是作者状态的测量值。

无训练、无随机采样、无参数搜索或优选点；使用全部原图 99 点，按上述固定容差判断。与原方法的平均曲线独立报告，不用相干扩展替换或重定义原曲线。结果仅检验数学可行性：共同交集非空并不表明作者实际制备了所需相干项，也不修正原稳态模型的其他差异。

## 复跑

工作目录为 `research/quantum-paper-lab/directions/control/`。`scripts/boozer_coherence.py` 仅用 Python 3 标准库，依相对脚本位置读取 `results/boozer-modes-20261216/comparison.csv`；任意 `--output` 路径均在其旁写 `comparison.csv`。

```sh
python3 -B scripts/boozer_coherence.py --output results/boozer-coherence-20261218/metrics.json
python3 -B -m unittest discover -s tests -p test_boozer_coherence.py
```

## 限制

原图值是像素读数而非作者表格；容差沿用前次判据。相干相位和幅度允许逐点任意变化，是对可行性的宽松上界，无法证明存在共同物理态或作者实际采用该项。参数约定的遗留不确定性见既有模式比较协议。本结果只补完该论文一项诊断，不声称完成论文或图 12 的整体复现。
