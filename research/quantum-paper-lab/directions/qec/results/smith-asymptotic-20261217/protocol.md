# Smith–Smolin 近纯翻转渐近速率协议

来源为 arXiv:quant-ph/0604107v2 第 3 页近纯翻转讨论。沿用[图 1 协议](../smith-rates-20261217/protocol.md) 中已完成的原文与作者代码检索、Pauli 概率映射和全综合征熵约定。该报告未找到可直接复用的作者算法，本次复用 `smith_rates.py` 的二元熵与条件熵建模方式，适配为近散列边界的独立翻转信道。

模型取 `px=qx(1-qz), py=qx*qz, pz=qz(1-qx)`，`qx<.5` 且 `qx≫qz`，每个 qz 仅解一次 `h2(qx)+h2(qz)=1`。长度 m 的 Z 重复码逻辑相位错误为 `[1-(1-2qz)^m]/2`。相位逻辑熵加上由互补串/综合征决定的 `H_X=E_{K~Binom(m,qx)}[h2(1/(1+exp(|(m-2K)ln((1-qx)/qx)|)))]` 是本项主熵。主速率为 `(1-H_X-h2(qz_logical))/m`。原文渐近参照为 `2 qz ln(1/qz)/ln ln(1/qz)`。分别报告熵最小、每物理位速率最大及最接近 `1/qz` 的扫描点，不将它们混为阈值最优。

预算固定 qz=`.01,.005,.002,.001`，每组 m=`1..2/qz`，无训练与抽样。稳定 log-PMF 用 `lgamma`。独立小规模测试按所有二进制串直接枚举。没有预设数值容差或自行判定通过。有限扫描与原文渐近描述之间只报告差值、比值，不构成极限证明。

从 `research/quantum-paper-lab/directions/qec/` 执行：

```sh
python3 -B scripts/smith_asymptotic.py --output replay/smith-asymptotic/metrics.json
python3 -B -m unittest discover -s tests -p test_smith_asymptotic.py
```

脚本在 JSON 同目录生成仅含三个代表点/每个 qz 的 UTF-8 LF `comparison.csv`。

补充分析分别用 1/m 和单调的逻辑相位熵排除扫描区间之外的更优值。另单列散列点极限的推导，不改变原始网格与判据。
