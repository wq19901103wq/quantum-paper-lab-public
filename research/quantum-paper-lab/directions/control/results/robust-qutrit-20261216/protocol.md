# 鲁棒量子门三能级 qutrit 续训与 20 ns DRAG 对照协议

- 原文目标：DOI `10.1103/4zzl-qbsf`（Phys. Rev. Applied 26, 034070）§II B、图 4 左图与附录 E.2。主指标为双脉冲序列 `U exp(i β σ_z/2) U` 对 β 取最大后的 `|0>→|1>` 转移概率 `max_β p1`；原文鲁棒脉冲 `max(p1)>0.99` 区间为 `[−16.5, 22] MHz`，20 ns DRAG 为 `[−13.5, 5] MHz`。
- 模型：旋转坐标系三能级 Hamiltonian，`H_01=Ω*/2`、`H_12=λΩ*/2`、`H_11=−δ`、`H_22=Δ−2δ`，其中 `Δ=2πα_s T_p`，`α_s=−222.34 MHz`，`λ=1.37`；无量纲时间 `t∈[−π,π]`，128 个中点段精确矩阵指数。
- 起点与训练：加载两能级 10,000 次 Adam 权重 `../robust-qubit-20261102/checkpoint.pt`，在 `δ∼U[−0.8,1.1]`、batch=128 上续训 5,000 次 Adam（lr=10⁻³），损失为原文 `Re(c_z)²+(Re(c_0)−1/√2)²` 加 `2(|U20|²+|U21|²)` 泄漏惩罚；不按测试网格选模。
- 基线：60 ns 矩形 π/2 脉冲；20 ns Hann 与 Gaussian π/2 DRAG 脉冲，`Q(t)=−η İ(t)/Δ`（η=0, ±1, ±2），原文未公布具体实验 DRAG 波形与系数。
- 评估网格：`δ∈[−25,30] MHz` 共 551 点，β 181 点；最终脉冲另用 1,024 段检查积分收敛。
- 环境：`directions/control/.venv`（Python 3.11.15、PyTorch、NumPy），2 线程。

```sh
directions/control/.venv/bin/python directions/control/scripts/robust_qutrit.py \
  --checkpoint directions/control/results/robust-qubit-20261102/checkpoint.pt \
  --output directions/control/results/robust-qutrit-20261216 \
  --iterations 5000 --threads 2
```
