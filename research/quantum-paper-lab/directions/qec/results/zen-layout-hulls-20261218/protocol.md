# Zen 图 21 未覆盖线路共同权重凸包协议

## 原文条件与比较目标

对象为 Zen 等，*Quantum Circuit Discovery for Fault-Tolerant Logical State Preparation with Reinforcement Learning*, PRX 15, 041012 (2025)，正式版图 21（第 31 页）；作者代码固定为提交 `849341f5d7cf9051a721f5beb3bb4a6618e43e2a`。原文主指标是全旗标零接受率 `A` 与接受条件下逻辑错误率 `Q`，图例模型写作 `A≈exp(−ap)`、`Q≈Cp²`。本次论文值和末位舍入范围：九比特全连接 `(a,C)=(3.42,3.97)`；七比特全连接 `(3.83,7.23)`、网格 `(4.24,7.48)`；五比特全连接 `(11.1,16.3)`、网格 `(16.1,21.3)`。容差分别为五比特 ±0.05、九/七比特 ±0.005，沿用已有图例末位规则。

模型沿正文式 (1)：每个 H、CX 或 CZ 门后独立施加均匀非恒等 Pauli 噪声；采用原归档线路、全零旗标接受与既有固定恢复规则。论文基线是图中各自的全连接或二维布局，不把不同布局互换。原论文 PPO 搜索预算和候选选取规则沿用既有图21复现记录；本项不重训、不重新挑选线路，只比较已固定线路。分析预算为原归档同一组 20 个 `p=10^(−3+2.5i/19)` 的精确结果。

## 计算方法与范围

同一点配对 `x=−ln(A)/p` 与 `y=Q/p²`，允许的共同非负归一权重产生二维凸包。原尺度检验凸包与 `[a−tol,a+tol]×[C−tol,C+tol]` 矩形；对数尺度将第二坐标改为 `ln(Q/p²)`，目标纵区间相应取 `ln(C±tol)`。另计算接受指数区间内凸包的 C 纵向截面和相对论文 C 的差值。若 x 截面为空，结论标为接受指数本身不可达；若 x 可达但矩形不相交，则单独标为 C 不相容。

九比特全连接使用 `zen-surface-layouts-20261216/metrics.json` 的已有精确故障路径多项式在原 20 点前向求值；五比特与七比特直接读取既有 connectivity metrics 的 20 个 exact 点。实现只用 Python 标准库。未重新模拟门级噪声、未抽样、未运行新训练，也不重算已由 ZEN_SHARED_FIT 覆盖的三条九比特网格线路。

## 来源与复跑

来源包括上述作者固定版本、正式版图 21 的图例转录 `references/zen-fig21-steane.json`、`results/zen-surface-layouts-20261216/metrics.json`、`results/zen-five-connectivity-20261212/metrics.json`、`results/zen-steane-connectivity-20261213/metrics.json`，以及 [ZEN_FITS_COMPARISON.md](../../ZEN_FITS_COMPARISON.md) 和 [ZEN_SHARED_FIT_COMPARISON.md](../../ZEN_SHARED_FIT_COMPARISON.md)。原文、作者程序和可复用模拟路径检索已记录在这些既有报告，本轮离线。

从 `research/quantum-paper-lab/directions/qec/` 执行：

```sh
python3 -B scripts/zen_layout_hulls.py --output results/zen-layout-hulls-20261218/metrics.json
python3 -B -m unittest discover -s tests -p test_zen_layout_hulls.py
```

脚本同时在输出 JSON 所在目录写 LF 换行的 `comparison.csv`。依赖仅为 Python 3 标准库。
