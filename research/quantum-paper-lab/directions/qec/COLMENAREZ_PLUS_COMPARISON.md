# 逻辑加态的表面码编码比较

Colmenarez 等在 [Unitary fault-tolerant encoding of Pauli states in surface codes](https://doi.org/10.1038/s41534-026-01362-4) 中比较了三种编码。对逻辑加态，**带辅助位的幺正编码 UEA 在 125 组可比条件下都比测量编码 ME 更容易出错，去掉辅助位的 UE 在 109 组中都优于 ME**。这些排序与[预印本源图](https://arxiv.org/src/2601.05113) `fig5-plus-new.pdf` 的四个面板逐组相同。可读的 362 点中有 2 点超差，另外 88 点缺少可配对的图上读数。整篇保留部分复现，[逻辑零态的差异](COLMENAREZ_COMPARISON.md)另计。

## 结果和原图

按相同布局、码距 d 与物理错误概率 p 比较逻辑错误概率。下表取 d=5、p=1% 的全部六种条件，每行各 500 万次，差值为本次减原图。旋转和非旋转布局下，ME 的逻辑错误概率分别是 UE 的 6.319 和 7.097 倍。

**2026-12-16 高计数复查**：按[事前约定](results/colmenarez-highcount-20261216/protocol.md)，对两处超差点各追加 5,000 万次独立采样（新种子 20261216000–20261216003）。旋转 UE d=3、p=0.00517947 在合并 5,500 万次后进入容限（差 +2.006×10⁻⁵，容限 2.233×10⁻⁵）；旋转 ME d=11 同噪声点仍为 167/5,500 万 = 3.036×10⁻⁶，比原图约 1.400×10⁻⁶ 高 +1.636×10⁻⁶，略超收紧后的容限 1.223×10⁻⁶，不能仅用低计数波动解释。原 500 万次记录保留在下表。[高计数指标](results/colmenarez-highcount-20261216/metrics.json) · [逐项差值](results/colmenarez-highcount-20261216/comparison.csv)

|布局|编码|原图约值|本次|差值|错误次数|
|---|---|---:|---:|---:|---:|
|旋转|ME|0.00237588|0.0023836|+0.00000772|11,918|
|旋转|UE|0.00039420|0.0003772|−0.00001700|1,886|
|旋转|UEA|0.00332610|0.0033272|+0.00000110|16,636|
|非旋转|ME|0.00200032|0.0019630|−0.00003732|9,815|
|非旋转|UE|0.00029190|0.0002766|−0.00001530|1,383|
|非旋转|UEA|0.00406521|0.0040396|−0.00002561|20,198|

|面板|布局|原图错误率较低者|本次同向 / 成对可读|持平或反向|
|---|---|---|---:|---:|
|a|旋转|ME 优于 UEA|64/64|0|
|b|非旋转|ME 优于 UEA|61/61|0|
|c|旋转|UE 优于 ME|56/56|0|
|d|非旋转|UE 优于 ME|53/53|0|

同一个 ME 点可参与两次排序，计算逐点偏差时只计一次。两处超差均为旋转布局，p≈0.00517947，N=500 万。保留较多读图位数是为了说明分类边界。

|方案|d|原图约值|本次|差值|允许绝对差|错误次数|
|---|---:|---:|---:|---:|---:|---:|
|ME|11|1.39997722×10⁻⁶|3.4×10⁻⁶|+2.00002278×10⁻⁶|1.94692535×10⁻⁶|17|
|UE|3|0.000434101654|0.0004692|+0.000035098346|0.000035081116|2,346|

[逐点表与 Wilson 区间](results/colmenarez-plus-20261215/comparison.csv) · [设计和面板统计](results/colmenarez-plus-20261215/metrics.json) · [采样计数](results/colmenarez-plus-20261215/sampled.json) · [原图读数](results/colmenarez-plus-20261215/reference.csv)

## 模型和比较条件

沿用[零态检索与实现](THIRD_PARTY.md#表面码编码电路)。使用作者 [Zenodo 18014961 v1](https://doi.org/10.5281/zenodo.18014961) 的 X 态电路。按原文式 (1)–(3)，CX 后施加概率 p 的双比特退极化，制备零态和加态分别引入概率 p 的 X 和 Z 错误。ME 测一轮稳定子，末端无噪声读出。作者电路的操作顺序不变。加态的三种方案末端都含 MX，故用编码阶段 Z 基读数识别 ME。表 1 的 CX 数、层数和有无编码测量在 30 种设计中全部吻合。

两种布局、三种编码、码距 3 到 11 的五个奇数，p 从 0.001 到 0.1 对数等距 15 点。Stim 采样后将未分解的检测器错误模型交给 PyMatching 做最小权完美匹配。逻辑翻转预测错误数除以全部试次。论文未给逐点次数，本地沿用零态预算，p≤1% 取 500 万次，其余 100 万次，共 **14.1 亿次**。每批 10 万，7 个进程，种子为 20261215000 加排序索引。无训练、搜索、后选择或跨种子择优。

[读图脚本](scripts/colmenarez_plus_reference.py)按符号中心读数，在概率空间取误差棒半长。面板 b 的折线省略了一个中间顶点，保留对应标记。对图上中心 q、半长 h 及本次试次 N，沿用零态的偏差界限 `3√(h²+q(1−q)/N)+0.002q`。原文没有明示误差棒的统计含义，仅据此筛查偏差。低计数和读图精度均会影响分类，未因两点接近界限而更改容差。

## 复算

在本方向目录使用 Python 3.11。默认从上述两份归档输入复算，标准库即可。另读源图需 NumPy 1.26.4 和 pdftocairo 26.06.0。命令和输入摘要见[运行记录](results/colmenarez-plus-20261215/run.json)。

```sh
python3 scripts/colmenarez_plus.py --output results/plus-check/metrics.json
python3 -m unittest discover -s tests -p 'test_colmenarez_plus*.py'
python3 scripts/colmenarez_plus_reference.py fig5-plus-new.pdf --output results/plus-check/reference.csv
```

如需独立重新采样，准备 NumPy 1.26.4、Stim 1.16.0、PyMatching 2.4.0 和作者压缩包 `.upstream/zenodo-18014961/surface_code_encodings.zip`。使用新目录，脚本拒绝覆盖已有的 sampled.json。不同平台和软件版本的随机流可能有差异。

```sh
python3 scripts/colmenarez_plus.py --sample --output results/plus-replay/metrics.json
```
