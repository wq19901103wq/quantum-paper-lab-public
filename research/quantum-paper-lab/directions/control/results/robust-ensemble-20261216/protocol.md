# 两能级神经脉冲多种子重复（2026-12-16）

- **论文**：Neural-network-based design and implementation of fast and robust quantum gates，Phys. Rev. Applied 26, 034070 (2026)，DOI `10.1103/4zzl-qbsf`。
- **主指标**：正文图 4 的 60 ns 脉冲 `max(p₁)>0.99` 失谐区间（原文 `[−16.5, 22] MHz`），以及训练区间 `δ∈[−0.8,1.1]` 的原损失 `c_z²+(c₀−1/√2)²`、最佳 xy 轴 π/2 过程保真度与双脉冲最大转移率。
- **物理模型**：封闭两能级旋转系，`T=2π`，网络 `A=3tanh(O₁)`、`φ=O₂`，三层宽 20 tanh 隐藏层。
- **基线**：同一评估下的矩形 π/2 脉冲（沿用 `robust_gate.py` 内建计算）。
- **训练预算**：每种子 10,000 次 Adam 更新，batch=128，lr=0.001，128 段精确 SU(2) 传播；种子 42 复用 `results/robust-qubit-20261102/`，新增种子 43、44、45、46。
- **结果选取规则**：保留最后一步权重，不按测试集选模；在独立 1,201 点网格上用 1,024 段传播评估，图 4 区间按 1/12 MHz 网格读取。

新增种子的单条运行命令（在 `directions/control` 下，PyTorch 2.5.1）：

```sh
python3 -B scripts/robust_gate.py --output <new-seed-dir> \
  --iterations 10000 --batch 128 --segments 128 --seed 43 --threads 1
```

离线汇总与测试：

```sh
python3 -B scripts/robust_ensemble.py --seeds-dir results/robust-ensemble-20261216/seeds \
  --output results/robust-ensemble-20261216/metrics.json
python3 -B -m unittest discover -s tests -p 'test_robust_ensemble.py'
```
