# Boozer 图 13c、14c 的长时延强度关联

**两幅理论曲线均未达标。** 图 13c 的 1,995 个可读点中有 638 个在 0.05 内，图 14c 有 506 个。两个泵浦下的零延迟关联都低于蓝色理论线。扩展到 10 μs 后，重叠时段的计算与[短时延结果](BOOZER_DELAY_COMPARISON.md)逐点一致。

[原文第 16–17 页](https://arxiv.org/pdf/quant-ph/0309133v2#page=16) · [固定条件与允差](results/boozer-long-20261217/protocol.md) · [读数与逐点差值](results/boozer-long-20261217/comparison.csv) · [分组结果](results/boozer-long-20261217/metrics.json) · [运行记录](results/boozer-long-20261217/run.json)

| 面板和泵浦 | 零时延图读数下限至上限 | 本次 | 本次减中点 | 全曲线平均绝对差 | 超过 1 μs 的通过点数 |
|---|---:|---:|---:|---:|---:|
| 13c，0.17 | 0.267344 至 0.333785 | 0.161700 | −0.138864 | 0.144149 | 635/1794 |
| 14c，0.83 | 0.881853 至 0.936621 | 0.240962 | −0.668275 | 0.269829 | 506/1794 |

## 从图注和原始曲线确定比较范围

原文图 13、14 的 a、b 为实验，c、d 为理论。c 横轴为 ±10 μs，d 为 ±1 μs。分别用两端刻度和零点校准横轴，纵轴以底轴和单位虚线定标。c 面板每隔 10 ns 取一次蓝色折线的截面，遇到竖段保留上下界。只有本地值到两端的距离都不超过 0.05 才计入表中，诊断宽度沿用前次约定。每幅图仿真 2,001 点，蓝线到两边各少 3 点，CSV 保留仿真值，图示和判定栏留空。不同面板的像素和时间分辨率不同，不能混在一起解释为独立样本。

## 模型与局限

沿用[双模实现与检索](BOOZER_MODES_COMPARISON.md)。固定相位 π/2，I₄=13，32 个原子态和两个各三维的腔模。对两路漏光求和，归一化条件态后传播主方程，按式 (17) 与原文 σ=5 ns 的高斯核计算强度关联。两次求积间距 0.5 ns 和 1 ns，最大差值小于 1.42×10⁻⁸，条件态迹误差小于 1.9×10⁻¹³。原文使用量子跳跃模拟，未找到逐次记录和采样预算。这里算固定模型的期望，采用均匀 0.75 G 和零失谐。时间积分收敛不能确认场分布、驱动和运动条件。

## 复跑

在 control 目录采用 Python 3.11、NumPy 1.26.4、SciPy 1.12.0。默认读取两档泵浦的归档值，加 --simulate 重新求解。用 Poppler 26.06.0 的 pdftocairo -svg 分别将论文 v2 的第 16、17 页导为 p16.svg 和 p17.svg，传入 --extract 加目录名可重新读图并与归档对照。

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
.deps/bk98/bin/python -B scripts/boozer_long.py --output replay/boozer-long/metrics.json
.deps/bk98/bin/python -B scripts/boozer_long.py --simulate --output replay/boozer-long-fresh/metrics.json
.deps/bk98/bin/python -B -m unittest discover -s tests -p test_boozer_long.py
```
