# Kimble 图 4 固定角虚线的频谱幂次与 SQL 归一化反推协议

按 [gr-qc/0008026v2](https://arxiv.org/pdf/gr-qc/0008026v2) 第 9 页图 4 的固定压缩角虚线（式 (52) 区域）比较。先读 [QND_OPTICS_COMPARISON.md](../../QND_OPTICS_COMPARISON.md)、[QND_FIXED_COMPARISON.md](../../QND_FIXED_COMPARISON.md)、[QND_PHASE_COMPARISON.md](../../QND_PHASE_COMPARISON.md)；前次已排除任何频率无关固定协方差（qnd-fixed / qnd-minimax 全局界 13.496%）和角度/相位写法差异（qnd-phase）。本次**不重复**固定协方差搜索与相位扫描，不做逐点拟合，单列两个探索性角度和跟踪比例的可行区间。全部为确定性闭式计算，只用 Python 3 标准库。

## 固定口径

- 指标：图 4 纵轴为振幅比 `A = sqrt(Sh)/h_SQL(γ)`。图内折线以角频率处 SQL 折到 γ 处的 SQL 显示，即 `/x`，`x=Ω/γ`；同图 SQL 曲线就是 `1/x`。主指标为全部 101 点相对振幅偏差 `max|A/paper − 1|`，容差 **3%**。
- 物理模型：`p=I₀/I_SQL=1`，`s=e^{-2R}=0.1`，光机耦合 `K=2p/[x²(1+x²)]`（式 19），固定角式 (52) `W=[s(K+1)²+(K−1)²/s]/(4K)`，`A=√W/x`。协方差交叉项符号沿用本方向本地约定（论文 λ=−π/4 对应本地 λ=+π/4）。
- 基线：同图 SQL=1/x、常规 conv、压缩输入 si、变分输出 vo、压缩变分 sv 各按论文闭式，作为图内刻度与归一化交叉约束；qnd-optics 归档读数基线为 SQL 0.016%、conv 2.900%、si 2.381%、vo 0.022%、sv 0.019%。
- 反推问题：由固定角谱**两部分**（低频、高频）的幂次与**极小值**判定作者画图所用 K 与 SQL 归一是否有别，候选覆盖：频率幂次、臂腔极点宽度、功率 p、式 (52) 两项分配、SQL 归一化写法；另以同一批候选与最接近的角度跟踪诊断作对照。
- 预算：闭式求值，无训练、无随机、无逐点拟合；候选数为脚本内固定的 19 个（含 2 个角度跟踪诊断和 1 个非物理诊断），按来源区分原文条件和本地探索值，不从曲线反推唯一最佳化参数。
- 结果选择：每个候选以 101 点最大相对振幅偏差判定，`≤3%` 记通过；`comparison.csv` 保留全部逐点差值与未通过点，不删除失败点。调参或诊断候选即使更接近也只记为“本地诊断”，不视为原文条件达标。
- 输出：`--output DIR/metrics.json` 与同目录 `comparison.csv`；JSON 不含时间戳与系统绝对路径，CSV 用 LF 行尾。

## 复跑

在方向目录执行：

```sh
python3 -B scripts/qnd_spectrum.py --output results/qnd-spectrum-20261215/metrics.json
python3 -B -m unittest discover -s tests -p test_qnd_spectrum.py
```
## 复核时追加的两项计算

初算将 x=1 处的 √s 当成纵坐标最小值。改为对 W/x² 求导，仍按图中 101 个顶点比较。两个跟踪角只是探索点。另对整个 t∈[0,1] 反求每点满足相同 3% 要求的闭区间，并取交集。以空交集排除这族假设，不取最接近的点替代原文。
