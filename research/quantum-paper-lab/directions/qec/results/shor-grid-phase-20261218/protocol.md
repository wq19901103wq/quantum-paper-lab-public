# Shor–Smolin 共同格点相位对照协议

原文固定为 Shor 与 Smolin, arXiv:quant-ph/9604006v2（1996-04-12），表 I/II 第 11 页、图 3 第 13 页；沿用既有版本 PDF SHA-256 `7e4931962241af7ad0efa30807d2903a964d8e0a058a44b98571e68f7d828a0e`，EPS SHA-256 `81ac05098245a339bef2178e09d9db6e49dad4f1f071c6a8300af762a9c75e0f`。知识索引的稳定条目为 `shor-smolin-comparison`、`shor-rate-brackets-comparison`、`shor-bisection-comparison`。此前按题名、arXiv 编号、作者、主题检索作者实现及可复用项目，未确认作者代码；本轮离线沿用既有检索结论。

物理模型是独立 Werner Bell 对，按表 I 双边 XOR 和全部测量分支计算剩余源对条件熵 S(k,F)。原文基线为 k=1 hashing，主指标是 S=1 的每对输入产率阈值 F；表 II 比较 k=1…14，判据为首正产率共同格点首次命中四位印数（原印数左右各 0.00005，左闭右开）。训练、随机抽样、参数拟合及择优训练预算均为零。结果规则固定：给定共同等间距 F 步长 h 与相位，取严格大于连续根的第一个格点，恰落根上则走下一格；将该点四舍五入至四位后比表值。以有理数计算所有根和四舍五入边界对步长的余数，枚举这些断点及相邻区间中点；对所有行掩码统计最大覆盖与最小不可共同满足子集。

仅使用 Python 3 标准库。脚本读入 `results/shor-smolin-20261217/comparison.csv` 的已存连续根和表值，以及同目录 `figure-points.csv` 的图点；不重算完全图、不读绝对路径。沿用模型实现为 `scripts/shor_smolin.py`，EPS 标定为 x=572…2033、F=0.8095…0.815，EPS 横轴一步换算 FSPAN/1461。比较五种固定步长：0.0001、2^-13、2^-14、2^-15、EPS 横轴一步。

旧连续根仅 9/14 通过；五项 k=6,8,9,11,13 均在同一侧低于印值。图 3 旧判定为 609/832 点通过。上述为已有诊断，不与本轮格点诊断混合。运行命令：`python3 -B scripts/shor_grid_phase.py --output results/shor-grid-phase-20261218/metrics.json`；CSV 自动写到同目录。测试：`python3 -B -m unittest discover -s tests -p test_shor_grid_phase.py`。误差只按四位阈值窗口判断；格点解释是选值机制假说，不能归因为作者真实做法。图线平滑会使用框外控制点，图上可见间距不是原始采样规则的确证。
