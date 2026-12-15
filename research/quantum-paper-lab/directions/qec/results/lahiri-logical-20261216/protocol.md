# 固定协议：规范 CSS 逻辑基

运行前固定，2026-12-16。范围为 Lahiri 2611.18504v2 表 I 第6页的 `010101000000`、第21页30位 FLIP，与 Bravyi 2308.07915v2 式(16)、表7。沿用 LAHIRI_GROSS_BASIS_COMPARISON.md 及其引用的原文、作者代码检索记录，不新增网络搜索或声称取得作者未公布逻辑基。

模型：[[144,12,12]] CSS 二元校验矩阵，Hx、Hz 各秩66。固定原物理坐标及30位翻转。不运行旧物理平移、线路、故障搜索或训练。原文基线缺少作者完整逻辑算符，独立参照为 Bravyi 十二对逻辑基，未加撇六位在前。

预设16个候选，依次枚举：块顺序 L/R、R/L。块内坐标 i优先(6i+j)、j优先(12j+i，坐标遍历转置而非改变校验矩阵)。主元扫描从左、从右。对偶化保留X、保留Z。所有排序只由校验矩阵和候选定义确定，不读取目标或翻转。RREF 按指定列扫描，核基按自由列同序生成。以稳定子行空间起步，按核基顺序贪心补基。分别求 ker(Hz)/row(Hx)、ker(Hx)/row(Hz)。P=X Z^T。保留X时 Z'=P^{-T} Z，保留Z时 X'=P^{-1} X。禁止事后逻辑排序与目标驱动换基。

主指标：每候选完整12位读数、相对论文和Bravyi的异或串、不同位置及汉明距离，容差0。全部候选按预设顺序报告，无择优。补充：商空间维数12、对易与ZX对偶、两方向Bravyi换基矩阵可逆，且代表元差属于对应稳定子行空间。读数须由换基矩阵预测一致。整数GF(2)计算零容差，无统计误差。

预算：单次确定性枚举16候选，不训练、不抽样、不扩大候选集。即使命中也只能说明该预设规范成立，不能证明作者采用此基。不提高既有论文复现等级。标准库 Python3.11。依赖同目录 scripts/lahiri_gross_basis.py 和 scripts/lahiri_gross.py（FLIP由AST读取，禁止导入Stim脚本）。

复跑（qec目录）：
```sh
python3 -B scripts/lahiri_logical.py --output "replay/lahiri-logical/metrics.json"
python3 -B -m unittest discover -s tests -p test_lahiri_logical.py
```
