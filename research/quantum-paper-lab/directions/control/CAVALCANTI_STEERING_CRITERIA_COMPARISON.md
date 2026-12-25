# Cavalcanti、Jones、Wiseman 与 Reid：EPR 导引的实验判据

**完整复现**　式 (74) 按 (1+4n)/(4√(n(1+n))) 计算，n=1 得 0.883883。式 (64) 在 μ=0.65 的比值由 1.30 改为 0.919239。式 (57)、(66) 独立求根均为 0.577350。图 2 三条边界按 arXiv 源文件栅格数字化逐点对照，全部落在解析曲线的 ±4 像素带内。

## 原文和比较范围

[Experimental criteria for steering and the Einstein-Podolsky-Rosen paradox](https://arxiv.org/abs/0907.1109)，Physical Review A 80, 032112 (2009)，arXiv:0907.1109v2。式 (39)、(57)、(64)、(66)、(69)–(78)，图 2。

原文目标包括式 (39)、(57)、(64)、(66)、(69)–(78)，图 2。

EPR 导引的协方差边界和 Werner 阈值。按所列参数和取点计算。无模型训练。对照条件和容差沿用[原协议](results/cavalcanti-steering-criteria-20261220/protocol.md)。

## 图 2 对照（2026-12-25 补齐）

arXiv 源文件 `2-CV_mu.eps` 是 GIMP 导出的 704×561 RGB 栅格（纯黑/红/绿/蓝四色，无抗锯齿），按行内嵌 ASCII85+RunLengthDecode 串。解码后按框内向内刻度定标（x 轴 n̄∈[0,5] 六刻度 73/197/321/445/569/694 像素，y 轴 μ∈[0,1] 十一刻度，线性拟合最大残差 0.48/0.68 像素，不足 1 像素）。

三条曲线按颜色提取，逐列把同色像素按 ≤2 像素间隙聚成色段取中心，与实算解析式比较：每个色段中心须落在"解析曲线在 x±3 像素窗口内的行值带 ±4 像素"之内（窗口带处理原点附近近竖直的笔画，带 clamp 到图框以处理红线顶端被框裁剪的发散段；触顶框的色段跳过并计数，红线 3 段，均属 n̄→0 发散裁剪，绿/蓝 0 段）。结果：

- 加性导引（红实线，式 74 μ=(1+4n)/(4√(n(1+n)))）：603/603 段通过；
- 纠缠边界（绿点线，式 71 μ=√(n/(1+n))）：455/455 段通过；
- EPR-Reid 导引（蓝虚线，式 77 μ=√((1+2n)/(2(1+n)))）：381/381 段通过。

线型与图注一致（实线/点线/虚线），近端行为一致（蓝线起自 μ=1/√2≈0.707，红线在 n̄→0 发散上触框，绿线末端 0.913 与式 71 在 n̄=5 的值一致）。图中红线最低点 μ≈0.866 位于 n̄=0.5，与实算最小值 (add 在 n=0.5 取 3/(2√3)=0.866025) 一致。判定对相近错误公式有判别力：把红线换成式 77、绿线换成 2n/(1+2n)、蓝线换成式 74 重跑，分别 166/603、306/455、132/381 段失败。无源文件时判定从缓存提取点用当前容差与覆盖数重算，收紧判据不会沿用旧的通过结论。

## 复跑

在 `directions/control` 下使用 Python 3.11.15、NumPy 1.26.4, SciPy 1.12.0, Matplotlib 3.7.2。运行[脚本](scripts/cavalcanti_steering_criteria.py)及[测试](tests/test_cavalcanti_epr_steering.py)。

~~~sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
.venv/bin/python -B scripts/cavalcanti_steering_criteria.py --source <arXiv 源目录> --output "$out/metrics.json" --plot
.venv/bin/python -B -m unittest discover -s tests -p test_cavalcanti_epr_steering.py
~~~

图 2 的解析提取结果缓存于 [fig2-eps.json](results/cavalcanti-steering-criteria-20261220/fig2-eps.json)，无源文件时直接复用。`--source` 目录需含 `2-CV_mu.eps`（sha256 校验）。

2026-12-20 复核。保留[复核前报告](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/CAVALCANTI_STEERING_CRITERIA_COMPARISON.md)与[原始输出](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/results/cavalcanti-steering-criteria-20261220/metrics.json)用于追溯，旧结论已由本页更新。
