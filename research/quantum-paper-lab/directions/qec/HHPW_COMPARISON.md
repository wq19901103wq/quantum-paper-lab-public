# HHPW 低空间开销魔态蒸馏：九种协议与内码对照

**部分复现**　九种协议的首项系数为 45、35、35、7272、1411、3888、2541、1428、48645。按原表两位有效数字符合 9/9。Steane 四档各 2 万次，含 θ=0.4。

距离、单位输出 T 成本与输出数三列来自原表，未独立推导。协议 20 的内码构造含推断，作者未确认，不能按显示精度处理。

## 原文和比较范围

[Magic State Distillation with Low Space Overhead and Optimal Asymptotic Input/Output Rate](https://arxiv.org/abs/1703.07847)，arXiv:1703.07847v3；Quantum Information & Computation 17, 1–30 (2018)。第 II–III 节协议、第 VI 节数值模拟与图 1 附表、附录 Specific Small Inner and Outer Codes 与 Coincidence among protocols。

原文目标包括图 1 附表九种协议的 d、n_T/n_out、n_out 与首项系数 C（45, 35, 35, 7.3e3, 1.4e3, 3.9e3, 2.5e3, 1.4e3, 49e3）。

蒸馏内码的低权错误枚举与 Steane 态矢量抽样。按脚本所列种子和样本数计算，未按结果筛选。无模型训练。对照条件和容差沿用[原协议](results/hhpw-protocols-20261219/protocol.md)。

表中只有 C 列用于比较实算值。前三列是原文给出的协议规格。四个采样点均列入报告，有限错误率下还要看高阶项。

## 主表对照

误差模型为旋转约定 $T=e^{-i\pi Y/8}$、$H=TZT^\dagger$ 下的独立 $Y$ 错误，理想 Clifford 门，后选择所有综合征与辅助比特测量为 $+1$。多输出协议报告整块输出错误概率 $\epsilon_{\rm out}=C\epsilon_{\rm in}^d$。差值为本次未舍入值减原文印数。

| 协议（内码） | $d$ | $n_T/n_{\rm out}$ | $n_{\rm out}$ | 原文 $C$ | 本次枚举 $C$ | 本次两位有效数字 | 差值（未舍入） | 结果 |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| ``4``（`[[4,2,2]]`） | 2 | 9 | 2 | 45 | 45 | 45 | 0 | 通过 |
| ``7``（Steane `[[7,1,3]]`） | 3 | 15 | 1 | 35 | 35 | 35 | 0 | 通过 |
| ``15``（Bravyi–Kitaev 15-to-1） | 3 | 15 | 1 | 35 | 35 | 35 | 0 | 通过 |
| ``16``（前置 `[[4,2,2]]` + `[[16,6,4]]`） | 4 | 41 | 6 | $7.3\times10^3$ | 7,272 | 7,300 | −28 | 通过 |
| ``17``（前置 Steane + `[[17,1,5]]`） | 5 | 49 | 1 | $1.4\times10^3$ | 1,411 | 1,400 | +11 | 通过 |
| ``20``（前置 `[[4,2,2]]` + `[[16,2,4]]`） | 4 | 41 | 6 | $3.9\times10^3$ | 3,888 | 3,900 | −12 | 通过（推断附加校验） |
| ``21``（前置 Steane + `[[21,3,5]]`） | 5 | 29 | 3 | $2.5\times10^3$ | 2,541 | 2,500 | +41 | 通过 |
| ``22``（`[[21,3,5]]` + 四比特外码） | 5 | 43 | 4 | $1.4\times10^3$ | 1,428 | 1,400 | +28 | 通过 |
| ``23``（前置 ``17`` + `[[23,1,7]]` Golay） | 7 | 95 | 1 | $49\times10^3$ | 48,645 | 49,000 | −355 | 通过 |

## 内码重量枚举与推导

从附录稳定子矩阵直接构造各 CSS 码，枚举满足 $Se^T=0$ 的最低重量非平凡逻辑算符：

- **Steane `[[7,1,3]]`**：7 个重量 3 逻辑 $Y$ 算符（Fano 平面七条线）。每个支撑在 $T$、$T^\dagger$ 两层各有 $2^3=8$ 种时间分配，其中偶数个前层错误（$\binom30+\binom32=4$ 种）不翻转辅助比特；另有 7 种“输入错误 + 同一比特两层各错一次”的模式（数据端 $Y^2=I$ 相消但翻转辅助比特，恰好掩盖输入错误）。合计 $7\times4+7=35$，与原文附录“Coincidence among protocols”一致。
- **Bravyi–Kitaev `[[15,1,3]]`**：复用 `bravyi_kitaev.py` 的精确投影，三次项系数为 35。
- **颜色码 `[[17,1,5]]`**：重量 5 逻辑算符 51 个，每个有 $2^4=16$ 种通过检查的时间分配；前置 Steane 的 35 种错误与 17 个物理位置组合。合计 $51\times16+35\times17=1411$，与原文附录给出的解析式一致。
- **`[[16,6,4]]`（经典 Hadamard 码 $[16,5,8]$）**：对偶空间有 140 个重量 4 向量，按三对逻辑比特划分为 35 类（每类 4 个）。三个检查阶段的接受后错误贡献分别为 500、724、1044，加上前置 `[[4,2,2]]` 的 2736，得 $2736+2(500+724+1044)=7272$。
- **`[[16,2,4]]`（协议 20）**：原文未逐行列出附加稳定子。取逻辑对 $(1,3)$、$(1,4)$ 的代表元为附加校验（**推断设置，作者未确认**），同一枚举给出 $C=3888$。
- **`[[21,3,5]]` 与 `[[23,1,7]]`**：重量 5 与重量 7 逻辑算符分别为 21 和（Golay 码）253 个。协议 21 得 $21\times16+3\times35\times21=2541$；协议 22 得 $4\times21\times16+4\times21=1428$；协议 23 得 $253\times64+23\times1411=48645$。

## 均匀角度纯态模拟

按原文第 VI 节，每个 $T$ 门角度在 $[\pi/4-\theta,\pi/4+\theta]$ 内均匀采样，对应 $\epsilon_{\rm in}=\frac12-\frac{\sin\theta}{2\theta}$。对 Steane 测量电路（8 量子比特态矢量）每点模拟 20,000 次，随机种子 20261219。

| $\theta$ | $\epsilon_{\rm in}$ | 接受率 | 本次 $\epsilon_{\rm out}$（±3 SE） | $35\epsilon_{\rm in}^3$ | 比值（本次/$35\epsilon_{\rm in}^3$） |
|---:|---:|---:|---:|---:|---:|
| 0.15 | 0.00187289 | 97.22% | $2.3120\times10^{-7}$ ± $1.12\times10^{-8}$ | $2.2994\times10^{-7}$ | 1.0055 |
| 0.20 | 0.00332667 | 95.13% | $1.2915\times10^{-6}$ ± $6.12\times10^{-8}$ | $1.2885\times10^{-6}$ | 1.0023 |
| 0.30 | 0.00746632 | 89.39% | $1.5002\times10^{-5}$ ± $6.97\times10^{-7}$ | $1.4568\times10^{-5}$ | 1.0298 |
| 0.40 | 0.01322707 | 81.92% | $8.5450\times10^{-5}$ ± $3.74\times10^{-6}$ | $8.0995\times10^{-5}$ | 1.0550 |

各点给出相对首项的比值。θ=0.4 时相对首项高约 5.5%，含四次项的预测为 8.42092×10⁻⁵。

[本次图](results/hhpw-protocols-20261219/comparison.png) · [逐项数据](results/hhpw-protocols-20261219/comparison.csv) · [计算结果](results/hhpw-protocols-20261219/metrics.json) · [运行记录](results/hhpw-protocols-20261219/run.json)

## 复跑

在 `directions/qec` 下使用 Python 3.11.15、NumPy 1.26.4, SciPy 1.12.0, Matplotlib 3.9.4。运行[脚本](scripts/hhpw_protocols.py)及[测试](tests/test_hhpw_protocols.py)。

~~~sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
out=$(mktemp -d)
.venv/bin/python -B scripts/hhpw_protocols.py --output "$out/metrics.json" --plot
.venv/bin/python -B -m unittest discover -s tests -p test_hhpw_protocols.py
~~~

2026-12-20 复核。保留[复核前报告](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/qec/HHPW_COMPARISON.md)与[原始输出](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/qec/results/hhpw-protocols-20261219/metrics.json)用于追溯，旧结论已由本页更新。
