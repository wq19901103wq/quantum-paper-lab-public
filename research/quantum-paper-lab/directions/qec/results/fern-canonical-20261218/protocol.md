# Fern 非幺正仿射信道规范形：预先固定的计算约定

## 原文、目标与判据

目标为 Fern、Kempe、Simić 与 Sastry，*Generalized Performance of Concatenated Quantum Codes: A Dynamical Systems Approach*，arXiv:quant-ph/0409084v2（2006-03-15），第 10 页式 (22)、命题 6.3，並用定理 5.9 的七位 Steane 纠错映射解释逐层结果。固定来源 ID `arxiv:quant-ph/0409084`；本地索引记录 PDF 为 12 页、SHA-256 `9119765ac810815f76be536b0ab3cfd20a2a3f9a315c376466c124522af65817`。原文链接：https://arxiv.org/pdf/quant-ph/0409084v2 。

原文映射作结构参照为 `[a,b]→[g(a,b),g(b,a)]`，`g(a,b)=a³(7−3a⁴−21b⁴)/4`；原文印出的轴值 `xc≈0.870807`、单位圆交点 `bc≈0.927334`。这些是原文二分量结论，不是下述非幺正通道的逐点数值预测。原文第 10 页没有为本文所选的振幅阻尼信道列数值表，故不把离散通道输出冒充论文印数；主检验是完整 PTM 逐层值、平移/线性部分次序，以及其规范轴是否符合两个优轴支配的定性预期。最大元素数值比较门槛固定为 `1e-12`，SVD 重构容差 `1e-12`。

## 模型与对照

每个物理比特使用合法振幅阻尼 Kraus 算符 `K0=diag(1,sqrt(1−γ))`、`K1=sqrt(γ)|0><1|`，随后施加已知 X 旋转；取 `γ={0.08,0.18,0.32,0.48}`、角度 `0.31 rad`，一组固定跨越其收敛变化的点，不按输出挑选。通道按 Pauli 基 `(I,X,Y,Z)` 由 Kraus 直接生成 PTM。平移是第一列 `(M_XI,M_YI,M_ZI)`；线性部分是右下 3×3 块，按此顺序分别记录，不将平移塞入对角量。

规范化用线性块的带符号 SVD `O_L D O_R^T`；输出轴框架与输入轴框架独立，保持负定向符号在对角项。平移另乘输出框架，不并入奇异值。实际纠错轨迹仍从原始、含旋转和平移的完整 PTM 开始，以完整七位 CSS 稳定子展开 `encoded_first_layer` 每层推进 120 层；SVD 只用于检查规范形，不能替代通道递推。原文二分量图与本地固定参照是无平移轴映射，原文结果见 `FERN_CSS_COMPARISON.md`；本地扩展为所列仿射信道。基线为保持迹的 Kraus 构造、恒等 PTM 和首层稳定子展开自洽性，不进行训练、抽样或优化。

## 预算、选择及依赖

确定性计算，4 个预登记参数点、每点 121 个层级记录，无训练/随机预算或结果选取。脚本只用 Python 标准库，实际依赖 `scripts/fern_css.py` 不使用；复用 `scripts/fern_css_rotation.py` 的 `EXPANSIONS` 与 `encoded_first_layer`。运行需从 `research/quantum-paper-lab/directions/qec/` 执行：

```sh
python3 -B scripts/fern_canonical.py --output results/fern-canonical-20261218/metrics.json
python3 -B -m unittest discover -s tests -p test_fern_canonical.py
```

脚本另写同目录 LF 行尾 `comparison.csv`。作者同版代码检索沿用本地来源记录，未确认可复用作者程序。仅离线。
