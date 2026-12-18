# Smith–Smolin 固定 qz 零速率码长协议

## 原文、模型与检索范围

原文固定为 Smith 与 Smolin，arXiv:quant-ph/0604107v2（2006-12-23），第 3 页，馆藏 PDF SHA-256 `7a15907271d31a6351c085bebc61c8902e4c574ddae186a211aa5d6ff40ac496`。原文说最佳 repetition length 会在 hashing point 附近最小化熵，并约在 `1/qz`；该句没有报告具体最优整数 m。本次的固定 qz 扫 qx 路径是本地检验，不冒充原文数值，也不等同图 1 的固定 qx/qz=9 曲线。

按索引 `arxiv:quant-ph/0604107` 与既有图 1 协议检索：作者源码在本地材料中仍未确认；已检查的 `smith_smolin.py`/`cat_capacity.py` 是退极化模型，不能直接复用。沿用 `smith_asymptotic.py` 的 `hx(m,qx)` 互补串条件熵、二元熵和 hashing 根定义；相较原始逐串计算，对所有 m 直接调用同一函数。计算只用 Python 标准库。

物理 Pauli 概率为 `px=qx(1-qz), py=qx*qz, pz=qz(1-qx)`。固定 qz，qx 从 hashing 根 `h2(qx)+h2(qz)=1` 扫到 1/2。长度 m 的有符号每物理位率为

`R=[1-hx(m,qx)-h2((1-(1-2qz)^m)/2)]/m`。

## 指标、基线、预算与选取规则

主指标是每个 m 在上述区间上的上侧零速率根 qx*(m)，并在有限整数集合中取最大的根；相同根取较小 m。hashing 点基线是 `R=0`。并列报告原文经验尺度 `1/qz`、既有 hashing 点最小条件熵码长和最大每位率码长及其对应值。这三个已归档指标不是本次根目标。

预算预先固定 qz=`.01,.005`，m=`1..256`，每根 45 次二分，共 512 根；区间宽度为 `(0.5-qx_hash)/2^45`。无训练、抽样或外部数据。根残差照实记录，不另造容差。误差门槛仅为上述二分区间宽度；不以此声称论文复现达标。

结果限于两条给定路径和 m≤256。不外推，也不宣称全局最优。运行依赖仅为 `scripts/smith_biased_zero.py`、同目录 `scripts/smith_asymptotic.py`，以及只读归档 `results/smith-asymptotic-20261217/metrics.json` 中的比较基准（运行时直接读取）。

从 `research/quantum-paper-lab/directions/qec/` 执行：

```sh
python3 -B scripts/smith_biased_zero.py --output results/smith-biased-zero-20261218/metrics.json
python3 -B -m unittest discover -s tests -p test_smith_biased_zero.py
```

CSV 与 JSON 同目录生成，UTF-8、LF。CSV 每行是一个 m 的根，不裁选样本。
