# 任意 Bell 对角初态能否让十轮提纯达到约千倍？

不能。对满足 $A\ge1/2$ 的任意 Bell 对角初态 $(A,B,C,D)$，两方固定十轮时 DEJMPS 与按勘误 twirl 的 Bennett 双对法留存倍率有严格全域上界 **178.523362**，远低于 1000。单轮粗界是 357.046723；联立前两轮并利用 $A=1/2$ 端点把它收紧一半。数值网格最大 10.475463，$C/D$ 单分量边界细化最大 10.488737，都在上界内。图 2 的 11 个 Werner 原图点仍按原 1/147 容差通过；非 Werner 网格只是本地扩展，不改原图初态。

## 来源、模型与已有工作

- Deutsch、Ekert、Jozsa、Macchiavello、Popescu、Sanpera，[*Quantum Privacy Amplification and the Security of Quantum Cryptography over Noisy Channels*](https://doi.org/10.1103/PhysRevLett.77.2818)，[arXiv:quant-ph/9604039v1](https://arxiv.org/pdf/quant-ph/9604039v1)：第 8 页式 (7)、(10)，第 9 页“接近 0.5 时约千倍”，[图 2 原页](https://arxiv.org/pdf/quant-ph/9604039v1#page=13)。图 2 纵轴单位为 $2^{-10}$，实际每输入对留存率还须乘 $2^{-10}$。
- Bennett 等，[*Purification of Noisy Entanglement and Faithful Teleportation via Noisy Channels*](https://arxiv.org/pdf/quant-ph/9511027v2)，A1–A3；按[勘误](https://doi.org/10.1103/PhysRevLett.78.2031)每轮做 Werner 平均，任意 Bell 对角输入先 twirl，目标保真度取 $A$。
- 沿用 [DEJMPS 原图复现](DEJMPS_COMPARISON.md)、[停止条件](DEJMPS_STOPPING_COMPARISON.md)、[单位口径](DEJMPS_UNITS_COMPARISON.md)、[边界走势](DEJMPS_BOUNDARY_COMPARISON.md)和原始读数 [figure2.csv](results/dejmps-20261214/figure2.csv)。作者代码仍未确认；本次只离线复用已取得的原文和原图点，不联网、不安装。

Bell 基为 $\Phi^+,\Psi^-,\Psi^+,\Phi^-$，初态概率 $(A,B,C,D)$ 满足 $A\ge1/2$ 且和为 1。DEJMPS 每轮接受率 $N=(A+B)^2+(C+D)^2$，更新

$$(A',B',C',D')=(A^2+B^2,\;2CD,\;C^2+D^2,\;2AB)/N.$$

固定十轮实际留存 $Y_D=\prod N_j/2$。Bennett 每轮 $r=(1-F)/3$、$p_B=(F+r)^2+4r^2$、$F'=(F^2+r^2)/p_B$，十轮留存 $Y_B=\prod p_{B,j}/2$。主指标为同单位 $R=Y_D/Y_B$；$2^{-10}$ 抵消，不混用图 2 纵坐标。

## 严格全域界：前两轮联立与端点

记首轮接受率 $S=N_1=(A+B)^2+(C+D)^2$，并令 $U=A^2+B^2+2CD$。首轮后 $A'+B'=U/S$、$C'+D'=1-U/S$，所以第二轮接受率 $N_2=(U^2+(S-U)^2)/S^2$，两轮乘积

$$N_1N_2=\frac{U^2+(S-U)^2}{S}.$$

对 $A\ge1/2$ 的整个单纯形：

1. $U\ge S/2$，因为 $A^2+B^2-S/2=\bigl((A-B)^2-(C+D)^2\bigr)/2\ge0$（$A\ge1/2$ 保证 $|A-B|\ge C+D$）。
2. $U\le f(A)=A^2+(1-A)^2$：令 $y=C+D$、$B=1-A-y$，则 $2CD\le y^2/2$，且 $U\le f(A)+y(3y/2-2(1-A))\le f(A)$（因 $0\le y\le1-A$）。
3. $S=(A+B)^2+(C+D)^2\ge f(A)$，故 $S/2\le U\le f(A)\le S$。因 $0\le S-U\le U$，两项的加权平均不超过 $U$，得到 $N_1N_2=S-2U(S-U)/S\le f(A)$。后八轮均有 $N_j\le1$，故十轮 DEJMPS 接受率乘积 $\le f(A)$。

Bennett 在 erratum twirl 后保持 Werner 态。令 $y=2F-1$，则 $y'=3y(2+y)/(5+2y+2y^2)\ge y$（等价于 $(1-y)(1+2y)\ge0$），故十轮内 $F\ge A\ge1/2$；接受率 $p_B=(5+2y+2y^2)/9$ 随 $y$ 增大，所以每轮 $p_{B,j}\ge p_B(A)$，且

$$R\le\frac{f(A)}{p_B(A)^{10}}=\frac{1+y^2}{2}\left(\frac{9}{5+2y+2y^2}\right)^{10},\qquad y=2A-1\in[0,1].$$

该式对 $y$ 的对数导数为 $(-20-30y-16y^2-36y^3)/[(1+y^2)(5+2y+2y^2)]<0$，单调下降，最大值在端点 $y=0$（即 $A=1/2$）。因此

$$R\le\frac12\left(\frac95\right)^{10}=178.5233613312\ldots\le 178.523362<1000.$$

单轮独立粗界 $\prod N_j\le1$、$\prod p_{B,j}\ge(5/9)^{10}$ 给出 $(9/5)^{10}=357.046723$；前两轮联立把它减半。这里没有用网格值代替证明。

## 数值结果与原图核对

| 对照项 | 论文/旧记录 | 本次 | 差值或含义 |
| --- | ---: | ---: | --- |
| 单轮粗界 $\to$ 两轮收紧的全域界 | 原文约千倍，条件未说明 | 357.046723 $\to$ 178.523362 | 收紧 178.523361；对 1000 上界仍差 −821.476638 |
| 任意 Bell 分配固定十轮网格最大 | 无对应原图 | 10.475463 | 在 $A=0.535,(0,0,0.465)$；网格极值不替代全域界 |
| 边界 $C/D$ 单分量细化最大 | 无对应原图 | 10.488737 | $A\approx0.536806663$；仍低于严格界 |
| 网格最小倍率 | 无对应原图 | 0.3486784401 | $A=0.5,(0,0,0.5)$ |
| 图 2 十一点最大读数差 | 原图 11 点 | 最大绝对差 0.003530443 | $A=0.70$：原图 0.285714，本次 0.282184；小于 $1/147=0.006802721$ |
| 图 2 与归档门仿真 | 旧仿真 11 点 | DEJMPS 最大差 $9.33\times10^{-15}$；Bennett 最大差 $7.77\times10^{-16}$ | 均小于原定 $10^{-12}$，未改判据 |

网格为 101 个 $A$（0.5 至 1，步长 0.005）乘分辨度 33 的误差单纯形，共 60,095 点，按实际概率分配计算，695 条为 Werner 态、59,400 条为非 Werner 态，10,495 条落在误差单纯形边界，49,600 条在内部。$A=1$ 时所有 595 种参数对应同一个纯态。去重后有 59,501 个态，其中 101 个 Werner 态；另扫三条边共 60,903 点并做固定 100 次黄金分割细化。所有点都保留；完整聚合见[指标](results/dejmps-bell-20261216/metrics.json)，图 2 逐点核对见[comparison.csv](results/dejmps-bell-20261216/comparison.csv)，事前约定见[protocol.md](results/dejmps-bell-20261216/protocol.md)。

## 复跑、依赖与可迁移经验

在 `research/quantum-paper-lab/directions/qec/` 用 Python 3.11+ 标准库运行，无第三方包、无随机数；唯一离线输入是既有 `results/dejmps-20261214/figure2.csv`。

```sh
python3 -B scripts/dejmps_bell.py --output results/dejmps-bell-20261216/metrics.json
python3 -B -m unittest discover -s tests -p 'test_dejmps_bell.py'
```

脚本同时写同目录 `comparison.csv`（LF）。5 项单元测试通过，运行环境与命令见 [run.json](results/dejmps-bell-20261216/run.json)。

可迁移经验：先用精确概率约束把两轮接受率化为 $N_1N_2$ 的二次式，分别卡住 $U$ 的下界和上界，再用尾轮 $\le1$ 得全域界；比逐轮独立相乘更紧。Bennett 对照必须按勘误先 twirl，并证明其保真度单调不减，才能把十轮分母压到同一端点。原图核对只使用 Werner 初值，任何非 Werner 网格或改初态结果单列为本地扩展；图 2 的 $2^{-10}$ 单位不能直接和实际留存率相除。

## 局限与原文直接目标还差什么

- 严格界只覆盖理想、独立 Bell 对、两方固定十轮、无噪声、无有限输入池/繁殖/硬件损失；178.523362 不是精确最大倍率。
- 正文“约千倍”的精确初始态、停止条件、单位或有限池口径仍未在原文给出，本次没有把它解释成某一个特定设置。本次新增结论是：即使在 $A\ge1/2$ 的任意 Bell 对角误差分配中，固定十轮也不可能达到约千倍；因此“改误差分配”不能补上这一正文比较缺口，整篇该处仍保持部分复现，不升级为全文复现。
- 原图 11 点和原容差保持不变；未把非 Werner 网格写成原图结果。
