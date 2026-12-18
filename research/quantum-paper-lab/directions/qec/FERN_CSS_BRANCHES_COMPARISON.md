# Fern §VII 七位 CSS 码的综合征逻辑操作

按[原文第 11 页](https://arxiv.org/pdf/quant-ph/0409084v2#page=11)的定义计算 64 个恢复项，再与独立构造的测量分支比较。七个角度的 448 个未归一化逻辑操作全部符合，最大系数误差 4.44×10⁻¹⁶，求和与原文整信道递推的最大差也为 4.44×10⁻¹⁶。只覆盖七位码与物理 X 旋转这一族。

[固定协议](results/fern-css-branches-20261218/protocol.md) · [完整分支输出](results/fern-css-branches-20261218/metrics.json) · [紧凑分支表](results/fern-css-branches-20261218/comparison.csv)

## 原文目标与复用范围

目标版本为 Fern、Kempe、Simić、Sastry，*Generalized Performance of Concatenated Quantum Codes: A Dynamical Systems Approach*，arXiv:quant-ph/0409084v2（2006-03-15），第 9 页 VI.A.1 的七位 CSS 码、第 11 页恢复函数及 §VII：[原文第 11 页](https://arxiv.org/pdf/quant-ph/0409084v2#page=11)，知识索引稳定 ID `arxiv:quant-ph/0409084`。目标关系为 (G^{R_i}=E^tT^{R_i}NE)，其中 (T^sigma) 对角元按原文记为 η(σ,σ′)/(2^{n-k})；原文还给出 (p_\beta=2\sum_\sigma G^R(\beta)_{I\sigma}\rho_\sigma)。作者代码检索沿用项目既有记录，未确认同版实现。

复用 [FERN_CSS_ROTATION_COMPARISON.md](FERN_CSS_ROTATION_COMPARISON.md) 的 (U=\exp(i\theta X/2)) 物理噪声和 Steane 码约定，但旧代码只给递推 PTM 与稳定子展开，未生成测量分支。本次脚本实际枚举 (2^7) 个 X 错误掩码，按三个独立 syndrome bit 分组并应用最小重量 X 恢复，直接得到 (K_s=a_sI+b_sX)。对角度 (0,0.3835719,0.3835720,0.3835721,\pi/4) 计算；另加 0.383571771271±10⁻⁷ rad，以跨越临界点。比较容差为迹保持与概率输入依赖 (2\times10^{-12})，没有训练、采样或挑选。

## 分支结果

在原文印出的角度 0.383572 rad，四种输入态（逻辑 (Z\pm,X+,Y+)）所得每支概率如下。七个非零综合征对称等价。

| syndrome | (a_s) | (b_s) | 各输入概率 |
| --- | ---: | ---: | ---: |
| 000 | 0.8872467507284866 | (-0.0450291666456974i) | 0.789234422527063 |
| 其余 7 支 | (0.145583285751720i) | −0.0944186163855024 | 0.030109368210420 |

分支概率最大输入态差为 (1.11\times10^{-16})，八支概率和相对 1 的最大误差为 (6.66\times10^{-16})；分支求和作用于四种态的迹保持误差最大为 (8.88\times10^{-16})。各分支是迹非增的操作，求和后的总信道保持迹。此处 a 与 b 的相对相位也使每个 K†K 都是单位阵的标量倍数。

## 逐项对照

原文的 η 是 Pauli 对易符号。复用 [编码展开](scripts/fern_css_rotation.py)的每列 64 个带符号 Pauli 字，去掉原实现中已对所有恢复求和的权重。对每个恢复 R 单独乘 η(R,w)/64，计算 Eᵀ Tᴿ N E。与测量分支在 I、X、Y、Z 四个基上的作用逐项比较，容差 2×10⁻¹²。每个角度的 56 个含 Z 恢复分量的分支均为零，其余 8 项与 Kraus 构造相符，包括角度零时的退化情况。完整矩阵和差值见逐项 JSON。

印数 0.383572 两侧各移 10⁻⁷ 弧度，递推 120 层后到单位信道的最大元素距离均为 1。改在[高精度临界角](FERN_CSS_ROTATION_COMPARISON.md) 0.383571771271 两侧取同样偏移，距离分别为 0 和 1。印数精度不足以指定夹住临界点的两个输入。未以此推断其他噪声族、任意恢复或全篇都符合。

## 复跑与输入文件

从 `research/quantum-paper-lab/directions/qec/` 运行：

```sh
python3 -B scripts/fern_css_branches.py --output results/fern-css-branches-20261218/metrics.json
python3 -B -m unittest discover -s tests -p test_fern_css_branches.py
```

运行依赖 Python 标准库及 scripts/fern_css_rotation.py。结果 JSON 保存 448 个恢复项，CSV 单列 56 个候选 X 分支。
