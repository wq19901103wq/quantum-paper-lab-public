# Knill–Laflamme–Milburn 线性光学量子计算对照

论文：E. Knill, R. Laflamme, G. Milburn，A scheme for efficient quantum computation with linear optics，Nature 409, 46 (2001)；arXiv:quant-ph/0006088。稳定 ID `doi:10.1038/35051009`，方向 control。复现范围：非确定门与近确定传送的核心仿真（式 8–13、第 V 节、第 VI A/B 节）。

原文与作者实现：按 arXiv 正文核对全部公式；论文无附带代码，全部为本地显式玻色 Fock 空间实现（permanent 公式精确计算跃迁振幅）。

原条件与实际条件：理想单光子源、无损耗线性光学、光子计数；双轨编码。NS₁ 用式 (9) 三模对称酉矩阵，c-sign 用两个 NS₁ 加平衡分束器，BMₙ 用 n+1 点傅里叶变换。全部解析振幅在数值精度内核对。

运行来源：本次实算（2026-12-24 复核修订后重跑），脚本 `scripts/klm_linear_optics.py`，结果 `results/klm-linear-optics-20261220/`。初版（2026-12-20）有三处错误已作废，详见 [protocol.md](results/klm-linear-optics-20261220/protocol.md) 事后调整。

| 核心主张与页码、图表 | 判据和容差 | 原文值 | 实算值 | 实算减原文 | 支持／矛盾／未决及理由 | 运行 ID 或文件 |
|---|---|---|---|---|---|---|
| 式 (8)–(13)：NS₁ 条件相位翻转，概率 1/4，λ = (1/2, 1/2, −1/2)（第 V 节） | 显式 Fock 仿真误差 < 10⁻¹² | 概率 1/4；λ₀=λ₁=1/2，λ₂=−1/2 | 概率 0.25；λ = [0.5, 0.5, −0.5]；最大误差 1.11×10⁻¹⁶ | — | 支持 | `ns_gate_success_prob`、`eq11_13_lambda`、`ns_gate_max_err` |
| 式 (9)：三模酉矩阵列正交（第 V 节） | 正交误差 < 10⁻¹² | 正交 | 4.44×10⁻¹⁶ | — | 支持 | `eq9_orthogonality_err` |
| 第 V 节：c-sign 以概率 1/16 实现（第 V 节） | 显式仿真误差 < 10⁻¹² | 1/16 | 0.0625，最大误差 1.11×10⁻¹⁶ | — | 支持 | `csign_success_prob`、`csign_max_err` |
| 第 VI A 节：BM₁ 传送概率 1/2（第 VI A 节） | 显式仿真误差 < 10⁻¹² | 1/2 | 0.5，最大误差 2.22×10⁻¹⁶ | — | 支持 | `bm1_teleport_success_prob`、`bm1_teleport_max_err` |
| 第 VI B 节：P_k F_{n+1} = F_{n+1} S_k（先循环移位模式再加傅里叶），对每个 k 成立（第 VI B 节） | 更正比较方向后对每个 k 误差 < 10⁻¹² | 移位恒等式 | n = 1–5、k = 1..n 误差 ≤ 1.9×10⁻¹⁵ | — | 支持（初版只测了残留的 k = 2 且按行移位比较得 0.7–1.0，为检查错误，已更正） | `near_deterministic_teleportation[].fourier_shift_err` |
| 第 VI B 节：BMₙ 成功率 n/(n+1)，输出在模式 n+k，相位 ω^{m(r)} 可校正（第 VI B 节） | n = 1,2,3 显式仿真误差 < 10⁻¹⁰ | n/(n+1) | 实测成功率 0.5 / 0.66667 / 0.75（与理论差 ≤ 5.6×10⁻¹⁶）；条件态误差 ≤ 4.97×10⁻¹⁶、成功率误差 ≤ 5.6×10⁻¹⁶（逐 n 记录） | — | 支持 | `bmN_explicit_simulation`（`measured_success_prob`、`state_max_err`、`success_max_err`） |

辅助项与失败记录：论文第 VI B 节证明段写输出出现在“mode 2n−k+1”，与同节主张段及副产品模式占据（“modes 2n−l in state 1 for 0≤l<(n−k)”，即可变模式为 n+k）不一致；显式仿真按 n+k 提取时条件态全部纯且成功率恰为 n/(n+1)，按 2n−k+1 则不对，故采信 n+k，证明段的 2n−k+1 按笔误处理。2026-12-20 初版 `fourier_shift_err` 为 0.85–1.0（比较方向错误且只测单个残留 k）却判 `paper_reproduced=true`，属失败被掩盖；`fock_transform_matrix` 的 `float(...)` 截断复振幅虚部，使 BMₙ 显式仿真相位错误；n/(n+1) 原只断言公式未做协议仿真。三处均于 2026-12-24 修正并重跑，原结果作废（protocol.md 事后调整节）。第 VII 节单光子源、第 VIII 节容错阈值 T_d 与资源估计为理论分析，无仿真目标，未算。

整篇判定：**完整复现**。线性光学可实现非确定量子门与近确定传送的核心仿真结论（NS₁ 1/4、c-sign 1/16、BM₁ 1/2、BMₙ n/(n+1) 及移位恒等式）全部在数值精度内支持。

复跑：`python3 -B scripts/klm_linear_optics.py --output results/klm-linear-optics-20261220/metrics.json --plot`；测试 `python3 -B -m unittest tests.test_klm_linear_optics`。
