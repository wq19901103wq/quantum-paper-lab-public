# Shor–Smolin 表 II 舍入窗与图 3 零点顺序

## 固定问题与条件

论文为 Shor 与 Smolin, *Quantum Error-Correcting Codes Need Not Completely Reveal the Error Syndrome*, arXiv:quant-ph/9604006v2。目标是判断表 II 的 14 个四位小数阈值是否能被预先固定的 ±0.00005 舍入窗包含，并将同一阈值零点与图 3 的 k=1…7 低产率、第一可见点及图框裁切直接并列。主指标仍是 S(k,f)=1 的高保真度根；产率是 D=(1−S)/k。表 I 双边 XOR、独立 Werner 输入 (f,(1−f)/3,(1−f)/3,(1−f)/3)，保留全部 same/different 读数，按读数条件源 Bell 标签 Shannon 熵加权。k=1 为直接 hashing 基线。

对每个印数 p_k，舍入窗端点固定为 p_k−0.00005 与 p_k+0.00005，端点也纳入窗。采用 SHOR_TAIL 的有向舍入严格熵区间，逐个端点确定 S−1 符号。其符号连续性与高保真区间内的单调下降给出根是否位于窗内的判定；不扫描任意二分停止规则。允许偏差就是这个印数末位所代表的 ±0.00005，不根据行调整。

图 3 按已存同版 EPS 提取坐标标定：x=572…2033 对应 f=0.8095…0.815，y=601…2345 对应产率 10⁻¹…10⁻⁶ 的对数轴。点中心容许图形半线宽 2 个 EPS 坐标单位。原始路径曾越过图框；只把框内可见坐标当作读数，图外负产率没有对数位置。将理论零点换算为横坐标，与 k=1…7 的首个框内点和其纵值比较；点密度不是作者采样规则。结果选取无训练、抽样、拟合或后选；阈值是确定性计算。

## 原文、实现与资料检索

原文对照表 I、表 II（PDF 第 11 页）和图 3（第 13 页），固定版本 v2；同版 PDF SHA-256：`7e4931962241af7ad0efa30807d2903a964d8e0a058a44b98571e68f7d828a0e`。对应源码包中的 `sschart.eps` 已在旧报告记录 SHA-256 `81ac05098245a339bef2178e09d9db6e49dad4f1f071c6a8300af762a9c75e0f`。旧图坐标由同版 EPS 提取并归档于 `results/shor-smolin-20261217/figure-points.csv`。此前按题名、arXiv 编号、作者与主题搜索作者代码并检查可复用项目，未确认可对齐的作者仿真实现。本轮沿用本地 `scripts/shor_smolin.py` 表 I 传播和 `scripts/shor_tail.py` 严格区间算法；图像坐标、点位、几何诊断复用既有输出，不重复识图。

实际运行读取的工作区文件：
- `scripts/shor_rate_brackets.py`（本脚本）
- `scripts/shor_tail.py`、`scripts/shor_smolin.py`
- `results/shor-smolin-20261217/comparison.csv`
- `results/shor-smolin-20261217/figure-points.csv`
- `results/shor-smolin-20261217/figure.csv`
- `results/shor-smolin-20261217/geometry.csv`

## 范围与未包含项

预算为 Python 3 标准库确定性求值；不训练、不采样、不调参。论文原文核心目标仍包括表 II 全部阈值和图 3 全部七条曲线，本次新增的是印数舍入窗端点严格符号判定及图 3 起段与裁切关系。主图表可检验，表 II 的哪些印数排除由逐行符号决定；图 3 的首点比较只对可见 EPS 坐标成立。它不能还原未保存的作者作图采样、样条和平滑参数，因而不能把第一可见点推成连续曲线的首个采样点，也不能抹去既有全图超差结论。

复跑命令（在 `research/quantum-paper-lab/directions/qec/`）：

```sh
python3 -B scripts/shor_rate_brackets.py --output results/shor-rate-brackets-20261218/metrics.json
python3 -B -m unittest discover -s tests -p test_shor_rate_brackets.py
```

指标 JSON 与小型 LF CSV 均由第一条命令生成。既有错误纠正记录：过去曾试以统一向上网格和共同二分停止规则解释表 II；共同规则无法覆盖全表，统一向上取整也不匹配。此轮改用印数自身固定的舍入窗端点并严格定符号，避免再猜求根规则。全篇仍属部分复现；这次诊断不构成额外图表复现达标。
