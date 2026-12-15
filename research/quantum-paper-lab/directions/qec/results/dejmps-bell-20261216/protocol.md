# 任意 Bell 对角初态的十轮提纯倍率：事前约定

## 原文定位与范围

- Deutsch、Ekert、Jozsa、Macchiavello、Popescu、Sanpera，*Quantum Privacy Amplification and the Security of Quantum Cryptography over Noisy Channels*，[PRL 77, 2818 (1996)](https://doi.org/10.1103/PhysRevLett.77.2818)，[arXiv:quant-ph/9604039v1](https://arxiv.org/pdf/quant-ph/9604039v1) 第 8 页式 (7)、(10)，第 9 页正文“接近 0.5 时约千倍”，[图 2 第 13 页](https://arxiv.org/pdf/quant-ph/9604039v1#page=13)。图 2 纵轴以 $2^{-10}$ 为单位，为十轮接受率乘积。
- Bennett 等，[*Purification of Noisy Entanglement and Faithful Teleportation via Noisy Channels*](https://arxiv.org/pdf/quant-ph/9511027v2)，A1–A3；按[勘误](https://doi.org/10.1103/PhysRevLett.78.2031)每轮恢复 Werner 态，任意输入先做双边随机旋转的精确平均（twirl）。
- 沿用本库 [DEJMPS 原图复现](../../DEJMPS_COMPARISON.md)、[停止条件对照](../../DEJMPS_STOPPING_COMPARISON.md)、[单位与边界](../../DEJMPS_UNITS_COMPARISON.md)及原始读数 `results/dejmps-20261214/figure2.csv`；未确认作者代码，离线沿用既有检索记录。不查新资料、不安装、不联网。

## 固定模型

Bell 基依次为 $\Phi^+,\Psi^-,\Psi^+,\Phi^-$。初态概率 $(A,B,C,D)$ 满足 $A\ge 1/2$、$B,C,D\ge0$、$A+B+C+D=1$；旧 Werner 直线只是 $B=C=D=(1-A)/3$。无噪声、无有限样本、无变块或繁殖，不训练。

每轮 DEJMPS 取两份独立当前平均态。记接受率 $N=(A+B)^2+(C+D)^2$，状态更新为

$$(A',B',C',D')=(A^2+B^2,\;2CD,\;C^2+D^2,\;2AB)/N.$$

单轮实际每输入对留存率为 $N/2$，固定十轮 $Y_D=\prod_{j=1}^{10} N_j/2$。

Bennett 对照先将任意初态 twirl 成目标保真度 $F_0=A$ 的 Werner 态；每轮记 $r=(1-F)/3$，接受率 $p_B=(F+r)^2+4r^2$，成功后 $F'=(F^2+r^2)/p_B$ 并再次 twirl。固定十轮 $Y_B=\prod_{j=1}^{10}p_{B,j}/2$。

## 对照、主指标与判据

- 主指标为同单位实际留存倍率 $R=Y_D/Y_B$，两方均固定十轮。$2^{-10}$ 在比值中抵消；不把图 2 纵坐标直接除以 $Y_B$。正文“约千倍”只作 $1000$ 的参考中心；不据此更换停止规则或挑选初值。
- 严格全域界使用前两轮联立：对任意 $A\ge1/2$，$N_1N_2\le f(A)=A^2+(1-A)^2$，其后各轮 $N_j\le1$；Bennett 保真度单调不减且 $F\ge A$，故每轮 $p_{B,j}\ge p_B(A)=(8A^2-4A+5)/9$。于是 $R\le f(A)/p_B(A)^{10}$，该界在 $A=1/2$ 取最大值 $(1/2)(9/5)^{10}$，向上取六位小数报告。单轮粗界 $(9/5)^{10}$ 同时列出作比较。
- 图 2 核对保持旧判据：只用 Werner 初值的 11 个原图点，允许绝对差 $1/147$，另与归档门仿真最大差须小于 $10^{-12}$。改用非 Werner 初态的结果单列为网格扩展，不当作原图复现。

## 网格、预算、容差与选择规则

- $A$ 网格为 $0.5,0.505,\ldots,1$ 共 101 点；每个 $A$ 的误差单纯形用分辨度 $m=33$ 的等距三角网格（含边界），共 60,095 点。保留全部点，不按结果删点；分别统计内部、边界和非 Werner 极值。
- 边界另在同样 101 个 $A$ 上扫描三条边，每边 201 个等距点（60,903 点）；再对扫描发现的 $C/D$ 单分量边做固定 100 次黄金分割细化，报告精化极值。细化和网格只说明数值位置，不替代全域界。
- 固定十轮，所有点均算完，无早停、随机、训练或择优。浮点使用 Python 标准库 binary64；严格界用整数有理式向上取整。所有输入、容差和网格在运行前固定；图 2 容差保持 $1/147$ 不变。

## 交付与限制

`metrics.json` 只存全域上界、网格范围、极值与结论，`comparison.csv` 只存图 2 的 11 个原图点，`run.json` 存命令与环境。理想模型不覆盖有限输入池、噪声、硬件或窃听；全域界不给出真正最大值，原文“约千倍”的精确比较条件仍未确定。
