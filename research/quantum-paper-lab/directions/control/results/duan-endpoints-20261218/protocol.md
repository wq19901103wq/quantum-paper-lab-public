# Duan–Kimble 正文可分端点误纳诊断协议

## 范围、来源和沿用条件

范围仅为正式版第 3 页正文两组单腔算例：`(N,M,η)=(10,50,0.70)` 与 `(5,10,0.20)`；正文分别报告纠缠成功概率 `0.018`、`0.00019` 和平均次数 `56`、`5400`。出处为 Duan & Kimble, *Phys. Rev. Lett.* **90**, 253601 (2003), pp. 3–4, [正式版 DOI](https://doi.org/10.1103/PhysRevLett.90.253601)，沿用已读 [arXiv:quant-ph/0301164v1](https://arxiv.org/abs/quant-ph/0301164)。本地书目、原文检索和独立实现范围见 [DUAN_COMPARISON.md](../../DUAN_COMPARISON.md)、[DUAN_PATHS_COMPARISON.md](../../DUAN_PATHS_COMPARISON.md)；既有印刷式/直接计数、效率反演及探测规则比较见 [DUAN_EFFICIENCY_COMPARISON.md](../../DUAN_EFFICIENCY_COMPARISON.md)、[DUAN_PULSES_COMPARISON.md](../../DUAN_PULSES_COMPARISON.md)、[DUAN_DETECTOR_COMPARISON.md](../../DUAN_DETECTOR_COMPARISON.md)。索引稳定 ID 为 `duan-comparison`、`duan-efficiency-comparison`、`duan-pulses-comparison`、`duan-detector-comparison`。

沿用上述本地论文检索记录：按题名、DOI、预印本编号及相关仿真关键词检索后，未确认可复用作者代码或匹配实现；本次仅复用并扩展本地标准库组合计数方法，不联网、不访问外部服务。文献模型是独立等概率选择 `2M` 条 h/v 脉冲路径、无暗计数/额外光子、偏振无关独立探测损耗；每通道阈值记录至多一次。原文纠缠定义明确排除全 h、全 v 两个可分端点。本任务不重做整篇仿真，也不改变原文端点排除规则。

## 预先固定的比较量与判据

主判定仍是原文定义下的纠缠概率及其倒数平均尝试次数。按正文印刷末位半格，十原子例容差为概率 `±0.0005`、次数 `±0.5`；五原子例为概率 `±0.000005`、次数 `±50`。只有概率与次数同时符合才称该算例符合。原文印刷公式和物理直接计数分列；补充端点反演不能代替原判定，不据结果调整容差。

诊断参数 `x` 是 h、v 两个全同端点以相同概率被接纳的比例。印刷公式支路按印刷式的无碰撞路径率乘端点二项权重 `2/2^N`，物理直接计数支路按每个端点的真实路径数 `(M)_N`；分别给纠缠基线加 `x` 倍端点系数。解析反解每例由正文概率舍入区间与次数倒数舍入区间交集给出的 `x` 区间，并求两算例公共交集。另分别允许只纳入 h 或只纳入 v 端点；再将端点记录视作整数个等权路径，报告最近可实现的离散比例/对应回代，不把连续比例冒称为可由确定性整数记录精确实现。

对每例，按各自 `x` 区间端点及区间中点代回，列成功概率、平均次数及相对正文的差。报告真实纠缠条件比例 `P_ent/(P_ent+P_false)`、相对严格排除端点的误纳量和误纳成本。印刷支路整数网格来自印刷无碰撞计数的等权端点份额；直接计数支路网格来自每个偏振端点 `(M)_N` 条路径。所有差值按“实算减正文”。没有整篇达标宣称。

无训练、抽样或选参，预算为精确有限组合数和解析反演；Python 3 标准库。原文没有端点误纳参数、离散点击接纳规则或对应拟合预算，这些全是补充解释。原文对旧方案只作定性比较，无可对齐的数值基线。

## 复跑

在 `research/quantum-paper-lab/directions/control/` 下运行：

```sh
python3 -B scripts/duan_endpoints.py --output results/duan-endpoints-20261218/metrics.json
python3 -B -m unittest discover -s tests -p test_duan_endpoints.py
```

脚本同时写同目录 `comparison.csv`（UTF-8、LF）。
