# Fern 表 IV Steane 第三级计算约定

- 原文：Jesse Fern, *Correctable noise of quantum error correcting codes under adaptive concatenation*, arXiv:quant-ph/0703258v3（2008-02-27），第 4 页表 IV；稳定 ID：`arxiv:quant-ph/0703258`。本地知识索引记录原文文件为 5 页、SHA-256 `130d10b0f7868fdf5469e84bccae78abd52acf45024139aab4b2da0d8baddda0`。本地没有确认到作者计算源码；复用范围是 `scripts/fern_adaptive.py` 的第 0–2 级后验、逻辑平移及 Fano 自同构方法，以及 `scripts/fern_third.py` 的分支熵和根求解思路。
- 模型：表 IV 的独立 X、Z 轴噪声。Steane CSS 两轴综合征和逻辑位严格因子化，阈值按单轴二元噪声 (H=0.5) 求解。单轴七位变量以列标签 1…7 表示，综合征为列标签异或和，逻辑位为总奇偶性；每个综合征含逻辑 0、1 两个未归一化后验质量。
- 目标值（p，百分数）：0 级 11.00278644%，1 级 10.94286393%，2 级 10.95683308%，3 级 10.960(0)%（按原表印数记为 10.9600%）。0–2 级是回归对照，唯一新目标是 3 级。主指标为单轴平均条件逻辑二元熵等于 0.5 bit 时的物理 p。
- 基线：0 级为未编码二元物理熵；1、2 级沿用自适应 Steane 逻辑标签恢复与条件后验，不将未知逻辑翻转合并。训练预算为零；不训练模型。低层完整枚举，以整数质量和最简分数判定后验相等。
- 允差：0–2 级与原表差值绝对值不超过 5×10⁻⁹ 个百分点；第三级不超过 0.0005 个百分点。第三级还须达到分组抽样三倍标准误不超过该允差，或认证夹根误差不超过该允差。不得用无误差估计的点值宣称通过。
- 第三级固定用 C++17 单线程枚举 Fano 轨道，不分箱、不抽样。按任务指定的印数允差先检查 10.9595% 和 10.9605%，再用割线估计附近的点收窄区间。在割线估计左右各取 0.000001 个百分点，保留 H−0.5 异号且两端距零均超过 10⁻⁹ bit 的实算端点，报告中点和半宽，整段须落在允差内。若未夹住则扩大搜索并如实记录超差。低层独立二分。
- 复跑：在 `research/quantum-paper-lab/directions/qec` 执行 `python3 -B scripts/fern_steane_bits.py --output results/fern-steane-bits-20261217/metrics.json`；同目录生成 `comparison.csv`。测试：`python3 -B -m unittest discover -s tests -p test_fern_steane_bits.py -v`。仅用标准库。
