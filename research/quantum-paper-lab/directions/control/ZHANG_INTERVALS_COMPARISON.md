# Zhang 图19：图10取点误差传播与统一 q,t

原文：[quant-ph/0207076v1](https://arxiv.org/pdf/quant-ph/0207076v1)、
[PRA 67, 033802](https://doi.org/10.1103/PhysRevA.67.033802)。沿用
[ZHANG_TELEPORT](ZHANG_TELEPORT_COMPARISON.md) 的式(4)与作者实现检索结论（未确认专用代码），及
[ZHANG_COUPLED](ZHANG_COUPLED_COMPARISON.md)/[ZHANG_JOINT](ZHANG_JOINT_COMPARISON.md) 的坐标、四基线与容差。
本次仅传播图10纵坐标 ±0.05329922183 dB；图19容差保持 0.00407654852225116。

## 四基线与区间诊断

固定原四基线逐点用式(4)，中心输入通过数不变：方块 Bob/.972、Bob/.990、Victor/.972、Victor/.990
为 1/7、7/7、7/7、2/7；三角为 1/7、1/7、1/7、7/7；实测圈 4/6。60 mW 原图方块
0.6668418073、三角 0.7009896954；四基线（同上顺序）方块本次/差值 = .6758763558/+.0090345485、
.6668926380/+.0000508308、.6671799251/+.0003381178、.6587258072/−.0081160001；三角 =
.7243332273/+.0233435320、.7122112504/+.0112215550、.7127325030/+.0117428076、
.7013906569/+.0004009615（差值=本次−原图）。

输入双支各扩成 ±0.05329922183 dB 区间后，四基线非零点仅 25/48 的 F 区间与原图带相交；
该列仅为敏感性诊断，**未计入通过，也不当作达标**。

## 统一 q,t

q=.988xi²，t=√alpha_v；Bob xi5=1 固定 t=1，Victor xi5=.975、0<t≤1。式(4)化为
D=1+V=D0+N(t)/q；输入区间端点给 q 上下界，对12个非零点求交并核验物理性。

- **Bob**：t=1 时 q∈[0.9842688640, 0.988]，可行。见证 q=0.9861344320、t=1，最大
  |ΔF|=.0034992198；最小 SA=1.140407，S,A>0。
- **Victor**：q∈[0.9570683380, 0.9676145785]，扫描中的最大间隙 +0.0105462405，在 t=1。
  见证 q=0.9623414582、t=1，最大 |ΔF|=.0028132510，最小 SA=1.131502；固定内点
  t=.95、q=.9026463354 亦通过（最大 |ΔF|=.0035077549，最小 SA=1.108144）。
- 旧固定输入在 t=1 的 q 间隙为 −0.0053103366；本次 Victor 为 +0.0105462405，差 +0.0158565771。
  放宽物理约束两类仍可行，故无需给出判空点对。见证输入偏差均在 ±0.05329922183 dB 内
  （若干点贴近端点），均满足 q≥0.8235463262、S,A>0、SA≥1。这是敏感性可行，**非论文达标**。

## 方法与限制

有效方法：把保真度容差换成 D∈[L,U]，按双支单调性取输入端点，得到随 t 变化的 q 上下界；
闭区间求交后用式(4)直接二分构造可回放见证并逐点核验物理性。限制：只传播图10纵坐标误差，
未计横坐标误差、相位、非单位归一化增益；图10物理模型仍未复现；无原始数组或作者代码。
区间统计只计非零泵浦的 48 项。直接比较输入方差与上下界，dB 偏差按原值记录，不裁剪。

## 复跑与文件

在 control 目录用 Python3.11 标准库：

```sh
python3 -B scripts/zhang_intervals.py --output "$TMPDIR/zhang-intervals/metrics.json"
python3 -B -m unittest discover -s tests -p test_zhang_intervals.py
```

[脚本](scripts/zhang_intervals.py) · [测试](tests/test_zhang_intervals.py) ·
[metrics.json](results/zhang-intervals-20261216/metrics.json) ·
[comparison.csv](results/zhang-intervals-20261216/comparison.csv)（UTF-8 LF，62行）·
[protocol.md](results/zhang-intervals-20261216/protocol.md) ·
[run.json](results/zhang-intervals-20261216/run.json)
