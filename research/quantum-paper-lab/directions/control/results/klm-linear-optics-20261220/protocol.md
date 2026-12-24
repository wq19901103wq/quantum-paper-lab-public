# Efficient Linear Optics Quantum Computation 对照协议

2026-12-24 登记并复核 Emanuel Knill, Raymond Laflamme, Gerard J. Milburn，[A scheme for efficient quantum computation with linear optics](https://doi.org/10.1038/35051009)，Nature 409, 46 (2001)；arXiv:quant-ph/0006088。显式玻色 Fock 空间仿真，未使用作者代码。

## 物理模型与主指标

- **物理模型**：单光子源、无源线性光学与光子探测器；双轨玻色量子比特；所有门以“已知成败”的非确定方式实现。
- **复现范围**：式 (8)–(13) NS₁ 门（概率 1/4）；第 V 节直接 c-sign（概率 1/16）；第 VI A 节 BM₁ 传送（概率 1/2）；第 VI B 节 BMₙ 近确定传送（成功率 n/(n+1)）与傅里叶矩阵的移位恒等式。
- **主指标**：成功概率与条件输出振幅的绝对/相对偏差，容差 10⁻¹²（BMₙ 显式仿真 10⁻¹⁰）。
- **允许偏差**：解析恒等式与显式仿真均在数值精度内通过；傅里叶移位恒等式在更正比较方向后达到机器精度。

## 核心主张与判据

| 主张 | 判据 |
|---|---|
| 式 (8)–(13)：NS₁ 条件相位翻转，概率 1/4，λ = (1/2, 1/2, −1/2) | 显式 Fock 仿真条件振幅与成功率误差 < 10⁻¹² |
| 第 V 节：双 NS₁ 加平衡分束器实现 c-sign，概率 1/16 | 同上 |
| 第 VI A 节：BM₁ 传送概率 1/2 | 显式三分量仿真误差 < 10⁻¹² |
| 第 VI B 节：P_k F_{n+1} = F_{n+1} S_k（循环移位） | 更正为列移位比较后误差 < 10⁻¹² |
| 第 VI B 节：BMₙ 成功率 n/(n+1)，输出落在模式 n+k，相位可校正 | n = 1, 2, 3 显式仿真成功率与条件态（含记录相位 ω^{m(r)}）误差 < 10⁻¹⁰ |

## 事后调整（2026-12-24 复核）

初版运行（2026-12-20，未提交）有三处问题，本次复核修正并重跑：

1. `fock_transform_matrix` 用 `float(...)` 计算 permanent，丢弃复振幅虚部（ComplexWarning 可见）。对实正交矩阵（NS/CSIGN/BM₁）无影响；对复数傅里叶矩阵的 BMₙ 仿真造成相位错误。已改为保留复数。
2. 傅里叶移位检查原按“行移位”比较，与论文的“施加相移等价于傅里叶之前循环移位模式”不符，误差 0.7–1.0 却未计入通过条件（被 paper_reproduced 掩盖）。已更正为 `np.roll(Fn, -k, axis=1)` 比较并纳入通过条件。
3. BMₙ 成功率 n/(n+1) 原只验证恒等式后直接写入公式值，未做显式协议仿真；副产品模式占据与记录相位 ω^{m(r)} 也未核对。已补 n = 1, 2, 3 显式仿真，全部达到机器精度。评审后补充：移位检查初版只测单个残留的 k = 2，现已对每个 k 测试；BMₙ 误差逐 n 独立记录，成功率改为实测值。

原初版 metrics 中 `fourier_shift_err` 为 0.85–1.0（错误比较）且 `paper_reproduced=true`，该结果作废，以上述重跑为准。

## 运行

```
python3 -B scripts/klm_linear_optics.py --output results/klm-linear-optics-20261220/metrics.json --plot
```

依赖 NumPy。无随机性。测试：`python3 -B -m unittest tests.test_klm_linear_optics`。
