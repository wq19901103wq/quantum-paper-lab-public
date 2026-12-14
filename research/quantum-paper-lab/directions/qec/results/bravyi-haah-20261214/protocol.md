# Bravyi–Haah 蒸馏仿真约定 · 2026-12-14

按 [arXiv:1209.2426v1](https://arxiv.org/pdf/1209.2426v1) 第 V–VIII 节与附录 B 执行，主指标是表 I 的单个合格输出所需的平均输入数 C。使用[同版源包](https://arxiv.org/src/1209.2426v1)中 magic.tex 的表和 49 位矩阵、cost-delta.eps 的 56 个点。只把公开矩阵传给模拟器，表格和坐标仅在优化后对照。图 1、2 是电路示意。

- 输入为去相干后的独立魔态，Z 错率 0.01，Clifford 操作和测量理想。按式 (21) 取单个输出的条件错误率 q。按式 (22) 的大批量近似，每轮从不同上轮批次取输入，忽略产量波动，每轮成本因子为 n/(k Pₛ)。
- 依式 (24)–(25) 生成 k=2,4,…,40 的 20 个 G(k)，另用附录 B 的 49 进 1。检查所有行对和三元组，枚举行空间，用对偶重量分布求接受且特定输出出错的计数。对每一逻辑位核对式 (26)，距离 2、低错率首项 (3k+1)p²、成功率一次系数 −(3k+8) 都要求整数相符。附录 B 校对完整重量分布、距离 5、系数 1411，阈值 q=p 取内点，0.1366 允许 ±0.00005。另据引用 [24] 检查短码结论。
- 原文基线只含标签 15 和 5。前者沿用本目录 Bravyi–Kitaev 十五进一投影，后者按 [Meier、Eastin、Knill](https://arxiv.org/pdf/1204.4221v1) 图 3(b)、4(a) 的 5 比特电路计算十进二，枚举 2¹⁰ 个独立 Y 错误串。核对其第 4 页 a(p)、u(p)，按式 (3) 取 u/a。先跑一轮各类子程序和 δ=3、4，再完整搜索。
- 表 I 依次取 δ=3,…,30。分别穷举原文基线 62 个、含全部 23 种子程序的 6,728,903 个有序序列，轮数 1 至 5，可重复，允许中途暂时不降错。只要求末轮 q≤10⁻δ，从中取未舍入 C 最小者。无训练、随机抽样、预搜索或早停。逐行比最优序列，−log₁₀ q、C 和 C_MEK 各允许表中末位的半个单位。另记录 49 是否入选。若有偏差，保留原值并复算对应方案。
- 图 3 按 EPS 坐标直接比。横轴由 (0, 50.940)、(30, 206.107) 标定，纵轴由 C=1 的 111.847 和 C=1000 的 30.622 按 log₁₀ C 标定。坐标和刻度均保留千分位，横向允许 0.001，纵向考虑最高点外推允许 0.0015 个 EPS 单位。重叠点也按两条曲线分别记录。

2026-12-14 按题名、预印本号、作者姓氏组合检索 GitHub，并按 DOI [反查 DataCite](https://api.datacite.org/dois?query=relatedIdentifiers.relatedIdentifier%3A%2210.1103%2FPhysRevA.86.052329%22)。未确认作者程序。源包只含 TeX 和三幅 EPS。[QArena](https://github.com/qarena-ai/distill) 考查整批至少一个错误，[Lean 形式化](https://github.com/RoaminS/magic-state-distillation-lean4) 关注矩阵性质，[十五进一模拟器](https://github.com/LutherCarter/Magic-State-Distillation-and-Cultivation-Simulator) 的工厂成本另计表面码，未沿用三者。基线复用 scripts/bravyi_kitaev.py 的 fifteen_to_one 和 weight_sums。
