# MEK 图 8b 第三电路单端点改线穷举协议

原文为 Meier、Eastin 与 Knill, arXiv:1204.4221v1，图 8b。原指标是图注声称四个电路完全等价，即最大复振幅误差为 0。原文没有数值容差。本次采用绝对误差 `1e-12`，与既有 `MEK_IDENTITIES_COMPARISON.md` 一致。共同参照固定为第二、第四电路，逐一测第三电路与两者是否同时通过。

模型为图中五条线路上的理想 H、S、S†、CZ、受控 Y 门。无噪声，复数 binary64。复用 `scripts/mek_identities.py` 的门序 B、矩阵构造、两支 Kraus 收缩及图 2 编码基。本次枚举第三电路每个门的每个接线端点，分别替换到其余线路。保留门型、列顺序和控制/目标角色，排除同门端点重合或与同列其他门冲突的改线。预算是全部有限候选的穷举，不抽样、不训练、不择优。

每个候选分别比较全部 32 个计算基输入的 U、辅助位制备 `|+>` 后测量 `X=±1` 得到的未归一化 `K±=<±|U|+>`，以及这些映射限制到图 2 的四维数据码空间（U 还保留辅助位的两个基态）后的结果。每个量都须同时等于第二、第四幅。原印刷第三幅与已知 CZ 修正单独保留。原文没有可比较的小数结果，故论文值记为精确等式 0，本次报告误差及其与 0 的差。候选相等当且仅当误差不超过容差。全计算基 U、测量分支和编码子空间是互补诊断指标，不以其任一项冒充整篇蒸馏仿真。

只做理想电路块，不模拟图 4 的资源噪声或多轮蒸馏。结论仅针对已核的 v1 门列表与规定的单端点改线空间。作者源代码检索未确认可复用实现，原文和既有检索/端点核对见 `MEK_IDENTITIES_COMPARISON.md`。沿用的本地计算记录为 `results/mek-identities-20261216/`，此前单次指定 CZ 修复及其图 4 延伸分别见 `MEK_REPAIRED_COMPARISON.md`、`MEK_PRINTED_COMPARISON.md`。本次枚举不限于该指定修复。

从 qec 目录复跑：

```sh
python3 -B scripts/mek_wiring.py --output results/mek-wiring-20261217/metrics.json
python3 -B -m unittest discover -s tests -p test_mek_wiring.py
```

脚本同时生成同目录 `comparison.csv`（UTF-8、LF）。
