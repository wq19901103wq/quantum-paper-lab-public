# Fujii 与 Nakajima 图 14 的 ESN 对照

依据 [v2 第 IV A 节与附录第 4 节、图 14](https://arxiv.org/pdf/1602.08159v2#page=17)。固定输入权重与内部权重独立均匀分布于 [−1,1]，按谱半径缩放内部矩阵。初态取零。每步对前态的线性变换和当前输入加权和取 tanh。I 将 0 映为 −1，II 直接输入 0 和 1。两种编码对应的任务标签均使用原二进制序列。沿用图 5、10 的 5,000 步随机比特，洗出 1,000、训练 3,000、测试 1,000。读出为包含常数项的 SVD 最小二乘，相对截断 10⁻¹⁵。

固定 10、20、30、50、100、200、300、500 个节点，两种编码。原图每条路径有 40 个方标，图注给范围 0.05 至 2.00，按等步长 0.05 解释点序。每点 100 份随机网络，全数纳入。使用 NumPy default_rng 与种子 160208159，以实例号派生输入，再按规模和实例号派生独立权重。每个规模与实例的同一网络在不同谱半径、输入编码下配对。不同规模共享输入。按样本标准差重建误差棒。原文未给权重、输入、具体步距和初态。

主指标为测试预测与目标的相关系数平方。STM 目标是延迟比特，PC 为当前至延迟位的奇偶值，分别将 d=0…500 的每项减去 d=500 的值再求和。沿用[图 10 的对照规则](../fujii-noise-20261215/protocol.md)，改用图 14 的 100 个独立样本。两个轴分别要求 |差| ≤ 3 hypot(原图标准差, 仿真标准差)/√100 + 读图余量。STM 余量 0.02，PC 余量 0.005。两个轴同时满足才通过，一个系列全部通过才算系列吻合。不重排点，不筛种子。延续图 10 的诊断，另算 PC 从 d=1 开始的成绩，不替代正文主结果。局部实现只覆盖该 ESN 基线。

## 主结果之后的补充实验

正文方法的 PC 均差为 +0.944，且若干原图标准差只有约 0.01，本地在 0.7 附近。去掉 d=0 后均差变为 −0.043，仍未解释误差棒。由图 5 左栏的横轴提出一个可独立检验的猜想。固定同样 800 个实例，将 STM 只累加 d=0…50，PC 只累加 d=1…10，仍逐项扣除 d=500 的背景。事先只试这一组窗口，不选最佳截止点。沿用原均值容差，同时报告标准差差值的均方根和绝对差中位数。先以每个网络两项 d=500 与主归档相符至 10⁻⁶ 为配对条件。如有不符，单列并追查。这个窗口是本地补充，不更改图 14 的判定。

## 如何复算

在 control 目录用 Python 3.11。随库逐实例归档的顺序为网络规模、实例、编码、谱半径、量。主归档字段见 fields，短窗口最后一轴依次是 STM、PC、STM 背景、PC 背景。重算表格只需 NumPy，绘图还需 Matplotlib。归档重算和测试用 NumPy 1.26.4、SciPy 1.12.0、Matplotlib 3.7.2。

```sh
r=results/fujii-esn-20261215
python3 -B scripts/fujii_esn.py --output replay/esn/metrics.json
python3 -B scripts/plot_fujii_esn.py replay/esn/comparison.csv replay/esn/comparison.png
python3 -B -m unittest discover -s tests -p test_fujii_esn.py
```

从头仿真使用 Python 3.11、NumPy 2.4.6、SciPy 1.17.1、Apple arm64 Accelerate，Poppler 26.06.0 从 PDF 生成 SVG。用独立空目录分别缓存两个实验。仅可在脚本、环境与参数相同的情况下接续中断的实例。内存不足时调低 workers。不同数学库在病态矩阵的奇异值截断处可能产生差异，两批对比须用同一环境。

```sh
export VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
curl -fL https://arxiv.org/pdf/1602.08159v2 -o fujii.pdf
python3 -B scripts/read_fujii_esn.py fujii.pdf replay/esn/reference.csv
python3 -B scripts/simulate_fujii_esn.py --outdir replay/full --workers 7
python3 -B scripts/fujii_esn_window.py --outdir replay/short --workers 7
python3 -B scripts/fujii_esn.py --reference replay/esn/reference.csv --trials replay/full/trials.npz --window replay/short/window.npz --output replay/esn/metrics.json
```
