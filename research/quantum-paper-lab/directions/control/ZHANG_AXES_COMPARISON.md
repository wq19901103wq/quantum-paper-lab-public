# Zhang 图19：共用两轴增益能否同时解释14点？

在图10固定中心读数、两轴使用同一对压缩/反压缩噪声、真空输入条件下，四组光学对照均无全14点共用的非负增益对(gx,gp)。原条件gx=gp=1通过数分别为2/14、8/14、8/14、9/14。图19仍未复现成功。

原文：[PRA 67,033802](https://doi.org/10.1103/PhysRevA.67.033802)，[预印本v1](https://arxiv.org/pdf/quant-ph/0207076v1)，[作者源包](https://arxiv.org/src/quant-ph/0207076v1)，知识索引稳定ID `kimble-publication-bvfk2-97t92`。式(2)(4)位于§II A，图10与图19及§IV D是本轮定位。正式版和v1图19刻度、误差线有变化；数值固定使用v1 EPS归档顶点，未混用版本。离线沿用 [ZHANG_TELEPORT](ZHANG_TELEPORT_COMPARISON.md) 的原文阅读与公开实现检索：未确认作者专用实现。本次使用归档的坐标和阅读记录。

图10归档只有 observed_s/observed_a（实测压缩/反压缩）和 squeezed/anti（理论压缩/反压缩），没有分别标注x/p的两套读数。它们不是x和p各自独立的原值，不能拼成四个轴噪声。图19方块沿实测对、三角沿理论对回推；每一对在两轴复用，是现有模型假设。本轮不构造未知两轴噪声来拟合目标。

原文归一化幅度增益是选定参考面的均值比，单位增益表示输出与输入均值匹配；它不同于裸电子增益及功率增益。沿既有式(4)实现，令a=g xi1、b=rB xi4 xi5 sqrt(alphaV)，Q=1+V为g的二次式。Bob用xi5=alphaV=1，Victor用实际探测效率，两者的单位增益各在自己的参考面定义。式(2)真空均值时为 F=2/sqrt(Qx Qp)；非真空还含均值失配指数，本次排除不能外推至非真空输入。

## 单位增益对照

原图60mW方块F=.6668418073、三角F=.7009896954；原文数值均由v1图19 EPS转换，非原始实验数组。差值为本次减原图，容差仍为 .00407654852225116。

| 参考面/输入可见度 | 方块本次 | 方块差 | 三角本次 | 三角差 | 全14点通过 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Bob/.972 | .6758763558 | +.0090345485 | .7243332273 | +.0233435320 | 2/14 |
| Bob/.990 | .6668926380 | +.0000508308 | .7122112504 | +.0112215550 | 8/14 |
| Victor/.972 | .6671799251 | +.0003381178 | .7127325030 | +.0117428076 | 8/14 |
| Victor/.990 | .6587258072 | −.0081160001 | .7013906569 | +.0004009615 | 9/14 |

全部逐点对照在 [comparison.csv](results/zhang-axes-20261216/comparison.csv)，62行数据、LF。实测圈离线换算单列，4/6通过，不用于选择两轴增益。未把不同组的方块、三角拼成14/14。

## 共用两轴增益扩展

固定每组的输入与光学参数，让所有14点共用(gx,gp)≥0。逐点必要充分条件为：

`4/(Fpaper+tol)^2 ≤ Q(gx) Q(gp) ≤ 4/(Fpaper−tol)^2`。

零泵浦Q(g)=2+A g²，A=2/(xiA² alphaA)>0。由于另一轴Q≥2，任一轴g≥2已经使零点低于目标下界；程序先检查这一尾域不等式。再在[0,2]²上用二次式端点与顶点包围每轴Q，乘积不与目标带相交就排除整盒，否则沿较长边二分。这是连续域包围，不是增益网格或逐点优化。双精度系数及每个边界使用1e−10向外保护，结论是该固定数值模型下的浮点保护区间排除，并非涵盖原文参数不确定性的精确有理证明。

| 固定对照 | 已检查盒数 | 剩余盒 | 全14点共同集合 |
| --- | ---: | ---: | --- |
| Bob/.972 | 263 | 0 | 空 |
| Bob/.990 | 431 | 0 | 空 |
| Victor/.972 | 429 | 0 | 空 |
| Victor/.990 | 875 | 0 | 空 |

未改变增益=1原条件，未引入逐点增益、输入强度或噪声拟合。不同轴增益也不能补足这些固定中心输入下的共同解释。

## 与既有三项研究的关系

[GAIN](ZHANG_GAIN_COMPARISON.md) 的同轴增益是一条gx=gp截线；本轮覆盖整个非负两轴域，但仅真空输入。GAIN中改变共同非真空强度的结果保持原有范围，本轮不覆盖。[COUPLED](ZHANG_COUPLED_COMPARISON.md) 的q,t是共用输入去损耗与Victor效率，并非两轴独立噪声，不能由其无解推断任意两轴模型无解。[INTERVALS](ZHANG_INTERVALS_COMPARISON.md) 在图10读数±.05329922183dB内有共同q,t见证，但允许逐点输入在区间内变化，仅是敏感性结果；本轮既不将它改成达标，也不重写既有判据。

可迁移经验：先确认原图曲线标签代表实验/理论还是不同正交轴；同一对压缩/反压缩不等于两轴独立观测。把保真度带转成QxQp的乘积带，再用零泵浦建立有界搜索域，可以检验共用增益而不逐点拟合。已确认的错误解释是把图10四类曲线充当两轴四个原值；本轮明确拒绝该解释，没有声称旧脚本实际做过这一错误。新增测试也保留人工可行例，防止把所有输入都误报无解。

原文直接目标仍缺：可独立核对的x/p噪声数组及各自增益校准、图10泵浦到噪声模型在原条件下的逐点还原、统一参考面和去损耗条件对图19全14点的说明。缺的是模型输入和共同解释，不是硬件复现。本轮未证明论文错误，也未排除任意未知两轴噪声组合。

## 复跑与依赖

在 `research/quantum-paper-lab/directions/control/`，Python3.11标准库，无安装、训练、随机种子或后选择：

```sh
python3 -B scripts/zhang_axes.py --output results/zhang-axes-20261216/metrics.json
python3 -B -m unittest discover -s tests -p 'test_zhang_axes.py'
python3 -B -m unittest discover -s tests -p 'test_zhang*.py'
```

确切运行依赖：`scripts/zhang_axes.py` → `scripts/zhang_gain.py`、`scripts/zhang_joint.py`、`scripts/zhang_teleport.py`；数据为 `results/zhang-pump-20261214/vertices.csv`，SHA256 `574b16c18784cfd0ef5325ece025e61a0d9f993134275256213a13a99800f3df`。不调用GAIN的扫描入口。标准库math/dataclasses/pathlib/hashlib/csv/json/argparse；测试另用unittest/tempfile/subprocess/sys。

[运行前协议](results/zhang-axes-20261216/protocol.md) · [指标](results/zhang-axes-20261216/metrics.json) · [环境与测试](results/zhang-axes-20261216/run.json) · [脚本](scripts/zhang_axes.py) · [测试](tests/test_zhang_axes.py)。在 Python 3.11 下，本篇 61 项测试全部通过，包括新增的 6 项。
