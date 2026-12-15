# RLIonS 图 4–6 置信带协议（运行前固定）

范围是既有 1,200 题归档完成时间的离线统计，不重新训练、不执行搬运动作。沿用 [QV 对照](../../RLIONS_QV_COMPARISON.md) 的原文、作者仓库和检索记录。作者版本为 m-schier/rlions 61cc190395ff237ec31de9d72a8d596ee711270a；eval_plot_qv.py 使用 seaborn.lineplot 默认均值、95% 百分位 bootstrap，未明确 seed。

输入为 Git 中 references/rlions-qv.jsonl.gz，已由 scripts/rlions_qv.py 逐条执行验证。标准库 gzip 逐行读取 JSON，仅取 runs 中 duration，不读取执行动作。图 4 方法为 x、heuristic；图 5 为 x、q、q3；图 6 为 x、linear。每个 6、10、…、50 比特档恰好 100 个不同题名；缺项、未解、非有限数均报错，不过滤。

先在原始 100 题锁定分母：图 4 同档 heuristic 平均步数，图 5/6 同档 ops 平均数。各题 duration 除此固定分母；再对每方法的归一化时长取均值。每点独立 random.Random("20261215:图号:方法:比特数")，1000 次有放回抽取 100 题；排序均值后以 (1000−1)p 线性插值得 2.5% 和 97.5%。不在 bootstrap 内重算分母，不采用逐题 ops 或 heuristic 比值。图 5/6 的 X 方法独立随机流，因此区间可以不同。

原均值来自输入头部 PDF 矢量读数，与上下限分列比较。均值和上下限均固定图 4 绝对容差 0.001 比例、图 5/6 绝对容差 0.01 步/门；不因运行结果放宽。逐个上下限比较；null 表示缺少 PDF 顶点，不插值、不视为通过。只有全部均值、全部上下限可用且达标才能称完整通过。

reference.json 精确保留从 arxiv:2605.22463v1 第 10–12 页矢量路径提取的读数，顺序为 6…50 步长 4；提取脚本见[原图读数](../../scripts/rlions_bands_inputs.py)。参考 seed 不可知，当前固定 seed 不追求原随机样本逐次相同。

论文物理模型、基线与训练/搜索预算差异沿用 QV 报告：X 双存储栈、Q 共用 50 槽，空槽转动四分之一步；原方法与 linear/heuristic/Q 基线分别列出。没有新增训练预算，未复现 PPO 100 万更新 × 250 环境 × 40 步；不推断同预算搜索或完整论文复现。

复跑（方向目录）：
```sh
python3 -B scripts/rlions_bands.py --output /tmp/rlions-bands/metrics.json
python3 -B -m unittest discover -s tests -p test_rlions_bands.py
```
仅写指定 output 与同级 UTF-8 LF comparison.csv。
