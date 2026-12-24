# Bowen 与 Bose 的传送信道对照

论文：Garry Bowen, Sougato Bose，Teleportation as a Depolarizing Quantum Channel, Relative Entropy and Classical Capacity，Phys. Rev. Lett. 87, 267901 (2001)；arXiv:quant-ph/0107132。稳定 ID `doi:10.1103/PhysRevLett.87.267901`，方向 control。复现范围：整篇核心推导的实算核对（式 1、16、19、22–25）。

原文与作者实现：按 arXiv 正文核对全部公式；论文无附带代码，全部为本地实现（NumPy 显式三比特传送电路与解析信道对照）。

原条件与实际条件：标准传送协议 T₀（Bell 测量加 Pauli 校正），任意两比特混态资源 χ。式 (25) 按论文定义取 Haar 平均：F 为式 (20) 对纯输入的平均，C̄ 为容量对同一批纯输入的平均；资源取 Bell 对角（p 任意可达），主分量取最大权重（原文第 2 页“optimal utilization”约定），固定种子 7，500 组资源 × 400 个输入。

运行来源：本次实算（2026-12-24），脚本 `scripts/bowen_teleportation_depolarizing.py`，结果 `results/bowen-teleportation-depolarizing-20261220/`，判据见 [protocol.md](results/bowen-teleportation-depolarizing-20261220/protocol.md)。2026-12-24 经 codex astra 评审修正式 (25) 的检验口径（见下）。

| 核心主张与页码、图表 | 判据和容差 | 原文值 | 实算值 | 实算减原文 | 支持／矛盾／未决及理由 | 运行 ID 或文件 |
|---|---|---|---|---|---|---|
| 式 (1)/(16)：Λ(ρ) = Σᵢ Tr[Eⁱχ] σⁱρσⁱ（第 1–2 页） | 显式三比特传送电路与解析信道最大差 < 10⁻¹² | 恒等式 | 5 资源 × 10 输入最大差 1.67×10⁻¹⁶ | — | 支持 | metrics.json `eq1_circuit_max_err` |
| 式 (22)–(23)：S(\|Ψ+⟩⟨Ψ+\| ∥ ω) = −log F（第 3 页） | 50 组 Bell 对角输出上谱分解矩阵对数与解析式差 < 10⁻¹⁰ | −log F | 最大差 1.07×10⁻¹⁴ | — | 支持 | `eq22_singlet_relent_max_err` |
| 式 (24)：可分资源 log d ≤ S ≤ 2 log d（第 3 页） | PPT 过滤的可分样本无违反 | 1 ≤ S ≤ 2 bit | 违反量 2.22×10⁻¹⁶ | — | 支持 | `separable_relative_entropy_violation` |
| 式 (19)：d=3 传送仍为 Weyl 退极化信道（第 3 页） | 输出谱 = {p_nm} | 谱 {p_nm} | 谱最大差 3.33×10⁻¹⁶ | — | 支持 | `weyl_d3_spectrum_max_err` |
| 式 (25)：传送成功度 F ≤ 平均经典容量 C̄（第 3–4 页，摘要同列） | Haar 平均后 F̄ ≤ C̄；500 资源 × 400 输入平均最大违背 < 10⁻⁶ | F ≤ C̄ | 平均最大违背 −0.0137；单输入恒等式 C_ψ−F_ψ = h(r)Σtᵢ(1−tᵢ)xᵢ²（tᵢ = 2(p₀+pᵢ)−1，h(r) = atanh r/r）在 2000 组采样中成立至 5.7×10⁻¹⁶ | — | 支持：平均不等式成立。C̄ − F̄ = Σtᵢ(1−tᵢ)wᵢ（wᵢ = E[xᵢ²h(r)] ≥ 0），p₀ 最大时恒非负（p₀ ≥ 1/2 时各 tᵢ ∈ [0,1]；p₀ < 1/2 时至多一个负 tᵢ，且被正项支配） | `eq25_capacity_bound`、`eq25_per_input_counterexample` |

辅助项与说明：论文的推理前提“传送更差（逐输入）蕴含相对熵更大”不成立——固定资源 p = [0.3282, 0.3270, 0.0323, 0.3125]、单个输入下 F_ψ = 1.0197 > C_ψ = 0.6537（见 `eq25_per_input_counterexample`，种子 7 下 500×400 采样中的最大单点违背）；换成权重更小的分量当主分量时 F 反而变小，因为 F 依赖整个权重分布。但该前提只是论证的中间步骤，论文主张本身是平均不等式，平均后成立（上表末行）。首轮复核曾按单输入口径把式 (25) 判为矛盾，经 codex astra 评审指出论文式 (20) 的 F 为 Haar 平均后改为支持；第二轮评审发现式 (22) 初版检查用逐元素对数产生 NaN 被静默吞掉，已改为谱分解矩阵对数并重跑。未发现作者勘误。

整篇判定：**完整复现**。式 (1)、(19)、(22)–(25) 全部得到实算支持；论文的逐输入推理缺陷作为辅助发现保留，不改变主张判定。

复跑：`python3 -B scripts/bowen_teleportation_depolarizing.py --output results/bowen-teleportation-depolarizing-20261220/metrics.json --plot`；测试 `python3 -B -m unittest tests.test_bowen_teleportation_depolarizing`。
