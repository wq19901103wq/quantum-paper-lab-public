# Raussendorf、Browne 与 Briegel 簇态单向量子计算：稳定子、测量模拟通用门对照

**完整复现**　归一化后检查 618 个分支（任意转动 192、Hadamard 192、π/2 相位门 64、CNOT 170），最低保真度在数值精度内为 1。Procedure 3 的 π/2 相位门按式 (31) 副产物在全部 16 组测量结果、4 个输入态下保真度为 1；Procedure 1 的 CNOT 在 15 比特簇（图 2a 布局）上按式 (24) 副产物在生成元结果集（零向量 + 13 个单位向量）加 20 组随机结果向量、5 个输入态（含相位敏感态 (|00⟩+i|11⟩)/√2——计算基输入对 Z 副产物失明）下保真度为 1。四比特链在指定 Z 测量后剩余并发度为 1。

## 原文和比较范围

[Measurement-based quantum computation on cluster states](https://arxiv.org/abs/quant-ph/0301052)，Physical Review A 68, 022312 (2003)，arXiv:quant-ph/0301052v2。式 (1)–(8)、(23)–(31)、图 2 与 Procedure 1–3。

## 逐项对照

| 主张（位置） | 判据 | 结果 |
|---|---|---|
| 簇态稳定子式 (1)–(2)（第 II A 节） | 1D 链 N=2–5 与 2D 网格稳定子本征误差 < 10⁻¹² | 最大误差 < 10⁻¹² |
| Procedure 2 任意转动式 (25)–(30) | 12 输入 × 16 组结果保真度 = 1 | 192 分支全部 = 1 |
| Procedure 3 Hadamard 式 (31) | 非自适应基（X,Y,Y,Y），12 输入 × 16 结果 | 192 分支全部 = 1 |
| Procedure 3 π/2 相位门式 (31) | 非自适应基（X,X,Y,X），4 输入 × 16 结果 | 64 分支全部 = 1 |
| Procedure 3 “无需按先前结果调整基、可同时测量”（正文） | 基固定（构造性）；全部结果分支一致 | 支持 |
| Procedure 1 CNOT 式 (23)–(24) | 15 比特簇（图 2a），13 次测量，副产物式 (24) 线性 ⇒ 生成元结果集 + 随机抽查 | 170 分支全部 = 1 |
| 四比特链 Z 测量后剩余纠缠 | 指定 Z₂=+1 后并发度 = 1 | = 1（数值精度） |

CNOT 簇布局（图 2a）：控制行 1–2–3–4–5–6–7，第 8 比特（Y）垂直连于 4，目标行 9–…–15；输入 1、9，输出 7、15；测量 1,9,10,11,13,14 为 X、2–6,8,12 为 Y。副产物 γ 系数按式 (24)（0-indexed 实现）。因式 (24) 对测量结果线性，验证零结果、13 个单比特结果与 20 组随机结果（共 34 个结果向量 × 5 输入，含相位敏感态）即覆盖 2¹³ 分支空间；astra 已对全部 8192 组结果独立核算。

## 本地扩展（论文未主张）：π/2 门的最少测量数

论文只说 Procedure 3 的测量可同时执行、无需调整基，**未主张 4 次测量最少**。穷举（固定非自适应赤道 Clifford 角 {0,±π/2,π}、Pauli 副产物随结果任意、判据对 3 个输入态同时成立；每比特副产物四候选全遍历）：

| 测量次数 k（链长 k+1） | 角度组合数 | 可行组合数 |
|---|---:|---:|
| 1 | 4 | 0 |
| 2 | 16 | 4（Y,X）、（Y,−X）、（−Y,X）、（−Y,−X） |
| 3 | 64 | 8 |

即该类别内最少 2 次测量即可在 Pauli 副产物意义下实现 U_z(π/2)；Procedure 3 使用 4 次是因为它是统一五比特链方案的 Clifford 特例（与 Hadamard 共用布局、同时测量）。此为本地补充结论，不作为论文主张的判定依据。

论文无纠缠持久性（persistency）主张；该概念出自 Raussendorf–Briegel (2001)，另一篇论文，不列入本篇判定。

## 复跑

在 `directions/control` 下使用 Python 3、NumPy。运行[脚本](scripts/raussendorf_cluster_qc.py)及[测试](tests/test_raussendorf_cluster_qc.py)。

~~~sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
out=$(mktemp -d)
.venv/bin/python -B scripts/raussendorf_cluster_qc.py --output "$out/metrics.json" --plot
.venv/bin/python -B -m unittest discover -s tests -p test_raussendorf_cluster_qc.py
~~~

[本次图](results/raussendorf-cluster-qc-20261220/comparison.png) · [逐项数据](results/raussendorf-cluster-qc-20261220/comparison.csv) · [计算结果](results/raussendorf-cluster-qc-20261220/metrics.json) · [运行记录](results/raussendorf-cluster-qc-20261220/run.json)

## 整篇判定

**完整复现。** 稳定子、Procedure 1–3 全部门（CNOT、任意转动、Hadamard、π/2 相位门及各自副产物公式）、非自适应性与同时性均得到实算支持。本地扩展（最少测量数穷举）单列，不混入论文主张。

2026-12-25 复核（两轮）。保留[复核前报告](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/RAUSSENDORF_CLUSTER_QC_COMPARISON.md)用于追溯，Procedure 1/3 与测量数穷举为本次新增对照，旧结论已由本页更新。
