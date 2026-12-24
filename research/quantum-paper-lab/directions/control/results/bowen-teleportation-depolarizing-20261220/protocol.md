# Teleportation as a Depolarizing Quantum Channel 对照协议

2026-12-24 登记并复核 Garry Bowen, Sougato Bose，[Teleportation as a Depolarizing Quantum Channel, Relative Entropy and Classical Capacity](https://doi.org/10.1103/PhysRevLett.87.267901)，Physical Review Letters 87, 267901 (2001)；arXiv:quant-ph/0107132。原文为理论推导，按论文条件逐项实算核对，未使用作者代码。2026-12-24 经 codex astra 评审修正式 (25) 检验口径后重判为完整复现。

## 物理模型与主指标

- **物理模型**：标准传送协议 T₀（Bell 测量加 Pauli 校正）以任意两比特混态 χ 为资源。
- **复现范围**：式 (1)/(16) 信道恒等式、式 (19) 高维 Weyl 推广、式 (22)–(24) 相对熵度量与可分界限、式 (25) 经典容量上界。
- **主指标**：信道矩阵元差（容差 10⁻¹²）；可分资源相对熵界（1 ≤ S ≤ 2 bit）违反量；式 (25) 平均违背量 F̄ − C̄（自然对数）。
- **允许偏差**：解析恒等式 10⁻¹²。式 (25) 按论文式 (20) 取 Haar 平均（F 与 C̄ 都对纯输入平均）：固定资源、Bloch 球采样，500 组资源 × 400 个输入，平均违背 < 10⁻⁶；单输入恒等式 C_ψ − F_ψ = h(r)Σtᵢ(1−tᵢ)xᵢ² 独立验算至 10⁻¹⁵。式 (22) 的矩阵对数必须用谱分解（初版误用逐元素对数产生 NaN 被静默吞掉，第二轮评审发现后修正）。

## 核心主张与判据

| 主张 | 判据 |
|---|---|
| 式 (1)/(16)：Λ(ρ) = Σᵢ Tr[Eⁱχ] σⁱρσⁱ | 显式三比特传送电路与解析信道对 5 种混态资源 × 10 个输入最大差 < 10⁻¹² |
| 式 (22)–(23)：S = −log F | 50 组 Bell 对角输出上解析式与矩阵对数直接计算差 < 10⁻¹⁰ |
| 式 (24)：可分资源 log d ≤ S ≤ 2 log d | PPT 过滤的可分样本无违反 |
| 式 (19)：d=3 Weyl 信道把 \|Ψ+⟩ 映到谱为 {p_nm} 的态 | 输出谱与 p 排序后最大差 < 10⁻¹² |
| 式 (25)：F ≤ C̄（平均量） | 500 资源 × 400 输入的平均违背 F̄ − C̄ < 0 |

## 事后调整（2026-12-24 评审后）

初版本轮把式 (25) 按单输入口径检验，发现 p₀ < 1/2 的反例后判为矛盾、整篇部分复现。codex astra 评审指出论文式 (20) 的 F 本身是对纯输入的 Haar 平均，正确对照是平均后的 F̄ ≤ C̄；固定反例资源做 Bloch 球积分得 F̄ − C̄ = −0.053 < 0，不等式成立。复核者并给出单输入恒等式与平均非负性的解析论证；本地独立数值验证（3000 资源 × 400 输入）无一违背。据此把式 (25) 改判为支持，整篇改判完整复现。第二轮评审发现式 (22) 初版检查用逐元素 np.log 产生 NaN 且被 max(0, nan) 静默吞掉，已改为谱分解矩阵对数并重跑（最大差 1.07×10⁻¹⁴）。论文的逐输入推理前提不成立作为辅助发现保留（`eq25_per_input_counterexample`，当前种子下最大单点违背 F = 1.0197 > C = 0.6537）。

## 运行

```
python3 -B scripts/bowen_teleportation_depolarizing.py --output results/bowen-teleportation-depolarizing-20261220/metrics.json --plot
```

依赖 NumPy。随机源固定种子 42（前段）与 7（式 25 段）。测试：`python3 -B -m unittest tests.test_bowen_teleportation_depolarizing`。
