# Fern 与 Whaley 第 6 页的退极化十层下界

[原文表 V 后正文](https://arxiv.org/pdf/0708.1597v3#page=6)给出 5 in 56 再接十层五位码的下界。以平均条件熵等于一比特求根。每一种非恒等 Pauli 的概率分别为 p。沿用[完整树](FERN_LOWER_COMPARISON.md)的后验和[重抽策略](FERN_XZ_DEPTH_COMPARISON.md)，固定预算和判定见[运行前记录](results/fern-depol-depth-20261218/protocol.md)。

| 主指标 | 原文 | 本次估计 ± 删组标准误 | 差值 |
|---|---:|---:|---:|
| p（%） |6.376753 ± 0.000006|6.37671328 ± 0.00002054|−0.00003972 个百分点|
| F=1−3p（p 取概率） |0.80869740 ± 0.00000018|0.808698602 ± 0.000000616|+0.000001202|

原文两数分别按印数比较。三个固定点 6.376403%、6.376753%、6.377103% 的平均熵依次为 0.956565 ± 0.003323、1.005561 ± 0.003244、1.049420 ± 0.003393。用夹住 1 的两个点插值，换成两端插值会移动 0.00001716 个百分点。偏差在三倍合并标准误以内，但插值敏感度和标准误都超过 0.000006 个百分点，**这一项未达到原文精度**。前次完整独立树的标准误约 0.00022459 个百分点，本次缩小约 10.9 倍，两次预算不同。

每点 768 组，每组有 5¹⁰ 个独立底部后验和 26244 个共享子树的顶部输出。组内汇总熵，按组号同时从三点删去一组再求根。若直接按顶部输出计算标准误，会忽略复用子树带来的相关性。原文抽样预算未知，无训练、参数搜索或结果择优。

在纠错目录用 Python 3.11 标准库重算[指标](results/fern-depol-depth-20261218/metrics.json)与[差值](results/fern-depol-depth-20261218/comparison.csv)。

```sh
python3 -B scripts/fern_depol_depth.py --output replay/metrics.json
python3 -B -m unittest discover -s tests -p test_fern_depol_depth.py
```

默认重读[分组摘要](results/fern-depol-depth-20261218/batches.json)，按组号、点号存种子、程序与采样表摘要、顶层数量、熵和、熵平方和。测试会用 C++17 编译并重算中心首组。要从头采样或断点续跑，另用以下命令。原运行用 macOS 的 libc++，其他标准库的均匀整数抽样序列可能不同。

```sh
python3 -B scripts/fern_depol_depth.py --simulate replay/groups --workers 8 --output replay/fresh/metrics.json
```
