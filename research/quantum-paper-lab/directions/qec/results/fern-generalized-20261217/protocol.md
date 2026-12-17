# 广义 Shor 码复算协议

范围仅为 Fern、Kempe、Simić 与 Sastry，*Generalized Performance of Concatenated Quantum Codes — A Dynamical Systems Approach*，arXiv:quant-ph/0409084v2，第 6 页 V.B。稳定来源 ID：`arxiv:quant-ph/0409084`。依论文给定的三个码逐项比较两个坐标复合方向，并单独报告原文写出的九位表达式。

- **物理模型**：独立同分布的对角信道的 Bloch 分量 `(x,z)`。`g_n(p)` 是 n 次独立 Bernoulli(p) 中多数错误概率；奇数取严格多数尾，偶数平票以一半权重计入。必须转换为 Bloch 轴映射 `f_n(t)=1−2g_n((1−t)/2)`。位翻转块 `bf_a(x,z)=[x^a,f_a(z)]`，相位翻转块 `pf_b(x,z)=[f_b(x),z^b]`。
- **主要结果指标**：各一维轴上严格位于 `(0,1)` 的不动点。报告距阈值 `1e-6` 的左右起始值迭代后是否分别收敛至 0 与 1；左右检查是阈值有效性的必要条件。对角线 `x=z` 以两轴临界值中较大者判断编码性能。不得保存密集对角网格。
- **映射与基线**：对 `(a,b)=(3,3),(5,5),(3,5)` 分别计算右先左后 `pf_b∘bf_a=[f_b(x^a), f_a(z)^b]`，及逆序 `bf_a∘pf_b=[f_b(x)^a, f_a(z^b)]`。论文主要印数为 `[[25,1,5]]` `(x_c,z_c)=(0.916208,0.645611)`、`[[15,1,3]]` `(0.794438,0.850432)`，两轴绝对容差均为 `5e-7`，差值定义为计算值减印数。对 `(3,3)` 还单列原文明写的九位式 `[f_3(x)^3, f_3(z^3)]`；它与通常右先左后复合不同，不可合并或替代。
- **预算和选择规则**：无训练或抽样。使用 Python 3.11 标准库，对二项式有限和作确定性求值，以括根二分求阈值；阈值由映射本身和严格内根确定，不从印数择根。不给任意外推值，也不把诊断当作论文整篇通过。
- **原文、实现与复用检索**：项目书目 `catalog/papers.json` 与知识索引 `catalog/knowledge.json` 使用稳定 ID `arxiv:quant-ph/0409084`，登记 v2 原文及页码；本地副本清单记 12 页和 SHA-256。已查现有 Fern 目录与作者代码状态，索引没有确认作者代码。`scripts/fern_css.py` 是本篇 VI.A.1 七位 CSS 复现，不适用于 V.B。`scripts/rahn.py` 的 `shor_p`、`shor_r` 是九位 Shor 码独立递推核，可用于九位式交叉核查；本任务的广义多数轴函数仍按 V.B 独立实现。

复跑（在本方向目录）：`python3 -B scripts/fern_generalized.py --output results/fern-generalized-20261217/metrics.json`；脚本在 metrics 同目录生成 `comparison.csv`。测试：`python3 -B -m unittest tests.test_fern_generalized`。
另作事后诊断，用有理数检查印数、加半个末位及加一个末位处的多项式残差符号。截断相容性不参与主判定。
