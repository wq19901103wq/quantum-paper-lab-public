# Fern 七比特 CSS 码的物理 X 旋转信道

**七比特码在物理 X 旋转下的临界角符合原文。** 限定在这个信道族，完整的逻辑 Pauli 传递矩阵与独立稳定子展开相符。此前只比较过两分量数学边界。对角轴临界值仍有末位偏差，当时列为部分复现。见[本轮临界值与整篇判定](FERN_THRESHOLDS_COMPARISON.md)。

[协议](results/fern-css-rotation-20261218/protocol.md) · [完整逐级矩阵与指标](results/fern-css-rotation-20261218/metrics.json) · [逐级 CSV](results/fern-css-rotation-20261218/comparison.csv)

## 来源与先前实现

目标版本为 Fern、Kempe、Simić、Sastry，*Generalized Performance of Concatenated Quantum Codes: A Dynamical Systems Approach*，arXiv:quant-ph/0409084v2（2006-03-15），第 10 页 VI.A.1 与式 (22)：[原文页](https://arxiv.org/pdf/quant-ph/0409084v2#page=10)。知识索引稳定 ID 为 `arxiv:quant-ph/0409084`。检索到的本地作者代码记录沿用 [FERN_CSS_COMPARISON.md](FERN_CSS_COMPARISON.md)：未确认同版作者程序。可复用材料包括 [FERN_CSS](FERN_CSS_COMPARISON.md) 的二分量阈值背景、[FERN_PHYSICAL_ROW](FERN_PHYSICAL_ROW_COMPARISON.md) 的四分量行映射及稳定子展开、[FERN_DISTANCE](FERN_DISTANCE_COMPARISON.md) 的恢复/码距约定和 [FERN_DISK](FERN_DISK_COMPARISON.md) 的迭代边界分析。本次将旋转的完整 PTM 四行分别推进；已有资料不曾给出该旋转的完整矩阵结论。

## 指标和数值

| 主指标 | 原文 | 本次数值 | 本次减原文 | 容差与状态 |
| --- | ---: | ---: | ---: | --- |
| 临界角 \(\theta_c\)（rad） | 0.383572，第 10 页 VI.A.1 末段 | 0.3835717712712671 | −2.2873×10⁻⁷ | ±5×10⁻⁷ 内；有限深度条件结果 |

旋转矩阵采用 Pauli 顺序 \((I,X,Y,Z)\)，线性部分包含 Y–Z 平面旋转；平移列单独为零。每一级均保存完整矩阵，并逐级单列非对角线性项与平移，未将旋转误认为恒等信道或将 1D 行界当作全信道。120 级终点在本实现的判据下恰为单位矩阵。收敛分类容差固定为最大元素差 \(10^{-12}\)，边界二分 60 次。该有限深度算法不能证明无限层极限。

## 从恢复算符核对逻辑 Y 行

基顺序为 I、X、Y、Z。固定 I、X，在 YZ 子块写成 `[[c,s],[-s,c]]`。初值为 cos θ、sin θ，后续允许 c²+s² 小于 1。记 G(u,v)=u³(7−3u⁴−21v⁴)/4，修正后的更新为 c′=G(c,s)、s′=−G(s,c)。

这里的 CSS 恢复对 X 和 Z 分别选无错或七种单错。对二进制标签 x,z，恢复符号的平均权重是 (1−|x|/4)(1−|z|/4)。逻辑 Z 的陪集中，带非零 X 稳定子的项因重量 4 消失，剩七个重量 3 和一个重量 7 的支撑，权重分别为 1/4 和 −3/4。它们在 ZZ 元上贡献 7c³/4 和 −3(c⁷+7c³s⁴)/4，ZY 元交换 c 与 s。该族的物理噪声只含 I 和 X 的线性组合，逐综合征恢复后逻辑算符也只含 I、X，所以 YY=ZZ、YZ=−ZY。这一闭合关系不推广到任意噪声。

初版沿用 X 输出行的符号计算 Y 行，忽略了逻辑 Y=iXZ=−Y⊗⁷ 的相位。零角输入一次编码后 YY 变成 −1，两次却回到 1。只查第 120 级会漏掉错误。在原文角度上首层误差约 1.74227。现用七位码的全部稳定子展开作独立对照，八个角度各算三次单层更新，最大逐元素差为 3.33×10⁻¹⁶。测试还覆盖圆盘内部四个非酉输入。

## 与理想基变换分开核对

按式 (22) 在旋转前后各施加反向半角酉变换，理想结果为恒等。八个角度在合成后与再编码一次后相对恒等的最大误差为 1.11×10⁻¹⁶。这组对照允许理想变换，未用于正文临界角计算。

固定物理基时，第 80、119、120、121、240 级得到相同的双精度边界。角度向下偏移 10⁻⁸ rad 时收敛到恒等，向上偏移同样大小时收敛到 diag(1,1,0,0)。[对角轴](FERN_CSS_COMPARISON.md)的临界值 0.870807521334 相对原文 0.870807 高 5.21×10⁻⁷，仍超出 5×10⁻⁷ 的容差。

## 复跑

从 `research/quantum-paper-lab/directions/qec/` 运行：

```sh
python3 -B scripts/fern_css_rotation.py --output results/fern-css-rotation-20261218/metrics.json
python3 -B -m unittest discover -s tests -p test_fern_css_rotation.py
```

CSV 使用 LF 行尾，由脚本与 JSON 一起生成。
