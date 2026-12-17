# Fern 与 Whaley 表 VII 双 Pauli 阈值：事前协议

## 目标与来源

本次只重算 Fern 与 Whaley《New lower bounds on the non-zero capacity of Pauli channels》arXiv:0708.1597v3 表 VII 的双 Pauli 阈值第三行（第 7 页），并独立扩展五位内码接相位翻转外码的外码长扫描。论文明确列出 5 in 74 的阈值 11.39425214%；既有实现 [FERN_TWO_PAULI_COMPARISON.md](../../FERN_TWO_PAULI_COMPARISON.md) 已按表印数做到容差内，但其“最优”只在 51–100 内成立。本次不以扩展扫描替代表 VII 对照，也不覆盖图 4 的图像逐点比较。

资料查找沿用本地知识索引稳定 ID `fern-two-pauli-comparison` 与来源 ID `arxiv:0708.1597`，论文版本为 v3；本地既有记录说明核对了该版原图源文件，未找到作者仿真程序。沿用范围限于 [scripts/fern_two_pauli.py](../../scripts/fern_two_pauli.py) 中复用的 `fern_whaley.flags` 五位码联合分布、傅里叶熵积分与偶矩级数方法，以及 [scripts/fern_whaley.py](../../scripts/fern_whaley.py) 的直接散列/单层阈值；这不是作者代码。

## 原文模型、指标、基线与预算

- **模型：** 每个物理比特独立通过双 Pauli 信道，`(pI,pX,pY,pZ)=(1-2p,p,0,p)`；五位位翻转内码接长度为 `n2` 的相位翻转外码，保留全部综合征。
- **主指标：** 使综合征平均逻辑条件熵 `H(X,Z|S)=1 bit` 的低噪声根 `p`。表 VII 以百分数报告。本次原文对照为 `n2=74` 的 5 in 74 行。
- **基线：** 同一表的直接散列行和单层五位码行作为上下文记录；它们沿用既有复算，不作为外码长搜索的候选。
- **预算：** 无训练、无随机抽样、无蒙特卡洛。对整数 `n2=1..512` 各求固定区间 `[0.10,0.12]` 内的根，使用保区间的 Illinois 假位法并以中点回退；残差达到 `2e-15 bit` 即停止（最多 80 次）。按未舍入阈值选最大者。每个候选根均再以 `logical_residual=H(X|S)-I` 稳定筛查，绝对残差上限为 `2e-12 bit`。
- **容差：** 表 VII 印数沿用既定 `5e-9` 个百分点。任何扩展最优差异不改变容差；扫描结果本身没有论文逐点目标，故只报告为扩展，不宣称该区间完整复现或整篇论文达标。

## 数值复核

512 长度扫描的根函数采用梯形积分 `h=0.01,W=32`；另将全部外码长代回未舍入的最高阈值，按既有的 `h=0.005,W=40` 设定重算稳定残差。仅当其他长度的残差扣除级数尾界后仍超过 2×10⁻¹² 比特，才保留唯一最高的判断。在表 VII 的 74 根、扫描的全局候选和可疑局部候选上，以 `h=0.0025,W=56` 复算，并同时记录截断上界；对照积分熵变化限于既定 `2e-12 bit`。若超限则结果不通过，不调宽界限。偶矩级数余项上界为 `2e-16 bit`。有限综合征熵枚举只用于 `n2=1..3` 的交叉检验，不外推到长码。特别检查 73、74、75 以及所有筛查标记的候选，以未舍入根及根处残差复核；候选筛选与表印数无关。

原文 Table VII 的三行固定值分别为 11.35460976%、11.33392680%、11.39425214%，差值定义为实算减论文，单位百分点。扫描按整数长度取未舍入根的最大值；并列时保留所有并列项。扫描范围外不作结论。

## 复跑

在 `research/quantum-paper-lab/directions/qec` 目录执行：

```sh
python3 -B scripts/fern_two_tail.py --output results/fern-two-tail-20261218/metrics.json
python3 -B -m unittest discover -s tests -p test_fern_two_tail.py
```

仅需 Python 3 标准库及目录内模块。脚本不得运行 Matplotlib 或其配置初始化；运行时只写指定的 `metrics.json` 和 LF 换行 `comparison.csv`。
