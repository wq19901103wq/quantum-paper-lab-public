# Fern 七比特 CSS 物理旋转信道：计算约定

## 目标与来源

唯一目标为 Fern、Kempe、Simić、Sastry，*Generalized Performance of Concatenated Quantum Codes: A Dynamical Systems Approach*，arXiv:quant-ph/0409084v2（2006-03-15），第 10 页 VI.A.1 末段的物理旋转信道；索引 ID `arxiv:quant-ph/0409084`。原文给出的单比特门为
\(U=\exp(i\theta X/2)\)，并报告按七位 CSS 对应编码、纠错、解码迭代后趋于恒等的临界角 \(\theta_c\approx0.383572\)。原文第 10 页式 (22)另用于理想前后旋转的对照。引用值来源为该版 PDF 第 10 页，链接：https://arxiv.org/pdf/quant-ph/0409084v2#page=10 。

## 模型、指标与比较

- 主模型：物理信道 \(\rho\mapsto U\rho U^\dagger\)，用 Pauli 基 \((I,X,Y,Z)\) 构造完整实 Pauli 传递矩阵（PTM），随后对七个物理比特作独立信道张量积，并按原始非规范形的七位 CSS 对应码实施编码、综合征恢复、解码。每一级对完整四行矩阵递推；不把只描述一行的递推当作整个信道。
- 主指标：边界角 \(\theta_c\)，以完整 PTM 到恒等矩阵的渐近收敛/不收敛分界定义。原文印数 0.383572 rad；预先固定绝对容差 \(5\times10^{-7}\) rad。原文未印更多位数，故差值对印数报告并注明舍入不确定性。
- 额外结构读数：每级矩阵非对角项（线性映射部分）及平移向量分开记录；特别检查逻辑 Y 输出行。它们用于定位映射差异，不替代主指标。
- 基线：恒等信道固定点；独立解析构造的物理 PTM 与按稳定子/Pauli 展开所得首层矩阵互相对照。式 (22)理想前后旋转仅作独立补充对照，不混入临界角。
- 预算与选取：确定性标准库计算，不训练、不抽样；角度用固定区间二分，迭代至误差判据或预设最大深度。边界分类固定为完整矩阵距单位矩阵的最大绝对元素差小于等于 \(10^{-12}\)；不因观察到的阈值修改容差。若数值精度/分类不能支撑该误差，明确保留区间或不确定性，不宣称达标。
- 范围：只复核该篇该段及式 (22)；不宣称整篇复现。沿用 `FERN_CSS_COMPARISON.md` 的临界搜索背景、`FERN_PHYSICAL_ROW_COMPARISON.md` 的七位 CSS 首层稳定子展开、`FERN_DISTANCE_COMPARISON.md` 的码结构线索与 `FERN_DISK_COMPARISON.md` 的边界分析；这些先前结果不是本次完整矩阵结果的替代品。

本地检索记录（沿用 `FERN_CSS_COMPARISON.md`）未确认同版作者程序。初次运行时独立展开与逻辑 Y 行不一致。保留原判据，修正物理 X 旋转信道族的 YZ 子块后增加零角固定点、奇偶层、圆盘内部输入和式 (22) 对照。主结果在 [0,π/4] 二分 60 次，每次 120 级，另以 80、119、121、240 级复核。

## 复跑

从 `research/quantum-paper-lab/directions/qec/` 执行：

```sh
python3 -B scripts/fern_css_rotation.py --output results/fern-css-rotation-20261218/metrics.json
python3 -B -m unittest discover -s tests -p test_fern_css_rotation.py
```
