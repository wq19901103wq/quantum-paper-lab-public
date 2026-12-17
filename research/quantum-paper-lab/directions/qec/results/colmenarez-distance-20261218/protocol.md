# Colmenarez 图 5 加态码距效应协议

## 范围与来源

只分析 arXiv:2601.05113 的逻辑加态，比较固定布局、编码和实际物理错误率 (p) 下相邻码距 (d) 与 (d+2)。预印本图 5 读数和正式版补充材料 S4 读数分别统计，不跨版本补点、不插值。该指标是码距抑制 (r(d)/r(d+2))，不重做此前不同编码的 234 组排序，也不据此宣称整篇论文完成。

原文与检索/复用记录沿用 `COLMENAREZ_COMPARISON.md`、`COLMENAREZ_PLUS_COMPARISON.md`、`COLMENAREZ_S4_REPEAT_COMPARISON.md`、`COLMENAREZ_EXACT_COMPARISON.md` 及知识索引稳定 ID `arxiv:2601.05113`。论文模型为作者表面码编码电路：CX 后双比特退极化、加态制备翻转、理想末端读出；主指标为纠错后逻辑错误概率。原文曲线是各版本基线，本地固定参照是 `COLMENAREZ_EXACT` 两批合并计数（每个条件 10,000,000 shots）；plus 数据只核对 index 与实际 (p)，不替代计数。编码方法、布局、预算和采样方法均沿原电路与既有记录，不重新采样或训练。原文没有针对比值/对数差的容差，故不设达标阈值；仅报告差异。

输入：`results/colmenarez-exact-20261217/comparison.csv`（362 条本地双批率及预印本坐标）、`results/colmenarez-mirror-20261215/s4.csv`（正式 S4 独立读数）、`results/colmenarez-plus-20261215/comparison.csv`（index 对应实际 p）。不得把 `journal_worst` 当成预印本读数，也不得把两个版本平均或拼接。

## 配对与统计规则

以 `(layout, scheme, index)` 配对 (d=3,5,7,9) 与 (d+2)。必须在 plus 输入中找到相同键两码距的记录，且实际浮点 (p) 相等；只纳入对应版本两端均有有限读数、本地两端计数齐全的配对。零错误率导致比值或对数未定义时保留在 CSV，标为无有效对数，不造比值。逐配对计算原文比值、本地比值、二者对数差 `log(local_ratio)-log(paper_ratio)`；“同向”指二者对数比值同号，“并列”指至少一方对数比值为零，“相反”指两者非零且异号。最大差值按绝对对数差选取。分别汇总预印本和 S4 的有效对数、同向、并列、相反及最大差配对。

此前 361/362 原图容差结果、唯一超差点旋转 ME d=11,index=5 的配对（若存在相邻码距对）单独列出。其双批为 27/10,000,000；后续选点追样 177/60,000,000 不纳入本地固定参照。全部指标是描述性码距效应，不改变原容差判定，也不把次要对照算作整篇完成。

## 复跑

从本方向目录执行：

```sh
python3 -B scripts/colmenarez_distance.py --output results/colmenarez-distance-20261218/metrics.json
python3 -B -m unittest discover -s tests -p test_colmenarez_distance.py
```

脚本只用 Python 标准库，同时生成 LF 行尾 `comparison.csv`。CSV 保存逐配对结果；JSON 保存分版本汇总和输入文件名。
