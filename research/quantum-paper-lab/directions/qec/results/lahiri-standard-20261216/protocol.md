# 规范 CSS 标准形逻辑基协议

运行前固定（2026-12-16）。对象为 Lahiri 与 Marquardt [arXiv:2611.18504v2 表 I 第6页](https://arxiv.org/pdf/2611.18504v2#page=6) 的 gross [[144,12,12]] 标签 `010101000000` 与[第21页](https://arxiv.org/pdf/2611.18504v2#page=21) 30 位翻转。复用仓内 `lahiri_gross_basis.py`、`lahiri_logical.py`、`lahiri_rowspace.py`、`lahiri_incidence.py` 及标准库；不导入 Stim。

模型：固定原物理坐标 `q=72k+6i+j`，X、Z 校验各秩 66，商维数 12。独立实现公开 qLDPC `common.py` 的 `CSSCode.get_standard_form_data_xz`、`get_logical_ops` 非子系统算法；上游 <https://github.com/qLDPCOrg/qLDPC/blob/b1c8df6f043fa77b31385352ea32f8373876db8c/src/qldpc/codes/common.py>，源码 SHA256 `791ee4393f797d6659290d9bd505444e176c01b572b585e122edd41d53b5c108`。作者未披露使用该库，不视作作者原基。

规则：X 检查先 GF(2) RREF，保持次序把主元列移至末端并同步置换 Z；Z 再做 RREF，保持次序把主元列移至末端，列序为 L、X、Z。逻辑 X、Z 在 L 区放单位阵；逻辑 X 在 Z 区取 Z 检查 L 块对应列，逻辑 Z 在 X 区取 X 检查 L 块对应列，最后逆置换回原物理列。逻辑行序只由 L 列决定，不读目标、不重排逻辑位、不做目标选择基；交换 CSS 次序（先 Z 后 X）仅列为诊断。

基线：论文目标 `010101000000` 为主对照；Bravyi [2308.07915v2 式(16)、表7](https://arxiv.org/pdf/2308.07915v2) 十二对逻辑基（未加撇六位在前）为独立参照；`lahiri_logical.py` 的 16 预设规范与 `lahiri_incidence.py` 的 144 个行集合自同构作同基及商作用核对。144 置换下的命中与最小距离为本地扩展，非原条件达标。

指标与容差：主读数为 12 位逻辑串，逐位给与论文目标的异或串、不同位置、汉明距离，并与 Bravyi 串比较；位串、布尔与整数均零容差、精确 GF(2)，无随机误差。核验与检查对易、辛对偶、与 Bravyi 及 16 规范是否同有序商基（逐行稳定子陪集及换基矩阵）；逐个核验 144 个自同构的 X/Z 商作用、可逆、逆转置、陪集复原及原翻转物理读数与商预测一致，汇总直方图、命中数与最小距离。整数逻辑基按原物理列输出以直接核对上游。

预算与选取：确定性单次计算，固定检查、翻转、16 候选与全部 144 自同构；无训练、抽样、模型调用、早停或扫描。全部固定输出按序报告，不择优；主结果为原 CSS 次序，交换次序仅诊断，不提高复现等级。

复跑（`directions/qec`）：
```sh
python3 -B scripts/lahiri_standard.py --output "$TMPDIR/lahiri-standard/metrics.json"
python3 -B -m unittest discover -s tests -p test_lahiri_standard.py
```
输出 `metrics.json` 与同目录 `comparison.csv`，确定性 UTF-8、LF，无耗时与私人路径。
