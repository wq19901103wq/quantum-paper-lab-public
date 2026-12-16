# 换一台器件，自动调参还有效吗？

**在 Moon 等人测试的两台同栅极设计器件上，同一套流程都找到了双量子点。** 第二台有一个栅极漏电，实验者把它固定在 0 mV。算法用其余七个栅极重新搜索，从这台器件的电流测量中学习。这个结果回答了能否跨器件完成**粗调**，即找到呈现双量子点输运特征的栅压区域。[正式版图 5 与结果段](https://www.nature.com/articles/s41467-020-17835-9#Fig5)

## 作者让两台器件做什么

两台都是在 50 mK 测量的 GaAs/AlGaAs 器件，栅极设计相同，电流对栅压的响应各异。实验者先给出可工作的栅极和避免漏电的电压范围。算法需要在这个范围里找到一个工作区，使二维电流图出现可辨认的双量子点特征，例如蜂窝状线纹。可复用的是搜索流程，每台的工作电压和模型都随本机测量确定。[器件与图 1](https://www.nature.com/articles/s41467-020-17835-9#Fig1) · [输运特征与图 2](https://www.nature.com/articles/s41467-020-17835-9#Fig2)

## 算法怎样选下一次测量

算法先沿随机方向测量电流，积累 30 次迭代的数据，再用高斯过程估计导通区的边界。算法在边界附近先做便宜的一维扫描，把慢的二维精扫留给可能形成双量子点的位置。粗图评分寻找尖锐、有弯曲的线条。无峰或得分低的位置也为下一轮选点提供信息。[流程图 3](https://www.nature.com/articles/s41467-020-17835-9#Fig3) · [采样图 4](https://www.nature.com/articles/s41467-020-17835-9#Fig4)

```mermaid
flowchart TD
    A["器件 1 · 八个可调栅压"] --> B["根据本机电流，估计导通边界并选点"]
    A2["器件 2 · 固定漏电栅极，七个可调栅压"] --> B
    B --> C{"一维扫描出现库仑峰？"}
    C -->|无| U["记录本次测量，更新下一轮采样"]
    C -->|有| D{"二维粗图中的线纹得分够高？"}
    D -->|否| U
    D -->|是| E["采集高分辨率电流图"]
    E --> U
    U --> B
    E -.-> F["运行后由三人独立读图，判定是否出现双量子点"]
```

## 两台器件的粗调结果

图 5 估计“取得一张事后被确认为双量子点的高分辨率电流图，平均要用多少实验时间”。表中给出这个期望耗时 μₜ 的**后验中位数及 80% 等尾可信区间**。三位研究者各自读图，判读时不知道图来自哪台器件、哪种算法或哪次运行。算法会继续寻找工作区，表里的小时数来自作者对耗时的统计估计。[正式版 PDF 第 6 页](https://www.nature.com/articles/s41467-020-17835-9.pdf#page=6) · [补充材料的贝叶斯估计，第 6 页](https://static-content.springer.com/esm/art%3A10.1038%2Fs41467-020-17835-9/MediaObjects/41467_2020_17835_MOESM1_ESM.pdf#page=6)

| 器件 | 搜索空间 | 期望耗时的后验中位数 | 80% 可信区间 |
| --- | --- | ---: | ---: |
| 1 | 八个栅压 | 2.8 小时 | 1.9–7.3 小时 |
| 2 | 七个栅压，V6 固定在 0 mV | 1.1 小时 | 0.9–1.6 小时 |

补表 1 列出两台器件各 5 次完整策略运行，每次 500 次迭代，并分别列出三位读图者认定的成功图数。一次运行可以产出多张成功图，因此这张表的计数单位是图。它也不足以估计任取一台新器件会成功的概率。[补表 1，PDF 第 4 页](https://static-content.springer.com/esm/art%3A10.1038%2Fs41467-020-17835-9/MediaObjects/41467_2020_17835_MOESM1_ESM.pdf#page=4)

## 和随机搜索、人工调参怎样比

随机基线在整个栅压空间均匀选点，保留了峰检测。完整策略在两台器件各自的第 1 轮降温测试，随机基线在第 2 轮降温测试，读图时需把热循环造成的变化也考虑进去。论文标题提到人类专家，正文给的约 3 小时来自专家对相似器件的经验估计。这组实验能直接比较的是两台样机上算法各自的估计耗时，人工加速倍数缺少同条件实测。[Device tuning 与图 5](https://www.nature.com/articles/s41467-020-17835-9#Fig5)

## 换器件的结论可以推到哪一步

图 7 比较了热循环前后以及两台器件之间的导通边界。跨器件时，不同栅极对电荷的影响改变程度不同，这解释了为什么第二台值得重新测量。对新栅极设计、另一种材料，以及从双量子点继续调到可驱动自旋的成功率，这两台样机还给不出答案。[器件差异与图 7](https://www.nature.com/articles/s41467-020-17835-9#Fig7)

作者还尝试把功能相近的栅极分组。正文与补充材料末页把这次实验写在器件 1，补表 1 末行写作 “Device2, Grouped gates, run1”。上表采用正式正文对常规搜索的两台器件估计，分组实验的器件归属仍待澄清。[正文 Device tuning](https://www.nature.com/articles/s41467-020-17835-9#Fig5) · [补表 1，第 4 页](https://static-content.springer.com/esm/art%3A10.1038%2Fs41467-020-17835-9/MediaObjects/41467_2020_17835_MOESM1_ESM.pdf#page=4) · [补充结果说明，第 8 页](https://static-content.springer.com/esm/art%3A10.1038%2Fs41467-020-17835-9/MediaObjects/41467_2020_17835_MOESM1_ESM.pdf#page=8)

## 作者的实现与实验数据在哪里

| 想看什么 | 从哪里开始 |
| --- | --- |
| 论文实验用的搜索代码 | 原实现的主脚本导入高斯过程、峰检测相关的测量工具与随机游走采样模块。[Tuning_old v1.0.1 主脚本](https://github.com/oxquantum-repo/Tuning_old/blob/v1.0.1/test_sampling_gpc.py) · [版本归档](https://doi.org/10.5281/zenodo.3966350) |
| 怎样用模拟器件走通调参流程 | 重构版 AutoDot 提供模拟器件配置和 Playground 入口，真实设备另需接入电压与测量接口。[AutoDot v1.0.1](https://github.com/oxquantum-repo/AutoDot/tree/v1.0.1) · [Playground 用法](https://github.com/oxquantum-repo/AutoDot/blob/v1.0.1/Playground/README.md) · [版本归档](https://doi.org/10.5281/zenodo.3966318) |

本库用重构版 Playground 完成了五轮模拟，每轮 500 次迭代。演示配置只保存栅压坐标，五轮均缺少用于判定双量子点的二维电流图。论文两台器件的逐轮读图计数已与模拟记录并列。逐次实验数据可按作者说明向通讯作者申请。[仿真与论文逐轮对照](../directions/control/MOON_SIMULATION_COMPARISON.md) · [数据与代码可用性](https://www.nature.com/articles/s41467-020-17835-9#data-availability)

## 和从零栅压调到 Rabi 的工作怎样连起来

Schuff 等人的参考文献 21 指向 Moon。想问“换一块芯片，还能找到双量子点吗”，看上面的双器件比较。想问“找到双量子点后，能否继续驱动自旋”，看 Schuff 在同一台 Ge–Si 器件上的 13 次运行，其中 10 次观察到 Rabi 振荡。把两项研究放在一起，仍缺的是在多台器件上重复整条自旋调参流程的结果。[Schuff 参考文献 21](https://www.nature.com/articles/s41928-025-01562-4#ref-CR21) · [从零栅压到 Rabi 的结果与条件](AUTONOMOUS_SPIN_TUNING.md#4-结果与成立条件)

H. Moon 等，*Machine learning enables completely automatic tuning of a quantum device faster than human experts*，Nature Communications **11**, 4161（2020-08-19）。本页的图表与数字取自期刊正式版和对应补充材料。[正式版](https://doi.org/10.1038/s41467-020-17835-9) · [预印本 v1](https://arxiv.org/abs/2001.02589v1)
