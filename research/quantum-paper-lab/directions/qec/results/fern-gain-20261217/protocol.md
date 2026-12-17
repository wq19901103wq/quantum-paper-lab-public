# 表 VII、VIII 的增益比派生对照协议

## 对照约定

- **原文主指标**：表 VII 的阈值物理概率百分数（增益以百分点表示），表 VIII 同一阈值处的物理信道 Shannon 熵（bit）。分别报告绝对增量和相对 Hashing 的百分比增量，再比较独立翻转与双 Pauli 两列的增量之比。
- **模型**：Fern 与 Whaley arXiv:0708.1597v3 表 VII、VIII 的信道分布，独立翻转为 `(p−p²,p²,p−p²)`，双 Pauli 为 `(p,0,p)`；本任务只做归档数值的派生比较，不重算论文模型。
- **原文基线**：同列 Hashing，概率为 11.00278644%、11.35460976%，熵均为 1 bit。比较对象分别为表中 Bit/phase 数值与 Lower 行。
- **预算和选取**：无新训练、随机数或阈值搜索。只读取 `fern-bounds-20261217/comparison.csv` 与 `fern-lower-20261217/comparison.csv`。独立翻转 Bit/phase 取已有 5 in 77，双 Pauli 取已有 5 in 74；其搜索范围沿各自旧记录，不外推为全局最优。
- **容差**：这是代数派生对照，不另设拟合容差；保留输入归档的论文差值。脚本输出数值以双精度计算，表 VIII 采用 bounds 归档的原文印数及其既有重算数值。

## 不确定性处理

补充敏感性假设将 Lower 表 VII 的括号量按印数末位解释为 ±0.006、±0.003 个百分点，表 VIII 分别为 ±0.0004、±0.0003 bit。另列 Lower 归档正文中心的 Monte Carlo 误差（表 VII 论文报告 SE 为 0.00005、0.00006 个百分点）及本地抽样 SE；括号量不替代抽样误差。双 Pauli Lower 用约 84 码长代理，原文未披露精确码长，不能据此声称复现原码。

复跑：在 `research/quantum-paper-lab/directions/qec` 下运行 `python3 -B scripts/fern_gain.py --output replay/fern-gain/metrics.json`，脚本同时写出同目录 LF 格式 `comparison.csv`。测试：`python3 -B -m unittest discover -s tests -p test_fern_gain.py`。

补充比较将正文报告误差、本地抽样标准误与假设的括号误差分别传播，按分子和分母取相反端点给出范围，不作置信区间解释。
