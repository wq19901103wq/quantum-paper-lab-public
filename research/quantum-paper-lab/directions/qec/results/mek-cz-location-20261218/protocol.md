# MEK 图 8b 单个 CZ 接点定位协议

## 来源与可复用材料

来源固定为 Meier、Eastin 与 Knill, *Magic-state distillation with the four-qubit code*，arXiv:1204.4221v1，[PDF 图 8b（末页）](https://arxiv.org/pdf/1204.4221v1)。仅判断图注声称的图 8b 第 3 块与第 2、4 块表示同一操作。稳定来源 ID 为 `arxiv:1204.4221`；沿[知识索引](../../../../catalog/knowledge.json)及[前作图 8 恒等式比较](../../MEK_IDENTITIES_COMPARISON.md)定位材料。前作已核对 v1 TeX 图 8b 的端点读取，并发现印刷 CZ(0,3) 与既知修订 CZ(0,2) 的差异；[MEK_REPAIRED_COMPARISON.md](../../MEK_REPAIRED_COMPARISON.md)还记录修订电路嵌入图 4 的独立结果。本次只对局部理想电路定位，不把修订图当作原文成功。

前置检索沿用上述前作记录：按论文题名、arXiv ID 和 Meier distillation 检索作者代码及可复用项目，未确认可直接运行的作者程序；本次复用本地已核对门序、矩阵、Kraus 分支和图 2 编码基 `scripts/mek_identities.py`。没有外部数据或联网材料。

## 模型、指标与基线

物理模型为五个理想比特、无噪声、Python 双精度复振幅。沿用原门序；初稿仅检验第 4 列，复核原门序后补上第 3 列。逐次只换一个 CZ 端点对。第 3 列为 (2,4)，第 4 列为 (0,3)，列从 1 起，线路从 0 起。每列 10 对，两次不改动的情况合为同一基线。门列顺序、其余各门及门类型不变。

原文主指标是第 3 块分别等于第 2、4 块的精确矩阵恒等式，论文目标最大绝对残差为 0。对每一端点对分别计算：

- 完整 32×32 酉矩阵 U；
- 辅助输入 |+⟩、X 测量两结果得到的 16×16、未归一化 K+ 与 K−；
- 图 2 四维编码输入限制下的 U、K+、K−，保留整个逻辑子空间。

每个矩阵比较各自独立拟合一个整体相位，主残差为相位对齐后的最大复矩阵元绝对差；同时列出未对齐最大绝对差及拟合相位。U 编码限制保留辅助位两个输入扇区（I₂⊗V），K 分支限制为 V。事前容差为 `1e-12`，通过要求分别对照第 2、4 块均不超过容差。预算为穷举 19 条线路及上述六种矩阵、两参考块；不抽样、不训练、不筛选。

选择规则固定为所有符合端点枚举的方案，不按结果删选。已知修订 (0,2) 只作为预先已知候选核对。印刷 (0,3) 结果独立保留为论文基线；即便修订通过，也只能得出接点诊断结论，不能改称原文印刷等式成功。

## 复跑

在 `research/quantum-paper-lab/directions/qec/` 下执行：

```sh
outdir="$(mktemp -d)"
python3 -B scripts/mek_cz_location.py --output "$outdir/metrics.json"
python3 -B -m unittest discover -s tests -p test_mek_cz_location.py
```

脚本同时在临时目录写出 LF 行尾的 `comparison.csv`；`-B` 禁止写 pycache。仅使用 Python 3 标准库。
