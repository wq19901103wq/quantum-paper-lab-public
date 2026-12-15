# 图19 共同图10纵坐标校准偏差协议（实现前固定）

来源：Zhang 等，quant-ph/0207076v1（https://arxiv.org/pdf/quant-ph/0207076v1 ），
PRA 67, 033802（https://doi.org/10.1103/PhysRevA.67.033802 ），稳定 ID
`kimble-publication-bvfk2-97t92`。沿用 ZHANG_TELEPORT 的原文/作者实现检索（按题名、DOI、
arXiv 编号未确认专用代码）及 ZHANG_COUPLED、ZHANG_JOINT、ZHANG_INTERVALS 的模型、
四基线与坐标协议。只离线读 `results/zhang-pump-20261214/vertices.csv`，SHA-256 必须为
574b16c18784cfd0ef5325ece025e61a0d9f993134275256213a13a99800f3df。不重跑图8/10。

固定指标与容差：图19纵容差 `3*.24/176.62=0.00407654852225116` 不变。原四基线
Bob/Victor × 输入可见度 .972/.990、Optics 原样，要质量子态零泵浦，整数 mW 匹配。中心输入
逐点式(4)的 `calculated/delta/passed` 与原达标标准 `|delta|<=TOL` 保持，校准诊断不改
`passed`、不称为论文达标。原四基线及全部62行差值输出到 comparison.csv（UTF-8 LF）。

校准假设：图10纵坐标共同线性因子 `c=10^(δ/10)`，`|δ|<=0.05329922183 dB`，故
`c∈[10^(-ERR/10),10^(ERR/10)]`。方块/三角、压缩/反压缩双支全部乘同一个 c，不逐点独立取值。
只检验图19的12个非零点。零泵浦保持真空、不参与校准约束。

模型：`q=.988 xi²∈(0,.988]`，`C=.985²`，`D0=2+2/(.99²×.988)`。去损耗
`S=1+C(cVs0−1)/q`、`A=1+C(cVa0−1)/q` 须 `S,A>0,SA>=1`。同参数时
`F=2/D`、`D=D0+N(t,c)/q`，其中 `N(t,c)` 对 c 仿射：
`N(t,c)=α(t)+cβ(t)`，`α(t)=-C(a²+b²t²)`，
`β(t)=C[(Vs0+Va0)(a²+b²t²)/2+a b t(Vs0−Va0)]`。Bob 取 `xi5=1、a=.985、
b=√.99×.98、t=1`。Victor 取 `xi5=.975、a=.985、b=√.99×.98×.975、0<t<=1`。
容差带给 `D∈[L,U]=[2/(Fp+TOL),2/(Fp-TOL)]`。

判空规则（预算：确定性代数，无训练、随机、拟合、有限网格证明或跨列择优）：
1. 固定 t=1 的 Bob、Victor：把全部12点保真度带、`q∈(0,.988]`、c 带写成 `(q,c)` 线性半平面
   `a q+b c+d>=0`。按 q 的正负系数分成上/下线性界，再对所有上下界配对消去 q，得到 c 的线性
   半直线并精确求交。交为空即精确判空。非空则取交内 c,q，直接回代式(4)核对全部点容差、c 带、
   q 范围及 S,A>0,SA>=1，作为可回放见证。半平面空时物理限制只缩小集合，故仍为空。
2. Victor 放开 `0<t<=1`：不把有限网格无解当证明。取 `triangle@60` 的 q 下界与 `square@60`
   的 q 上界，构造必要线性不等式 `N_T/a_T−N_S/b_S>=0`。在 [0,1] 解析求其 c 系数二次式的
   最大值。仅当其严格为负时方可用最小 c 取得 c 上界，再解析求剩余 t 二次式在 [0,1] 的最大值。
   最大值严格小于0才记连续排除。否则记未决/待找见证，不凭网格判空。
3. 输出：原四基线摘要与逐点 paper/calculated/delta、两个 t=1 半平面交与间隙、Victor 连续
   二次解析证书及最大违反量、见证（空则 null）、限制。`paper_reproduced=false`。

复跑（control 目录，Python3.11 标准库）：
`python3 -B scripts/zhang_calibration.py --output "replay/zhang-calibration/metrics.json"`
`python3 -B -m unittest discover -s tests -p test_zhang_calibration.py`
