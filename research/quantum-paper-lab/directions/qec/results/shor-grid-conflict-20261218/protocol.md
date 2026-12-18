# Shor 与 Smolin 表 II 的统一等距取点假说

[原文 v2](https://arxiv.org/pdf/quant-ph/9604006v2#page=11) 第 11 页表 I、II。PDF SHA-256 为 `7e4931962241af7ad0efa30807d2903a964d8e0a058a44b98571e68f7d828a0e`。沿用[作者程序检索与五种固定步长](../../SHOR_GRID_PHASE_COMPARISON.md)及[连续根](../../SHOR_RATE_BRACKETS_COMPARISON.md)，未确认作者实现。唯一数值输入为 results/shor-smolin-20261217/comparison.csv。

独立 Werner 对，按表 I 进行双边 XOR 后的完整分支条件熵为 S，产率为 (1−S)/k。基线 k=1 为散列协议。原指标是 k=1…14 各行 S=1 的阈值 F，印数窗口为左闭右开的 ±0.00005。沿用连续根并列出本地减原文，不调整判据。检验一个补充假说，是否存在任意正实步长和任意共同相位，使每行第一个严格大于根的格点都落在各自印数窗内。训练、拟合和抽样预算为零。

把各根独立放宽 ±10⁻¹²，使用有理数运算。先由 k=5、14 两个端点与 k=6 的步长下限确定可能格数，再用 k=4、6、9、10、11 的必要条件逐个排除。若所有格数均能排除，证明这七行互相矛盾。另对全部六行子集寻找具体步长与相位，直接计算根区间两端的首个合格点。只有每组都找到可复核见证才主张七行为最少。找不到见证不推断无解。不推断作者确实使用等距网格。

在纠错目录运行 `python3 -B scripts/shor_grid_conflict.py --output results/shor-grid-conflict-20261218/metrics.json` 和 `python3 -B -m unittest discover -s tests -p test_shor_grid_conflict.py`。
