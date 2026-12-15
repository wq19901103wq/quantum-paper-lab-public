# gross 码：重新选择环面生成元仍不能对齐标签

允许 Z12×Z6 的全部 **384 个自同构**后，仍不存在可逆逻辑换基同时交织两种平移并将 `010010000011` 带到 `010101000000`。这排除的是指定平移群的正规化换基，不说明论文标签错误。

来源沿目录 `catalog/knowledge.json` 的 `arxiv:2611.18504`、`lahiri-gross-basis-comparison`、`lahiri-commutant-comparison` 定位。原目标是 [Lahiri–Marquardt 2611.18504v2 表 I，第6页](https://arxiv.org/pdf/2611.18504v2#page=6)，原始30位翻转来自[第21页程序](https://arxiv.org/pdf/2611.18504v2#page=21)。逻辑基来自 [Bravyi 等 2308.07915v2 式(16)、表7](https://arxiv.org/pdf/2308.07915v2)。原文缓存 `references/ai-quantum/fulltext/2611.18504v2.pdf` 的目录指纹为 `34962208931a2ebbb19dffdf721f6fa481af91072aebebbbb192ab97fbead417`，本次离线沿用已有读取记录，未重新提取PDF。公开实现检索沿用 [SEARCH](LAHIRI_SEARCH_COMPARISON.md)、[GROSS_BASIS](LAHIRI_GROSS_BASIS_COMPARISON.md)、[COMMUTANT](LAHIRI_COMMUTANT_COMPARISON.md)：没有作者有序逻辑算符，通用CSS实现不能确定标签约定。

## 模型与判据

[预先固定协议](results/lahiri-normalizer-20261216/protocol.md)采用原 [[144,12,12]] CSS 码与固定 Bravyi 基，编号 q=72b+6i+j，最低位印在字符串最左边；不改变门、翻转、原点或标签顺序。本次只重算原翻转的逻辑陪集，原门序仍保留在依赖文件中，没有重新执行线路搜索或故障统计。所有运算精确，无训练、随机性或拟合；表中该行没有同条件竞争基线，标准逻辑基是本地固定参照。

枚举 α(x)=(a,b)、α(y)=(c,d)，共5184对。因 y 的阶整除6，需 c 为偶数，2592对定义群同态；逐对计算72个群元素的像，恰有384对为双射。脚本按照字典序枚举，保存参数摘要，不按标签筛选生成元。

设 T_g 是原逻辑平移表示，s 是原串，t 是表I目标。要求

```text
M s = t;   M T_x = T_(a,b) M;   M T_y = T_(c,d) M;   rank(M)=12.
```

对任意 g 有 M T_g s=T_α(g)t。由于 α 双射且 M 可逆，M 必将 span{T_g s} 同构到 span{T_g t}。实际72列轨道矩阵的 GF(2) 秩分别为 **6、4**，每个自同构都重新计算后仍为6、4，矛盾。即便允许 α 方向取逆，也因已穷举全部自同构而结论不变。指标文件保存两个12×12平移矩阵及两组72个轨道列的整数掩码，可直接重算秩。所有72种物理平移保持 X/Z 检查集合，提取的逻辑平移与矩阵幂逐一一致；检查秩各66，逻辑辛对偶和原翻转零综合征成立。

这里沿用旧循环子模维数判据，推广到群自同构，而没有将旧三项 y 湮灭子直接套用到重新选择的生成元上。维数不同已足以否定可逆性，不需要枚举每个仿射空间的奇异解；不声称线性方程本身不相容。若维数相同，代码明确中止要求继续求解，不能据此认定可行。

## 对照与限制

| 指标 | 原文 | 本次 | 差值 |
|---|---|---|---|
| 原顺序逻辑标签 | 010101000000（v2表I） | 010010000011 | 汉明距离5，容差0，未达到 |
| 循环子模维数（本地诊断） | 无 | 原串6，目标4 | 目标减原串−2 |
| 可逆正规化换基（本地扩展） | 无此要求 | 0/384种生成元选择可行 | 不适用 |

物理约束是同一双块环面的平移群；群生成元重选不自动等同于一个保持检查多项式的物理坐标置换。本次甚至允许全部群自同构在逻辑层参与交织，仍然无解，故再加物理置换约束也不能得到解。并未把改变翻转、替换码或任意共轭后的新表示列入范围。整组CSS读出换基为 Z′=MZ、X′=M⁻ᵀX；无约束五步CNOT仍能得到目标，但不正规化这个平移群。不能以它宣告原文标签完成。

原文直接目标仍缺作者的十二对有序逻辑算符或足够确定其读出约定的代码；本次没有重新完成表I的电路搜索、资源及故障主指标。失败结果保持 `paper_reproduced=false`。可迁移经验：遇到生成元可重选的交织问题，先比较整个群轨道生成子模的维数；它对生成元重命名不变，而单个生成元的湮灭子通常需要随同变换。

## 复跑与依赖

在 `research/quantum-paper-lab/directions/qec/` 用 Python 3.11 标准库：

```sh
python3 -B scripts/lahiri_normalizer.py --output results/lahiri-normalizer-20261216/metrics.json
python3 -B -m unittest discover -s tests -p 'test_lahiri_normalizer.py'
python3 -B -m unittest discover -s tests -p 'test_lahiri*.py'
```

入口依赖恰为 `scripts/lahiri_commutant.py` → `scripts/lahiri_gross_basis.py` → `scripts/lahiri_gross.py`。最后一个只用 AST 读取原 FLIP 常量，不导入其第三方库；不依赖旧 metrics.json，也未安装软件。输入指纹见 [metrics.json](results/lahiri-normalizer-20261216/metrics.json)，命令和环境见 [run.json](results/lahiri-normalizer-20261216/run.json)。测试覆盖独立群枚举、逐生成元重算轨道、旧CNOT对照、命令行重跑和CSV的LF换行。Python 3.11 下，本篇 49 项测试全部通过，包含新增的 5 项。运行全组测试还需要项目的科学计算环境。
