# Bennett 等的纠缠浓缩产率对照

论文：Charles H. Bennett, Herbert J. Bernstein, Sandu Popescu, Benjamin Schumacher，Concentrating partial entanglement by local operations，Phys. Rev. A 53, 2046 (1996)；arXiv:quant-ph/9511030。稳定 ID `doi:10.1103/PhysRevA.53.2046`，方向 control。复现范围：整篇核心仿真（Schmidt 投影与 Procrustean 滤波的产率，即图 1 全部内容）。

原文与作者实现：按印刷版 PDF（arXiv 下载）核对式 (4)–(9) 与图 1；论文无附带代码，全部为本地实现。采用版本为 PRA 53, 2046 正式版。

原条件与实际条件：模型为 n 对相同双态部分纠缠纯态 cosθ|↑↓⟩−sinθ|↓↑⟩，局域操作加经典通信；无训练、无采样预算。图 1 六条曲线按同一坐标（cos²θ，ebits/对）重算。

运行来源：本次实算（2026-12-24），脚本 `scripts/bennett_entanglement_concentration.py`，结果 `results/bennett-entanglement-concentration-20261220/`，判据见 [protocol.md](results/bennett-entanglement-concentration-20261220/protocol.md)。

| 核心主张与页码、图表 | 判据和容差 | 原文值 | 实算值 | 实算减原文 | 支持／矛盾／未决及理由 | 运行 ID 或文件 |
|---|---|---|---|---|---|---|
| 式 (6)：投影结果 k 的概率为二项分布（第 II 节） | 显态矢量投影与解析最大差 < 10⁻¹² | C(n,k)c^{2(n−k)}s^{2k} | 最大差 1.67×10⁻¹⁶ | — | 支持 | metrics.json `statevector_prob_max_err` |
| 式 (8)：残留态在 C(n,k) 维子空间最大纠缠（第 III 节） | 约化谱全等于 1/C(n,k) | 最大纠缠 | 最大差 1.11×10⁻¹⁶ | — | 支持 | metrics.json `residual_maximally_entangled_max_err` |
| 式 (8)/图 1：n=2,4,8,32 产率曲线（第 III 节） | 峰值读数差 < 0.01 | 峰值 0.25 / 0.492 / 0.685 / 0.881 | 0.25 / 0.49234 / 0.68198 / 0.88916 | 0 / +0.00034 / −0.00302 / +0.00816 | 支持（读图精度内） | `fig1_peak_reading_abs_err` |
| 图 1：n<5 时 Schmidt 处处不优于 Procrustean（第 III 节末） | n=2,4 差处处 ≤ 0 且无内部交点；n≥5 应相交 | 结构陈述 | n=2,4：处处 ≤ 0、0 交点；n=8：2 交点（≈0.28、0.72）；n=32：2 交点（≈0.44、0.56） | — | 支持 | `fig1_schmidt_below_procrustean_everywhere`、`fig1_procrustean_crossing_count` |
| 图 1：Procrustean 产率为 Λ 形 2min(c²,s²)（第 III 节） | 显式密度矩阵滤波 | Λ 形曲线 | 成功率 2min(c²,s²)，输出对单态保真度误差 4.44×10⁻¹⁶ | — | 支持 | `procrustean_max_err` |
| 第 III 节渐近效率：产率趋于 E = H₂(cos²θ) | 全网格排序 E ≥ 32 ≥ 8 ≥ 4 ≥ 2 | 渐近守恒 | 201 点全序成立 | — | 支持 | `yield_ordering_e_ge_n32_ge_n8_ge_n4_ge_n2` |

辅助项与说明：正文“absorbs a fraction tan²θ of the up spins”的措辞与按其字面（透过率 1−tan²θ）不能得到最大纠缠输出；按透过率 tan²θ（即滤掉 1−tan²θ）才与图 1 的 Λ 曲线及“完全纠缠”结论一致。这是论文措辞问题，不影响图 1 数值。第 V 节纯化与稀释的资源效率是理论论证，无仿真目标，未算。

整篇判定：**完整复现**。核心仿真结论（式 6–8、图 1 全部曲线与结构关系）逐条得到实算支持，最大偏差在读图精度内。

复跑：`python3 -B scripts/bennett_entanglement_concentration.py --output results/bennett-entanglement-concentration-20261220/metrics.json --plot`；测试 `python3 -B -m unittest tests.test_bennett_entanglement_concentration`；输入为论文参数，无外部数据。提交见 git 历史（登记提交见下方 runs.json 条目）。
