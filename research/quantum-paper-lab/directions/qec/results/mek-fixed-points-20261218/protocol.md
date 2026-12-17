# MEK 固定点与印刷第三电路全区间协议

## 来源与既有实现

研究指南与知识索引按稳定 ID `arxiv:1204.4221`、`mek-comparison`、`mek-identities-comparison` 定位了 Meier、Eastin、Knill 的论文、既有电路核对和十输入运行。原文采用已取得的 arXiv:1204.4221v1，范围为第 III 节、图 4、图 8b。沿用此前离线搜索：没有确认作者作图代码。本次不联网、不重做电路仿真，复用十输入完整穷举的按重量 CSV。输入文件在本协议末列。

原方法是四比特码蒸馏，在独立 Y 错误资源、理想 Clifford 门和测量下计算图 4 接受及条件输出错误。原文第 III 节给出接受率和单输出错误分子的 p 幂系数；图 4 应逐行恢复这些系数。图 8b 第三幅照印刷端点嵌回图 4，沿用前次十资源 2^10 模式穷举系数。本文所说的固定点是单输出条件错误率 e(p)=错误分子/接受率 与输入 p 相等的非零内部解。对印刷线路另分别考察两个边缘输出及任一输出的 e(p)<p。

## 比较条件

- **主指标：** 单输出蒸馏固定点，对照正文阈值 0.089±0.0005；以及印刷 b3 在整个 0<p<1/2 是否存在 e(p)<p 的区段。
- **物理模型：** 十份资源独立发生 Y 错误，Clifford 操作理想；只读入上一轮逐重量穷举，不引入硬件或门噪声。
- **基线：** 原文第 III 节原值；图 4 的逐重量系数是本地固定参照；印刷 b3 是独立的待检电路，不作为原文基线。
- **预算：** 本次不训练、不抽样、不重算电路；读取全部 44 个重量/指标行。根计数与系数转换使用标准库 Fraction 精确有理数运算。
- **容差：** 上轮浮点 CSV 仅在与有理数分母不超过 4096 的数相差不超过 1e-12 时去除数值舍入噪声。纸面阈值比较按 ±0.0005。其余多项式根的计数基于恢复后的精确有理系数。
- **结果选取：** 从原文第 III 节系数独立构造单输出固定点式；隔离全部内部根并按唯一正内部固定点选值。对印刷电路分别隔离每个 e(p)-p 的全部内部根，再以分区符号确定改善区间；不按网格挑点。接受分母由非负错误模式权重表示，并核对两端点。

## 复跑与输入清单

在研究目录的 directions/qec 下运行：

```sh
python3 -B scripts/mek_fixed_points.py --output results/mek-fixed-points-20261218/metrics.json
python3 -B -m unittest discover -s tests -p test_mek_fixed_points.py
```

首条命令同时生成同目录 `comparison.csv`，逐行保留 CSV 三列的精确有理数恢复结果；LF 行尾。脚本读取上一轮 comparison.csv。原文与方法参考文件包括`MEK_PRINTED_COMPARISON.md`、`MEK_COMPARISON.md`、`MEK_IDENTITIES_COMPARISON.md`、`results/mek-printed-20261217/protocol.md`、`results/mek-printed-20261217/metrics.json`、`results/mek-printed-20261217/comparison.csv`、`results/mek-20261214/protocol.md`、`results/mek-20261214/metrics.json`、`scripts/mek_postselection.py`、`scripts/mek_identities.py`。
