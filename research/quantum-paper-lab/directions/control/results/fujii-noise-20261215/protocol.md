# 图 10 条件与复算

来源见[图 5 的检索记录](../../FUJII_RESERVOIR_COMPARISON.md)及[原文第 IV 节和图 10](https://arxiv.org/pdf/1602.08159v2#page=13)。全连接五自旋、J/Δ=1，τΔ 取 0.5、1、2、4。20 组系统沿用基础种子 160208159 及相同输入。每段演化记录 50 个不改变状态的时刻，从中等距取 V=1、2、5、10、25、50。对 (1+Z)/2 加独立零均值高斯噪声，不裁剪。外加噪声的随机流由基础种子、实例号、10 和间隔序号派生。不同噪声档和不同 V 共享对应读出上的标准正态数。

每组洗出 1000 步、训练 3000 步、测试 1000 步。SVD 最小二乘相对截断 10⁻¹⁵。对每个任务汇总 d=0 至 500 的预测相关系数平方，各减去 d=500 的背景。PC 去 d=0 仅改变求和。保留全部实例和全部参数，计算均值与样本标准差。每轴容差为 3√(SD图²+SD仿真²)/√20 加读图量，STM 加 0.02、PC 加 0.005。原图由 Poppler 26.06 的矢量图读取，刻度和方标分别变换，横向取半宽、纵向用上侧误差棒，避开下侧截断。配对数是偏宽松的分布诊断，不能替代逐参数比较。

在 control 目录用 Python 3.11 标准库复算。制图用 Matplotlib 3.9.4。

```sh
r=results/fujii-noise-20261215
python3 -B scripts/fujii_noise.py --reference "$r/reference.csv" --trials "$r/trials.json" --output replay/noise/metrics.json
python3 -B scripts/plot_fujii_noise.py replay/noise/comparison.csv replay/noise/comparison.png
python3 -B -m unittest discover -s tests -p test_fujii_noise.py
```

从 PDF 重读与数值重跑另需 pdftocairo、NumPy 1.26.4 和 SciPy 1.12.0。PDF 指向 arXiv v2，脚本先核对 SHA-256。

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
python3 -B scripts/read_fujii_noise.py "$PDF" replay/noise/reference.csv
python3 -B scripts/fujii_noise.py --reference replay/noise/reference.csv --simulate --workers 4 --output replay/noise/new/metrics.json
```
