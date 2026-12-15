# AtomMovr 图 5c 规模分析约定

先于实现制定。仅离线重算已提交的 20261210 运行，不新增仿真，不涉及图 5d/e。

主指标为整目标成功率（filling_fraction == 1），逐规模成功次数必须与 metrics.json 完全一致；浮点位点数还原容差 1e-8。比较六种规模 4、16、36、64、100、144 的本地与作者归档成功率及两端差值（百分点），不设事后复现通过阈值。

模型沿用 20×20、双物种、总装载率 0.6、中央 SEPARATE 目标、ZeroNoise、一次重排、无驱逐；速度 0.1 m/s、格距 5 μm、额外时间零。原方法 InsideOut、原文基线 NaiveParHung 分列；预算各算法各规模 1000 次，共 12000 次，训练与搜索均为零。所有失败计入，不能挑选子样本替代主指标。

先核对调度、批次 shot_start/shot_stop、合并列顺序和保存初态供应。只有确认算法实际输入保持不变才作同初态配对解释；单有共享池赋值不足以证明。作者与本地绝不配对。缺少作者运行时源码或输入快照时，列转移仅作为同索引描述，并给边际计数允许的恢复/新增失败界。

供应按两物种分别计数，每种需 N/2。失败分解先还原未正确填充位点，与 wrong_places 对照；没有终态占据或明确字段定义时，不把 wrong_places 自动解释成错误物种，更不把全阵列原子数当成目标占据。此时错误物种/空位只能给区间，缺少的条件明确记录。

来源：[论文 §6、图5](https://arxiv.org/html/2508.02670v2)，[固定作者 Notebook](https://github.com/bernienlab/atommovr/blob/cca2553985bb9d81b19cae9b83074df4816502f9/paper_figures.ipynb)，本地 ATOMMOVR_FIG5C_COMPARISON.md 与 scripts/run_atommovr_fig5c.py。仅用 Python3 标准库读取指定 NPY 字段；禁止 pickle。输出 metrics.json 与同目录 comparison.csv。

## 固定版本源码确认后的补充回放

检查固定提交中的 benchmarking.py 与 core.py 后，确认 wrong_places 合并了错物种与空位。为补上缺失的终态，使用原初态池按原顺序对 NaiveParHung 六个规模各 1,000 次做有记录的回放，逐次截取目标占据。没有新抽样。要求每次调用的输入等于该行初态，未正确填充位点数、填充率和全阵列原子数与原归档逐次一致。只在全部一致时报告回放的错物种、空位及两类同时发生的次数。归档的原始终态仍不可见。
