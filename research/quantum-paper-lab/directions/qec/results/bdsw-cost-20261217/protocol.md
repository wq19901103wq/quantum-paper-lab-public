# BDSW 拆分成本搜索协议

范围：Bennett 等，quant-ph/9604024v2，第 61 页五对纠错例；与本地 `bdsw-search-20261214` 精确搜索及原文整数对照。沿用 [BDSW_FIVE_COMPARISON.md](../../BDSW_FIVE_COMPARISON.md)、[BDSW_RANDOM_COMPARISON.md](../../BDSW_RANDOM_COMPARISON.md) 已记录的 arXiv 源码（`EPP30.tex`）核对与作者代码检索；已有记录未找到该随机搜索的可复用作者程序。本轮不把本地启发式当作作者搜索。

- 模型：五对 Bell 标签按每对 `(相位, 振幅)` 排列；GF(2)¹⁰，有向 BXOR、双侧 Ry、复合 `XRx=σxBx`。测第 2–5 对的振幅位，首对保留。常量 Z 只平移标签，不影响式 (74) 的同测量恢复判定，成本记 0 并从差分搜索省略。
- 判定：主条件式 (74)，16 个输入（无错及 15 个单对 Pauli 错误）均无恢复歧义；同步记录式 (75) 的 16 个测量是否互异。读出位序固定相位/振幅定义，不跨重标记合并读出相位与振幅。
- 本地精确基线：旧 Dijkstra 优先复合操作成本、再 BXOR，XRx 算 1；最优 9 个复合操作、拆分后 11、6 BXOR。原文第 61 页给 11 次操作、6 BXOR，未公开逐门序列。随机搜索是不同任务。
- 新目标：每个 Ry、有向 BXOR 成本 1，XRx 成本 2；按总拆分成本最小，其次 BXOR 数最少。Dijkstra 在全部允许门和输入位置置换等价类上搜索，首次命中即为字典序全局最优；无随机预算，单进程单 CPU。常量 Z 省略不影响最优值。
- 取舍与容差：仅按上述两级目标取解；GF(2) 判定精确，容差 0。每个获选电路用逐输入回放独立复核式 (74)/(75)。论文值只比较整数成本与 BXOR；没有逐门论文电路可回放。达标范围为本地门库和计数约定下的精确最优及 16 输入代数条件，不代表复原作者随机搜索。

原文：[PDF 第 61 页](https://arxiv.org/pdf/quant-ph/9604024v2#page=61)。复跑：从 `research/quantum-paper-lab/directions/qec` 执行 `python3 scripts/bdsw_cost.py --output results/bdsw-cost-20261217/metrics.json`，再执行 `python3 -m unittest discover -s tests -p 'test_bdsw_cost.py'`。搜索用 Python 标准库，另以 NumPy 复振幅传播检查两条电路。

补充目标在运行前固定。沿用相同门集，另做一次独立精确搜索，先最小化 BXOR 数，再最小化拆分成本。两次搜索均完整报告，不能混用两条电路的最小值。
