# Lougovski 图 11、12 缺失完全可分态的补点协议

## 固定问题与判据

补齐旧固定见证没有覆盖的 `R=0.2、0.6`，并与旧 `R=0.1、0.3、0.4、0.5` 合并，对图 11、12 的完全可分曲线各覆盖六点。原文主指标为条件单激发分布的方差和 `Δ=1−ΣᵢFᵢ²`。图中数字只作为已归档数字化中心，比较允差固定为绝对差 `±0.02`；新增可行态仅给最小值上界。有限搜索所得可行上界不能当全局最小值。只有全局下界高于容差上沿，或合法可行上界低于容差下沿，才判该点排除；界与容差带相交时记为“界内有重叠／未决”，不声称相容。

## 原文条件与沿用范围

Lougovski 等，*Verifying multipartite mode entanglement of W states*，arXiv:0903.0851v1（2009-03-04），§IV、式（30）、图 11、12；知识索引稳定 ID `kimble-publication-nn44k-rjp22`；正式版 DOI `10.1088/1367-2630/11/6/063029`。采用图 11 `η=0.50`、图 12 `η=0.55`，`q=0.1`，`R=8pr/(3q²)` 的大真空根，输出臂功率透射率 `0.60`，按式（30）逐行归一。原文损耗位置没有唯一指定，结论仅适用于此输出端接法。原图数字来自 `results/w-state-20261214/loss.csv` 中 `stage=output, mode=eq30, cut=separable, arm=1`；不把数字化小数位当原文精度。

原文方法与图示参数是主对照；`W_COHORTS` 的四个已核验可行态是固定本地参照；新补两点使用同一定位计算基态加有限真空概率乘积态的混合构造，并以既有 `W_COHORTS` 候选程序的确定性坐标搜索作本地扩展。`W_TANGENT` 的式（30）输出端支撑与损耗约定只用于确认网络定义，不替代全局上下界。作者代码检索沿用 `results/kimble-crosscheck-20261214/README.md` 的记录：按题名、DOI、arXiv 编号及主题词检索 GitHub 仓库和 README，未找到作者实现；没有联网重查。原文未给优化器、初值和搜索预算；本次不训练。

## 预算、态约束与角度补充

新补 `R=0.2、0.6` 各沿用 `W_COHORTS` 设定的九个确定性起点、最多 36 轮坐标变动及每次约束求解最多 44 次二分。新候选不与旧点混作同一搜索预算；只对各自可行候选按 `Δ` 选取。报告会逐态展开 16 个计算基振幅，重算混合权重、`p,q,r,R`、输出 `F,Δ` 和态归一，要求误差不超过 `1e-10`。

图 11、12 原印刷参数作为主结果。补充共同偏移闭区间沿用 `results/w-common-angle-20261217/metrics.json`：`δ∈[0.02945965252933258, 0.049752870720787934] rad`。固定输入态和权重，只改变网络角度；每区间 4096 等分，用既有全局导数界 `|dΔ/dδ|≤8` 给网格最大值加半格余量。它仅检验已构造固定态，不给出最优曲线，也不替代印刷参数结果。双精度运算没有定向舍入。

全局下界沿用 `results/w-mixture-20261215/comparison.csv`；四个旧可行上界来自 `results/w-cohorts-20261216/metrics.json`，新点可行上界来自本次显式态。低于原图下沿的上界足以排除；全局下界超过原图上沿也足以排除。下界与上界只作可证明的排除或未决判断，不把有限搜索解释成全局最优。

## 实际输入与复跑

脚本实际读取以下五个相对路径：

- `results/w-state-20261214/loss.csv`
- `results/w-cohorts-20261216/metrics.json`
- `results/w-dual-20261215/metrics.json`
- `results/w-common-angle-20261217/metrics.json`
- `results/w-mixture-20261215/comparison.csv`

从 `research/quantum-paper-lab/directions/control/` 运行，使用 Python 3 标准库：

```sh
python3 -B scripts/w_product_points.py --output results/w-product-points-20261218/metrics.json
python3 -B -m unittest discover -s tests -p test_w_product_points.py
```

首条命令同步生成同目录 UTF-8、LF 格式的 `comparison.csv`。测试会在系统临时目录独立重跑 CLI，并逐项检查两个新混合态的局域归一、16 分量态归一、权重、`p,q,r,R`、完整十二行输出和共同角度区间上界。
