# Gutiérrez 等的逐门噪声与 Steane 码伪阈值

**部分复现，含推断设置，作者未确认。** 相干 Z 旋转经过带噪纠错，平均失真从二次变为四次，距离从一次变为三次。独立算出的两个伪阈值相差 5.51 倍，原表相差 5.03 倍。绝对值均超差。按下述门位置和整轮重测规则，仅重排六个稳定子不能让表 VI 三个主要系数同时达标。

[原文 v1](https://arxiv.org/abs/1605.03604v1) · [引文 19 的图 1 和图 2(b)](https://arxiv.org/pdf/1501.00068v2#page=5) · [续算判据](results/gutierrez-cat-20261226/protocol.md) · [表 VI、VII、XII 逐格比较](results/gutierrez-cat-20261226/comparisons.csv) · [汇总](results/gutierrez-cat-20261226/metrics.json) · [运行记录](results/gutierrez-cat-20261226/run.json)

## 从引文还原纠错电路

旧程序只在数据位和六个辅助位各转一次，缺少逐门噪声和重测，旧系数 3.499、10.123 留作简化参照。按原文第 II 节引用的 Gutiérrez 与 Brown 前作 1501.00068v2 第 IV 节，七个数据位各经历一次噪声，完美制备四比特猫态，每个控制位在受控门前、后各受一次噪声，四个数据目标各在受控门后受一次。测量猫态的 X 奇偶。首轮和第二轮不一致时采用第三轮结果，末尾再做一次完美纠错。

主比较把每轮视为六位综合征，顺序 X₀X₁X₂Z₀Z₁Z₂，支撑集沿用[旧脚本](scripts/gutierrez_pseudo_thresholds.py)。Z 校验用受控 Z。纠正记在 Pauli 帧上，不另加纠正门和空闲噪声。这些细节原文未写全。查题名、作者和 GitHub 未找到这次原程序。后作 [Bacon–Shor 项目的 Steane 分支](https://github.com/guesar2/bacon_shor_steane_ec/blob/9c9a67c57e4b5df807df71db548ea666ce91e586/chp/correction.py#L1525-L1543)也按 X、Z 分组，只作顺序参照，未使用其采样器。

噪声限于 I、Z 两项。七位 Z 串模去三个 Z 稳定子后，保留三位综合征和重量奇偶，共 16 类。用 16×16 密度矩阵保留相干项。Z 校验的错误报告可触发重测，误报引起的 X 帧由最后一轮完美纠错消去。对同一最终综合征，X 纠正与 Z 串交换产生的相位相同，因此可对 Z 校验记录求和。另在 128 维数据态上直接作用校验算符并分支解码，在 0.005、0.03、0.061、0.17 rad 四档与上法逐元之差不超过 10⁻¹²。

## 表 VI 和 VII 的低角度极限

**标度支持，系数未复现。** 归一化基为 I/√2、Z/√2。表中 χ 的非对角列取 Im χᵢ𝓏 的三次项。对角项是 χ𝓏𝓏。括号内为本次减原文。原文尝试多项式拟合，未给全套角度与拟合候选。本次取 0.0004 rad 起连续减半四档，以最后两档消去首项偏差，[保留各档](results/gutierrez-cat-20261226/leading.csv)。系数容差沿用 5%。

| 信道 | 非对角原文 | 实算（差） | 对角幂 | 对角原文 | 实算（差） |
|---|---:|---:|---:|---:|---:|
| RZC | 558 | 168（−390） | 4 | 7870 | 4067.125（−3802.875） |
| PCa | 0 | 0（0） | 4 | 206 | 294.875（+88.875） |
| PCw | 0 | 0（0） | 2 | 824 | 1179.503（+355.503） |
| CMCa | 69.7 | 21.000（−48.700） | 2 | 206 | 294.875（+88.875） |
| CMCw | 197 | 59.397（−137.603） | 2 | 412 | 589.751（+177.751） |

在未归一化 Pauli 基记 Z 的权重为 b，I、Z 交叉项为 ih。物理 RZC 的 b=sin²(θ/2)，h=sin(θ)/2。PCa 仅去掉交叉项，PCw 的 Z 概率为 sin(θ/2)。CMC 取恒等和正相位门的混合，b=h。无约束时二者取物理 (b+h)/2，有逐态迹距离约束时取 sin(θ/2)/√2。这是根据表 VI 及物理层拟合目标推断的有限角延拓，未重做作者的全 Clifford 加测量优化。

该类信道在纯输入上的平均失真为 2b/3，标准差为 2b/√45。半钻石范数 D=√(b²+h²)，平均迹距离为 πD/4，标准差为 D√(2/3−π²/16)。因为相干元统一乘一个复数，等幅输入达到距离上界。这里用球面解析平均，作者还使用过 150 个均匀输入。表 VII 逻辑 RZC 的失真、平均迹距离和半钻石范数首项系数原文分别为 2600、214、273，实算 1355.71、65.97、84，差 −1244.29、−148.03、−189。五种信道全部均值与标准差见逐格表。PCa 的物理失真保持不变，逻辑四次项却只有 RZC 的约 7.25%，低估方向符合。逻辑距离随平均失真的幂从物理层的 1/2 变为 3/4，与结论一致。

## 为什么只改顺序不够

在小角极限，单个 Z 故障对后续奇偶结果的影响可用二进制串表示。一次故障占一个位置，三轮最多 7+3×6×12=223 个位置。仅在前两轮报告不同的分支才允许第三轮故障。按所有实际测量记录和末轮综合征分组，设每组导致逻辑 Z 的双故障数为 m。PCa 四次系数是 Σm/8，相干旋转则是 Σm²/8。同一测量分支内必须先相加振幅。主顺序给出 2359/8 和 32537/8。单故障与双故障振幅交叉项共 1008，零故障与三故障交叉项共 336，故非对角系数为 (1008−336)/4=168。四种次序与逐门计算分别对应，误差在 10⁻⁷ 相对量级内。

三轮保持相同次序。共同置换三个校验行只重命名七个数据位，故固定三条 X 校验相对次序，六个稳定子的 720 种排列归为 [120 类](results/gutierrez-cat-20261226/schedules.csv)。RZC 非对角系数范围 130–176.5，0 类进窗。对角 3957.625–9083.75，4 类进窗。PCa 对角 294.875–448.625，0 类进窗。放宽为 X 和 Z 各自重试，先完成 Z 组再做 X 组时三值约 315.5、4500.63、222.125，反序约 305.5、4024.63、180.125。分组比较不计入上述排列。尚不能排除其他噪声位置、纠正门、校验线路和重试约定。

## 表 XII 与图 5、6

**阈值顺序和指标依赖得到支持，数值未全部通过。** 下表单位为毫弧度，均与真实物理 RZC 比。平均迹距离和半钻石范数只差同一常数倍，故两列交点重合。用完整有限角信道从 10⁻⁵ 至 0.35 rad 扫 68 个对数等距端点，在首个异号区间求根。[区间及残差](results/gutierrez-cat-20261226/roots.csv)中，零表示小角极限逻辑失真已经更高。表 XII 的三列共 15 格，按 10% 通过 5 格，含三个零。

| 逻辑信道 | 失真原文 | 实算（差） | 两种距离原文 | 实算（差） |
|---|---:|---:|---:|---:|
| RZC | 7.92 | 11.016（+3.096） | 39.8 | 60.673（+20.873） |
| PCa | 49.5 | 41.524（−7.976） | 170 | 169.330（−0.670） |
| PCw | 0 | 0（0） | 1.22 | 0.862（−0.358） |
| CMCa | 0 | 0（0） | 4.84 | 3.482（−1.358） |
| CMCw | 0 | 0（0） | 2.40 | 1.731（−0.669） |

[原图全部三档](results/gutierrez-cat-20261226/figures.csv)为 θ/2π=10⁻⁴、10⁻³、10⁻²。图 6 最后一档归一化失真原图 75.596，本次 33.475，差 −42.121。归一化距离原图 2.687，本次 1.090，差 −1.597。图 5 与图 6 分别按原 PDF 对数轴上的折线求交，都得到失真 7.871、距离 39.106，较表 XII 低 0.049 和 0.694。将本次实算也按三档连线得到 11.013 和 60.440，仍超差。读图交点只核对原图和表的一致性，未当作独立仿真结果。

尚未补齐 ADC、Pol、RHC、DC 的带噪电路及表 X、XI、XIII。图 3、4 未逐点比。现有差异限于上述实现，作者实际采用的门表仍未确认。

## 复跑逐门对照

Python 3.11.15、NumPy 1.26.4、SciPy 1.12.0。在本目录运行[脚本](scripts/gutierrez_cat.py)和[测试](tests/test_gutierrez_cat.py)。默认从 figures.csv 读原始点。也可解开 [v1 源包](https://arxiv.org/src/1605.03604v1)，追加 `--pdf-dir 目录` 从两份 Veusz PDF 提取原始顶点，图上数据不参与门模拟。

~~~sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
out=$(mktemp -d)
.venv/bin/python -B -W error::RuntimeWarning scripts/gutierrez_cat.py --output "$out/metrics.json"
.venv/bin/python -B -W error::RuntimeWarning -m unittest discover -s tests -p 'test_gutierrez*.py'
~~~

## 12 月 20 日简化参照

以下为旧结果。逐门电路及独立交点的后续进展见上文。

**部分复现**　已修正 Pol π/8 和距离计算。单层数据与辅助比特旋转得到逻辑系数 3.499、10.123，表 VI 为 558、7870，相对差 99.37%、99.87%。

超过 5%。缺逐门噪声纠错电路。表中系数推算的交点单列，独立伪阈值留空。

### 原文和比较范围

[Errors and pseudo-thresholds for incoherent and coherent noise](https://arxiv.org/abs/1605.03604)，arXiv:1605.03604v1 (2016)。式 (1)–(7)、表 I–XIII、图 1–6。

原文目标包括表 II–IX 物理/逻辑 chi 矩阵与误差度量、表 X–XIII 一级伪阈值、图 5–6 标度律。

物理噪声信道与 Steane 码逻辑误差。按所列参数和取点计算。无模型训练。对照条件和容差沿用[原协议](results/gutierrez-pseudo-thresholds-20261220/protocol.md)。

把物理信道、简化的一层纠错、按发表系数估算的交点分开。最后一项使用论文输入，无法独立检验同一张阈值表。

[本次图](results/gutierrez-pseudo-thresholds-20261220/comparison.png) · [逐项数据](results/gutierrez-pseudo-thresholds-20261220/comparison.csv) · [计算结果](results/gutierrez-pseudo-thresholds-20261220/metrics.json) · [运行记录](results/gutierrez-pseudo-thresholds-20261220/run.json)

### 复跑

在 `directions/qec` 下使用 Python 3.11.15、NumPy 1.26.4, SciPy 1.12.0, Matplotlib 3.9.4。运行[脚本](scripts/gutierrez_pseudo_thresholds.py)及[测试](tests/test_gutierrez_pseudo_thresholds.py)。

~~~sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
out=$(mktemp -d)
.venv/bin/python -B scripts/gutierrez_pseudo_thresholds.py --output "$out/metrics.json" --plot
.venv/bin/python -B -m unittest discover -s tests -p test_gutierrez_pseudo_thresholds.py
~~~

2026-12-20 复核。保留[复核前报告](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/qec/GUTIERREZ_PSEUDO_THRESHOLDS_COMPARISON.md)与[原始输出](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/qec/results/gutierrez-pseudo-thresholds-20261220/metrics.json)用于追溯，旧结论已由本页更新。
