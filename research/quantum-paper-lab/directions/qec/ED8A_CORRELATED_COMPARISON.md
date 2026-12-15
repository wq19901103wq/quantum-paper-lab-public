# Bluvstein 等扩展数据图 8a 的 60 个抑制比

**关联匹配降低了大码距的逻辑错误率，但没有解释论文曲线。** 固定同一批 1,600 万次测量，普通匹配的 60 点平均绝对差为 0.2056，关联匹配为 0.4268。原先约定的六个端点，普通匹配有两点落入窗口，关联匹配没有。首轮多等待一次也只能解释首轮的一部分偏差。ED8a 仍未达标。

![三列按码距排列。上排为原图标记及三种解码的仿真，下排为对应差值。](results/ed8a-correlated-20261216/comparison.png)

黑点及竖线按原图坐标重绘，线段半长只表示图形长度。蓝线为分解探测器错误模型后的普通最小权完美匹配，橙色虚线为两遍关联匹配，绿点线为未分解图。各列纵轴范围不同。[原图坐标](results/ed8a-correlated-20261216/reference.csv)和[全部差值与本地近似 95% 区间](results/ed8a-correlated-20261216/comparison.csv)可以复算。

## 原图和同样本对照

[Bluvstein 等正式版第 28 页](https://www.nature.com/articles/s41586-025-09848-5.pdf#page=28)的横轴为纠错轮次 n，纵轴 r 是相邻码距每轮逻辑错误率之比。按图注，单逻辑位累计错误概率 P 对应 LEPR = [1 − (1 − 2P)^(1/n)]/2。表中括号为本次减矢量标记中心。保留 [JPEG 读数窗口](references/neutral-atom-ed8a-figure-readings.json)，四轮为 2.00±0.05，二十轮依次为 2.06、1.71、1.63 各 ±0.04。读图范围和抽样区间分开。

| 码距 | 轮数 | 原图 | 普通匹配 | 关联匹配 | 未分解图 |
|---|---:|---:|---:|---:|---:|
| 3/5 | 4 | 1.9735 | 1.8405 (−0.1329) | 2.4451 (+0.4717) | 2.0575 (+0.0840) |
| 3/5 | 20 | 2.0602 | 1.5698 (−0.4904) | 2.4021 (+0.3419) | 2.1301 (+0.0699) |
| 5/7 | 4 | 1.9863 | 2.0141 (+0.0278) | 2.2436 (+0.2573) | 2.0585 (+0.0722) |
| 5/7 | 20 | 1.7088 | 1.5843 (−0.1244) | 2.0936 (+0.3848) | 1.6446 (−0.0642) |
| 7/9 | 4 | 2.0267 | 1.9659 (−0.0608) | 2.4059 (+0.3792) | 1.9496 (−0.0771) |
| 7/9 | 20 | 1.6339 | 1.6905 (+0.0566) | 2.1935 (+0.5597) | 1.6780 (+0.0441) |

[Methods 第 15 页](https://www.nature.com/articles/s41586-025-09848-5.pdf#page=15)概括为约 17% 的下降，图注写至多 17%。由标记中心算 1−r₂₀/r₄，三条线依次为 **−4.40%、13.97%、19.38%**。最后一条比 17% 高 2.38 个百分点。图上估计与文字概括有出入，未取得原始误差定义。普通匹配为 14.71%、21.34%、14.01%，关联匹配为 1.76%、6.69%、8.83%。原来 11 月仿真的 7/9 降幅为 19.37%，另外两条线仍不一致。

同一电路的两遍匹配在二十轮 d=9 时把错误次数从 6,374 降到 2,499，d=3 却从 24,300 变成 24,495。相邻码距受益不同，因而比值会上移。未分解图全曲线平均绝对差更小，为 0.0714，但六个端点均在原窗口外。它会忽略部分多探测器错误，二十轮 d=3 错误升到 33,987 次。不能据曲线接近认定原作者使用它。

## 首轮是否也要等辅助位复位

原图一轮的 3/5 比值为 2.9179。11 月同时复位为 3.5467。在首次复位后让数据位额外经历一次同强度的空闲噪声，普通匹配得到 2.8601，差 −0.0579，近似 95% 区间 [2.7260, 2.9941]。同一改动在四轮和二十轮分别得到 1.7683 和 1.5178，差 −0.2052 和 −0.5424。六个端点仅四轮 5/7 通过。此项采用独立样本，一轮每点 100 万次，其余每点 20 万次，共 560 万次。计数与种子见[边界试验](results/ed8a-correlated-20261216/idle.json)。

## 复用范围和复跑

[原文](https://doi.org/10.1038/s41586-025-09848-5)和[作者数据](https://doi.org/10.5281/zenodo.15685795)没有给出 ED8a 的匹配图、首尾时序、种子或次数。用 DOI 后缀、作者名与 PyMatching 查 GitHub README，沿 DataCite 的版本关系查数据包，未找到可核对该图的作图程序。期刊网页为 JPEG，正式 PDF 仍有矢量标记。以两轴各六个主刻度标定，按图例颜色从浅到深分组。圆心与误差线中点的反算差最大为 0.000070。有一条折线部分用贝塞尔曲线表示，直接数直线段会漏点。

物理模型沿用[既有电路](NEUTRAL_ATOM_DECODING_COMPARISON.md)。旋转表面码初态为逻辑零，复位后、测量前、两比特门后及中间辅助位复位期间的数据位分别加 p=0.006 的相应退极化噪声，无丢失，无训练。按 [PyMatching 实现](https://github.com/oscarhiggott/PyMatching#correlated-matching)在建图与解码时同时打开关联选项，常规结果维持分解图普通匹配。未使用作者实验数据拟合。

[四的倍数轮次](results/ed8a-correlated-20261216/counts.json)与[上次 400 万次](ED8A_ROUNDS_COMPARISON.md)逐点核对样本摘要和普通匹配计数，未分解结果直接读取。[另外 1,200 万次](results/ed8a-correlated-20261216/extended.json)按相同规则生成并用三种方法解码。cells 依次为都对、仅普通错、仅关联错、都错。20 轮次各码距等权，未剔除低计数点。一轮 d=9 普通匹配只有 15 次错误，比值区间的一阶近似在这里最不稳定。[11 月记录](results/neutral-atom-rounds-20261101/records.jsonl)单列为 november。先后顺序和判断条件见[协议](results/ed8a-correlated-20261216/protocol.md)。

在 qec 目录用 Python 3.11 标准库重算[指标](results/ed8a-correlated-20261216/metrics.json)和表格。[主程序](scripts/ed8a_correlated.py) · [测试](tests/test_ed8a_correlated.py) · [运行说明](results/ed8a-correlated-20261216/run.json)

```sh
python3 -B scripts/ed8a_correlated.py --output replay/ed8a/metrics.json
python3 -B -m unittest discover -s tests -p test_ed8a_correlated.py
```

重新生成采样、原图读数和图表可分开进行。版本为 NumPy 1.26.4、Stim 1.16.0、PyMatching 2.4.0、Matplotlib 3.11.2、Poppler 26.06.0。不同处理器的 Stim 样本流可能不同，摘要不同会中止旧样本配对。正式 PDF 的 SHA-256 为 `51f9ff9431f9bf8ce592bce5764db66ab5d28e8603245248d52ef08bbad2e6ac`。下列命令在新目录生成文件，可与归档直接比较。主程序默认读取归档。

```sh
out=replay/ed8a
mkdir -p "$out"
python3 -B scripts/sample_ed8a_correlated.py --jobs 4 --output "$out/counts.json"
python3 -B scripts/sample_ed8a_correlated.py --extend --jobs 4 --cache "$out/points" --output "$out/extended.json"
python3 -B scripts/ed8a_initial_idle.py --jobs 4 --output "$out/idle.json"
pdftocairo -svg -f 28 -l 28 publisher.pdf "$out/ed8.svg"
python3 -B scripts/ed8a_vector.py "$out/ed8.svg" "$out/reference.csv"
python3 -B scripts/ed8a_correlated.py --data "$out" --output "$out/metrics.json"
python3 -B scripts/ed8a_plot.py "$out"
```
