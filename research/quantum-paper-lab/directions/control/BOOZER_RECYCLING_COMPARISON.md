# Boozer 等图 12 的四能级激光模型

**正文参数下，90 个理论曲线顶点仅两个零泵浦点吻合。最大绝对差为 0.003752，改用图注通道后升至 0.103178。**

[计算约定](results/boozer-recycling-20261215/protocol.md) · [逐点差值](results/boozer-recycling-20261215/comparison.csv) · [完整指标](results/boozer-recycling-20261215/metrics.json) · [运行记录](results/boozer-recycling-20261215/run.json) · [程序](scripts/boozer_recycling.py) · [测试](tests/test_boozer_recycling.py)

## 对照条件

[正文第 14 页和图 12a、12b](https://arxiv.org/pdf/quant-ph/0309133v2#page=14)。共振四能级主方程，腔长比例 f=1，g、γ、κ 除以 2π 后分别为 16、2.6、4.2 MHz。各点固定 I₄=13，I₃=9xI₄/7。正文 γ₃₄ 降至原值的 0.07，按 e₄→g₃ 计算。另列图注 γ₄₃ 对应的 e₃→g₄，以及两者在 κ/(2π)=4.0 MHz 下的敏感性。不拟合强度，不选优。

对照理论线全部顶点，排除实验点及误差棒。主指标为腔内平均光子数，纵轴满幅的 2% 即约 0.000118024 为绝对容差。用最高光子数 8 求稳态，升至 10 时绝对变化须不超过 10⁻⁶，另核对迹、正性、厄米性、稳态残差与通量。没有训练或另设经验基线。

复用[原论文代码检索与基线](BOOZER_LASER_COMPARISON.md)、[腔长对照](BOOZER_SCALING_COMPARISON.md)及[稳态求解器](scripts/boozer_laser.py)。沿用跃迁项 2LρL†−L†Lρ−ρL†L。只修改指定的衰减率，其他分支不重标定。图 12c–f、13、14 的多能级仿真尚未完成。

## 哪些差距来自衰减通道

![正文衰减通道下两种泵浦范围的光子数对照](results/boozer-recycling-20261215/comparison.png)

| 改动通道 | κ/(2π) MHz | 符合数 | 偏差最大处的 x | 论文 | 仿真 | 差值 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 正文 e₄→g₃ | 4.2 | 2/90 | 0.849668 | 0.00450138 | 0.00825386 | +0.00375247 |
| 正文 e₄→g₃ | 4.0 | 2/90 | 0.849668 | 0.00450138 | 0.00864728 | +0.00414590 |
| 图注 e₃→g₄ | 4.2 | 2/90 | 1.449772 | 0.00446635 | 0.10764409 | +0.10317774 |
| 图注 e₃→g₄ | 4.0 | 2/90 | 1.449772 | 0.00446635 | 0.11265674 | +0.10819038 |

四组共 360 项均通过物理和截断检查。两种截断的平均光子数在所用精度下相同，截断 8 时最大稳态残差低于 6×10⁻¹⁶。两幅图在 x=0 各有一个重合点。非零泵浦下的差距仍未解释，不能用改换下标或改变腔衰减率解决。

[原图坐标](results/boozer-recycling-20261215/reference.csv)来自 PDF 第 15 页的两条浅蓝色实线，各有 46 和 44 个顶点。纵轴在原矢量坐标 6009.492188 和 7152.5 分别为 0 和 0.005。横轴按两个面板的 0 至 0.4 和 0 至 2 刻度分别定标，保留超过最后一个主刻度的线段。

## 复跑

在本方向目录用 Python 3.11 运行。主计算只用标准库。

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
python3 -m unittest discover -s tests -p 'test_boozer_recycling.py'
python3 scripts/boozer_recycling.py --output replay/boozer-recycling/metrics.json
```

如需独立读图，准备上述版本的 paper.pdf，SHA256 为 `606eff2af703b48f3bee8d4f081348556a9a6d54d6ea701c2f677ae7a6563f8b`。使用 Poppler 26.06 和[读图程序](scripts/read_boozer_recycling.py)，与归档比较。用 Matplotlib 运行[绘图程序](scripts/plot_timer_recycling.py)。

```sh
pdftocairo -svg -f 15 -l 15 paper.pdf page.svg
python3 scripts/read_boozer_recycling.py page.svg replay/boozer-recycling/reference.csv
cmp replay/boozer-recycling/reference.csv results/boozer-recycling-20261215/reference.csv
python3 scripts/plot_timer_recycling.py replay/boozer-recycling/comparison.csv replay/boozer-recycling/comparison.png
```
