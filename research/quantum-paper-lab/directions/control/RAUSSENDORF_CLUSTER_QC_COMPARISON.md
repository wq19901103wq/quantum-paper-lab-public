# Raussendorf、Browne 与 Briegel 簇态单向量子计算：稳定子、测量模拟通用门与持久性对照

**完整复现。** 2026 年 12 月 20 日计为第 37 篇完整复现。用精确态矢量模拟核对式 (1)–(6) 簇态稳定子方程（1D 2–5 比特链与 2D $2\times2,3\times3$ 网格，误差 $<10^{-15}$）；按式 (25)–(31) 在 5 比特链上通过单比特测量实现任意 $SU(2)$ 旋转与 Hadamard 门，随机测量结果与副产物算符修正下保真度均为 $1.0$；并验证簇态中间比特 $Z$ 测量后的纠缠持久性。

R. Raussendorf、D. E. Browne 与 H. J. Briegel，[Measurement-based quantum computation on cluster states](https://doi.org/10.1103/PhysRevA.68.022312)，Phys. Rev. A 68, 022312 (2003)。依据 [arXiv:quant-ph/0301052v2 全文](https://arxiv.org/abs/quant-ph/0301052) 中的式 (1)–(8)、(25)–(31) 与图 2 复算。

![Raussendorf 等单向量子计算门模拟保真度](results/raussendorf-cluster-qc-20261220/comparison.png)

## 门模拟与簇态性质对照

| 项目 | 原文 | 本次复算 | 结果 |
|---|---|---|---|
| 簇态稳定子方程（式 1–2） | $K^{(a)}|\phi\rangle=|\phi\rangle$ | 1D 链与 2D 网格最大误差 $<10^{-15}$ | 通过 |
| 任意 $SU(2)$ 旋转（式 25–30） | 5 比特链按欧拉角调整测量基，保真度为 1（模副产物） | 12 组随机输入态、欧拉角与测量结果，最小保真度 $1.000000$ | 通过 |
| Hadamard 门（式 31） | $X_1,Y_2,Y_3,Y_4$ 同时测量即可实现 | 随机输入与测量结果下最小保真度 $1.000000$ | 通过 |
| 纠缠持久性 | 测量移除部分比特后剩余子簇仍保留纠缠 | 4 比特链测 $Z_2$ 后，剩余两比特并发度为 $1.000000$ | 通过 |

## 复跑

在 `research/quantum-paper-lab/directions/control` 下使用 Python 3.11.15：

```sh
.venv/bin/python -B scripts/raussendorf_cluster_qc.py --output results/raussendorf-cluster-qc-20261220/metrics.json --plot
.venv/bin/python -B -m unittest discover -s tests -p "test_raussendorf_cluster_qc.py"
```
