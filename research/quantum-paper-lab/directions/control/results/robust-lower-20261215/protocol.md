# 图 16 下半图的矩形复合脉冲

## 计算前的约定

按 [正式版第 14 页图 16 与附录 E.3](https://doi.org/10.1103/4zzl-qbsf)比较相位优化后的双脉冲最大转移概率。沿用[单门检索和模型](../../ROBUST_GATE_COMPARISON.md)、[上半图的搜索记录](../../ROBUST_RESPONSE_COMPARISON.md)与[相位扫描](../../ROBUST_RAMSEY_COMPARISON.md)。原文基线为三、四、五段矩形脉冲，经遗传搜索再做梯度优化。原文没有给出最终参数、搜索边界和预算。蓝色虚线 DRAG 与灰色神经脉冲阈值不计入本次比较。

本地使用等长分段、总时长 60 ns，幅度 [0,3]，相位 [−π,π]。前期搜索按三种段数和种子 17、29、43 各做一次差分进化，最多 1000 代，种群倍数 15，随后 L-BFGS-B 最多 2000 次。按 δ∈[−0.8,1.1] 的 65 点平均损失 c_z²+(c₀−1/√2)² 选择，沿用三段 17、四段 17、五段 29，不按本次误差改选。

封闭两能级模型，归一化总时长 2π，δ=0.06×频率（MHz）。旋转系 H=(A cosφ σₓ+A sinφ σᵧ−δσ_z)/2。解析指数逐段左乘，前后各乘 Rz(δπ)。对 U Z(β) U，转移振幅是两个相位相反的项之和，最大概率为 (|U₁₀U₀₀|+|U₁₁U₁₀|)²。用此前读出的本地分量独立复核，s=c₀²+c_z²，要求与 4s(1−s) 的最大绝对差不超过 10⁻¹²。

## 读图与计分

每种方案固定 −22 至 49 MHz 的整数频点。按下图横轴，0 MHz 在 151.552 pt，每 10 MHz 为 26.5325 pt。概率 1 和 0.95 在 SVG 纵坐标 144.859 和 201.692 pt。每条实色笔画为填充轮廓。把弯折的贝塞尔曲线分成横坐标单调的段，在指定横坐标求交。合并相同的交点，要求有两个不同边界且都在纵轴图框内。缺失或裁切时两格均空，不连线填补空隙。

主判据为仿真值落入原图笔画的完整闭区间，差值取仿真减区间中点，不增加容差。笔画上沿偶尔超过 1，保留绘图边界，不作物理概率解释。没有完整读数的行仍保留本地值。上半图的 c₀ 和 c_z 各允许原半线宽，传播所得的概率区间与下半图是否相交单列。两图相容不能代替本地波形达标。

## 复算

在 control 目录使用 Python 3.11 标准库。重新读图需要正式版 PDF 和 Poppler，绘图另需 Matplotlib。

```sh
python3 -B scripts/robust_lower.py --output replay/lower/metrics.json
python3 -B -m unittest discover -s tests -p 'test_*robust_lower.py'
python3 -B scripts/plot_robust_lower.py replay/lower/comparison.csv replay/lower/comparison.png
python3 -B scripts/read_robust_lower.py "$PDF" --output replay/lower/reference.csv
cmp replay/lower/reference.csv results/robust-lower-20261215/reference.csv
```
