# Lahiri gross 码的规范标准形逻辑基诊断

按公开 qLDPC `CSSCode.get_standard_form_data_xz`、`get_logical_ops` 的非子系统算法独立实现后，原 CSS 次序的标准形逻辑基把原 30 位翻转读为 `110001110001`，与 [Lahiri 2611.18504v2 表 I 第6页](https://arxiv.org/pdf/2611.18504v2#page=6) 的 `010101000000` 相差 **5 位**。该基与 Bravyi 基及 16 个既有规范均不同基；交换 CSS 次序的诊断读数为 `100011110101`。作者未披露采用 qLDPC，不能把此基视作作者原基，也不据此断言论文标签有误。

## 固定条件与来源

目标串来自论文表 I，翻转取[第21页](https://arxiv.org/pdf/2611.18504v2#page=21) 30 位支撑；独立参照为 [Bravyi 2308.07915v2 式(16)、表7](https://arxiv.org/pdf/2308.07915v2) 未加撇六位在前的十二对逻辑基。上游算法参照 [qLDPC common.py](https://github.com/qLDPCOrg/qLDPC/blob/b1c8df6f043fa77b31385352ea32f8373876db8c/src/qldpc/codes/common.py)，源码 SHA256 `791ee4393f797d6659290d9bd505444e176c01b572b585e122edd41d53b5c108`。全部为精确 GF(2) 与整数运算，零容差、无随机和择优。

方法遵照[运行前协议](results/lahiri-standard-20261216/protocol.md)：X 检查 RREF 后保持次序移主元列至末端并同步置换 Z；Z 再 RREF 并移主元列至末端得 L、X、Z；两逻辑类型在 L 区放单位阵，分别用 Z/X 检查的 L 块补值，再逆置换回原物理列。逻辑行序只由 L 列决定，不读取目标。整数逻辑基、列置换和完整核对数据见 [metrics.json](results/lahiri-standard-20261216/metrics.json)，可直接与上游逐行核对。

## 结果对照

| 指标 | 原文/参照 | 本次 | 差值 |
|---|---|---|---|
| 原 CSS 次序主读数 vs 论文表 I | `010101000000` | `110001110001` | 5 位（XOR `100100110001`，位置 0,3,6,7,11） |
| 主读数 vs Bravyi 基 | `010010000011` | `110001110001` | 6 位（XOR `100011110010`） |
| Bravyi 基 vs 论文表 I | `010101000000` | `010010000011` | 5 位 |
| 交换 CSS 次序诊断 vs 论文表 I | `010101000000` | `100011110101` | 8 位（本地诊断） |
| 144 个自同构下目标命中 / 最小距离（本地扩展） | 命中判据 ≥1 / 距离 0 | 0 次 / 3 位 | −1 次 / +3 位 |

主基、交换次序基均与 Bravyi 不同有序商基（逐行稳定子陪集 0/12 相同，换基矩阵非单位阵），与 16 个 `lahiri_logical.py` 规范也都不同基；由 Bravyi 换基矩阵预测的读数与物理读数一致。主基和交换基均满足检查对易、辛对偶；全部 144 个现有行集合自同构逐个通过 X/Z 逻辑商作用、可逆、逆转置、陪集复原及翻转读数与商预测一致，产生 36 种读数（各 4 次）。

## 与公开库逐位对照

按题名和论文编号检索没有找到作者完整逻辑基，转查生成逻辑算符的函数。GitHub 对应提交中 common.py 的 SHA-256 与 PyPI 的 qldpc 0.5.0 相同。另在 Python 3.12 环境直接运行该版本的 CSSCode.get_logical_ops，X 和 Z 各 12×144 个元素均与本地标准形程序相同，读数也是 `110001110001`。[核对程序](scripts/check_lahiri_qldpc.py)在安装 qldpc==0.5.0 后用 `python3.12 -B scripts/check_lahiri_qldpc.py` 运行。两边一致排除了本地转写差异，仍缺作者的逻辑基顺序。

## 局限

作者未公开其有序逻辑算符或使用 qLDPC 的记录，标准形基只能作为独立候选，不能代替作者原基；144 个自同构下的匹配统计属本地扩展，不是原条件达标。本次不重算线路资源、故障容限或逻辑门，不提高既有复现等级。

程序 [lahiri_standard.py](scripts/lahiri_standard.py) · 测试 [test_lahiri_standard.py](tests/test_lahiri_standard.py)。运行于 `directions/qec`，仅 Python 3.11 标准库，依赖 `lahiri_gross_basis.py`、`lahiri_logical.py`、`lahiri_rowspace.py`、`lahiri_incidence.py`、`lahiri_automorphisms.py`，不导入 Stim；5 项测试通过，输出确定性 UTF-8/LF：

```sh
python3 -B scripts/lahiri_standard.py --output replay/lahiri-standard/metrics.json
python3 -B -m unittest discover -s tests -p test_lahiri_standard.py
```

[正式 metrics.json](results/lahiri-standard-20261216/metrics.json) · [comparison.csv](results/lahiri-standard-20261216/comparison.csv) · [run.json](results/lahiri-standard-20261216/run.json) · [protocol.md](results/lahiri-standard-20261216/protocol.md)
