# Eisert 等纳米机械振子阵列纠缠：非绝热开关与传播对照

**部分复现。** [12 月 26 日的逐点重算](EISERT_SWITCH_COMPARISON.md)取代下列旧的纵轴、温度和阈值解释。图 1 无损曲线通过 2,695/2,700 点，按共同纵轴比例推断可通过全部。图 2 取第一个局部峰通过 0/100。c=0.1 的无限链在 n=504 仍有 0.000002091 的正峰。温度项不能在频率单位未定时直接忽略。直接耦合无损双振子得 ln(3)，并没有检验原文指定的热库条件。

## 12 月 25 日的旧读数与错误来源

保留原计算记录以便复查。无损图误用了有损图的坐标，且以自然对数比较原图。下列数字只供追溯。

从 arXiv 源文件解码四个 MATLAB 矢量图（Circulant/Open/CirculantNoisy/OpenNoisy.eps，SHA 校验）。正式发表图是**填充面积图**：每族从零基线填到 E_N(t)（折线沿上边缘前进、沿零基线返回，下边缘恒为零；曾判为负下边缘的带是文本顺序解析的伪影）。折线段按 PostScript 宏 `/MP {3 1 roll moveto 1 sub {rlineto} repeat}` 的栈语义（LIFO）解析——文本顺序会让周期链 E_N 在 t=0.1 就非零，违反因果（传播时间 t₀>0），据此判定 LIFO 为正确顺序。每族取最长折线，上边缘作为 E_N(t) 曲线。数字化峰值：

- 图 1（无损）：周期 0.2189/0.1684/0.0781，开链 0.2169/0.1601/0.0831（c=0.3/0.2/0.1）。
- 图 3（Q=10³，5 GHz，10 mK）：周期 0.2113/0.1482/0.0367，开链 0.2080/0.1378/0.0428。

**旧解释，仅适用于普通频率**：5 GHz、10 mK 时 ℏω/kT=24.00，n̄=3.8×10⁻¹¹（2 GHz 时也仅 6.8×10⁻⁵）。在马尔可夫参考模型内，图 3 的衰减实际只由 Q 决定。

**旧马尔可夫零温参考，按自然对数计算**（能量耗散率 κ=1/Q，Lyapunov 协方差演化，q/p 两块同阻尼 −κ/2、扩散 κI，真空稳态）：周期 c=0.3/0.2/0.1 峰 0.1811/0.1377/0.0649，开链 0.1811/0.1328/0.0675。与数字化图 3 峰逐一比较：c=0.3 低 14.3%/12.9%，c=0.2 低 7.1%/3.6%，c=0.1 高 76.8%/57.5%——量级一致但非逐点吻合，c=0.1 的窗口受限峰在参考里更高。

**不能按原文补齐的原因**：(1) 热库只描述为每振子挂 M 个 Ohmic 模式、耦合 ζ 按能量耗散率=1/Q 选取，M、截断 Λ、ζ(Q) 标定与实现方式均未给出（源文件内部注记是另一配置：Q=10⁴、20 振子、ζ=8×10⁻⁶）；(2) 图注声明时间轴可重标。按缺条件登记，不作论文差异论。提取曲线存 [eps-curves.json](results/eisert-nems-entanglement-20261220/eps-curves.json)，参考值在 metrics.json 的 fig3_assessment。

## 原文和比较范围

[Towards Quantum Entanglement in Nanoelectromechanical Devices](https://arxiv.org/abs/quant-ph/0311113)，Physical Review Letters 93, 190402 (2004)，arXiv:quant-ph/0311113。哈密顿量与简正模方程、图 1–3。

原文目标包括图 1 N=8 周期/开链三档 c 的纠缠曲线，图 2 t'<1 无损与慢开关下降，双振子 c=0.4 对数负性 >0.6。

振子链协方差演化与部分转置。按所列参数和取点计算。无模型训练。对照条件和容差沿用[原协议](results/eisert-nems-entanglement-20261220/protocol.md)。

以 q₁,…,qₙ,p₁,…,pₙ 存储时，必须先选出 qᵢ,pᵢ,qⱼ,pⱼ，再用按振子分块的不变量。独立压缩态的对数负性应为零。

[本次图](results/eisert-nems-entanglement-20261220/comparison.png) · [逐项数据](results/eisert-nems-entanglement-20261220/comparison.csv) · [计算结果](results/eisert-nems-entanglement-20261220/metrics.json) · [运行记录](results/eisert-nems-entanglement-20261220/run.json)

## 复跑旧计算

在 `directions/control` 下使用 Python 3.11.15、NumPy 1.26.4, SciPy 1.12.0, Matplotlib 3.7.2。运行[脚本](scripts/eisert_nems_entanglement.py)及[测试](tests/test_eisert_nems_entanglement.py)。

~~~sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
.venv/bin/python -B scripts/eisert_nems_entanglement.py --source <arXiv 源目录> --output "$out/metrics.json" --plot
.venv/bin/python -B -m unittest discover -s tests -p test_eisert_nems_entanglement.py
~~~

`--source` 目录需含四个 EPS（Circulant/Open/CirculantNoisy/OpenNoisy.eps，SHA 校验）；提取结果缓存于 [eps-curves.json](results/eisert-nems-entanglement-20261220/eps-curves.json)，无源文件时复用。

2026-12-25 图 3 评估，见上文。2026-12-20 复核。保留[复核前报告](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/EISERT_NEMS_ENTANGLEMENT_COMPARISON.md)与[原始输出](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/results/eisert-nems-entanglement-20261220/metrics.json)用于追溯，旧结论已由本页更新。
