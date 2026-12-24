# Concentrating Partial Entanglement by Local Operations 对照协议

2026-12-24 登记并复核 Charles H. Bennett, Herbert J. Bernstein, Sandu Popescu, Benjamin Schumacher，[Concentrating partial entanglement by local operations](https://doi.org/10.1103/PhysRevA.53.2046)，Physical Review A 53, 2046 (1996)；arXiv:quant-ph/9511030。按印刷版 PDF 图 1 读数对照，未使用作者未公开的计算脚本。

## 物理模型与主指标

- **物理模型**：n 对相同部分纠缠纯态 cosθ|↑↓⟩ − sinθ|↓↑⟩，Alice 与 Bob 各持一半，只允许局域操作与经典通信。
- **复现范围**：Schmidt 投影法（式 5–8）与 Procrustean 滤波法（第 III 节）的产率曲线，即图 1 的全部六条曲线。
- **主指标**：每输入对产出的最大纠缠比特数（ebits/对），横轴 cos²θ。
- **允许偏差**：解析恒等式（式 6 概率、式 8 产率、残留态最大纠缠）容差 10⁻¹²。图 1 峰值读数容差 0.01（线宽加读图精度）。Procrustean 与 Schmidt 曲线的结构关系按方向判断（处处低于/存在交点）。

## 核心主张与判据

| 主张 | 判据 |
|---|---|
| 式 (6)：Schmidt 投影结果 k 的概率为二项分布 | 显式 2^n 维态矢量投影与解析概率最大差 < 10⁻¹² |
| 式 (8)：残留态在 C(n,k) 维子空间最大纠缠 | 约化密度矩阵谱全等于 1/C(n,k)，误差 < 10⁻¹² |
| 图 1：n=2,4,8,32 产率曲线与 H₂ 上界、Procrustean Λ 曲线 | 峰值读数差 < 0.01；排序 E ≥ 32 ≥ 8 ≥ 4 ≥ 2 |
| 图 1 结构：n<5 时 Schmidt 处处不优于 Procrustean | n=2,4 曲线差处处 ≤ 0 且内部无交点；n=8、32 各恰 2 个交点（零值压缩后计符号变化，切触不算交点） |

## 运行

```
python3 -B scripts/bennett_entanglement_concentration.py --output results/bennett-entanglement-concentration-20261220/metrics.json --plot
```

依赖 NumPy 与 SciPy（gammaln）。固定种子无随机性。测试：`python3 -B -m unittest tests.test_bennett_entanglement_concentration`。
