# Smith–Smolin 5 in 27 连续区间检验

## 目标与原文

检验 Smith 与 Smolin《Degenerate Quantum Codes for Pauli Channels》arXiv:quant-ph/0604107v2 第 4 页关于双 Pauli 信道级联重复码低于 hashing rate `1−H(p)−p`、并猜测容量等于该率的陈述。原文没有给出 5 in 27 的连续区间数据或可对齐数值。本任务是对该猜测的后续构造诊断，不能称作原文仿真通过或容量结果。

## 模型、指标与基线

沿用本地 `scripts/fern_two_pauli.py` 熵算法及 `scripts/smith_best_rate.py` 模型映射：Smith 总错误率 `p` 对应 `P(I)=1−p, P(X)=P(Z)=p/2, P(Y)=0`，Fern 单轴参数为 `p/2`。固定级联码为 5 in 27，物理位数 135。主指标为带符号每物理位率 `R(p)=(1−H_logical(p))/135`。基线分别为零率 `0` 与双 Pauli hashing rate `1−h₂(p)−p`，严格优势定义为 `R>0` 且 `R>1−h₂(p)−p`。

在 `0.20≤p≤0.24` 中找包含 0.227091 的严格优势分支的数值端点，并记录每端与零率或 hashing rate 的交点、端点残差和区间内 `R−max(0,hashing)` 峰值。端点采用二分数值寻根，p 夹宽不超过 `1e−11`。只在两既有固定 p（`0.227091` 与散列零点 `0.22709219521934815`）做精确对照。代码所用积分沿用 Fern 实现默认步长 `0.005`、截断 `40` 及其熵级数尾界。无训练、随机采样或额外搜索预算。

## 连续性范围与限制

端点是该固定积分/级数算法上的数值根。代码以网格定位符号变化、二分收敛，并将“数值寻根”作为结果性质。离散网格不能证明优势集合不存在其它窄分支。未推导导数全区间界，不声称严格连续证明、真实容量或原文搜索复现。与原文公式逐点核对其两处已有固定 p，数值精度不作为物理不确定度。

## 复用材料与复跑

沿用 `SMITH_BEST_RATE_COMPARISON.md` 的 5 in m 固定噪声扫描、`SMITH_TWO_PAULI_COMPARISON.md` 的散列根和精确固定 p、以及 `scripts/fern_two_pauli.py` 熵算法。Smith–Smolin 原文来自本地索引 `arxiv:quant-ph/0604107`（v2，四页，SHA-256 `7a15907271d31a6351c085bebc61c8902e4c574ddae186a211aa5d6ff40ac496`）。

从 `directions/qec/` 运行

```sh
python3 -B scripts/smith_window.py --output results/smith-window-20261217/metrics.json
python3 -B -m unittest discover -s tests -p test_smith_window.py
```
