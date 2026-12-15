# 连续初值的首达目标倍率：约千倍窗口

[原文第 9 页](https://arxiv.org/pdf/quant-ph/9604039v1#page=9)提到 $A$ 接近 0.5 时比 Bennett 方案高约千倍，但未给出精确初值或停止条件。这里固定本地首达规则：两方各自首次达到同一目标保真度 $F\ge T$ 即停，目标取前文 DEJMPS_STOPPING 在 $A=0.55$ 命中千倍的两段 $T=0.90,0.94$。在连续初值 $A\in[0.501,0.55]$ 上沿 Deutsch 式 (7)、(10) 与 Bennett A1–A3 加勘误的 Werner 递推求根，比较真实留存率 $\prod(p/2)$ 的比值。这是本地停止诊断，不是原文停止条件，也不是全域证明。

| 条件 | 原文 | 本次 | 差值 |
| --- | --- | ---: | ---: |
| $A=0.55$，首达 0.90 | 约千倍，规则未说明 | 1049.241458 倍（7/14 轮） | 对 1000 为 +49.241458 |
| $A=0.55$，首达 0.94 | 同上 | 1026.326582 倍（8/15 轮） | 对 1000 为 +26.326582 |
| 首达 0.90，连续窗口 | 未给 | $[0.5478857173,0.55]$，占 4.3149% | 本地诊断 |
| 首达 0.94，连续窗口 | 未给 | $[0.5471948085,0.55]$，占 5.7249% | 本地诊断 |

两目标各有 32 个切换（Deutsch 11、Bennett 21）、33 个分段，完整覆盖长度 0.049，分区缺口为 0。倍率在 $[900,1100]$ 的子区间各只有一个：0.90 从 7/14 轮分段的 $\text{倍率}=1100$ 根进入；0.94 从 Bennett 16→15 轮切换点进入，右极限倍率 1084.03 已入窗，而左极限高于 1100。两窗均止于 0.55，端点倍率仍高于 900；$A=0.501$ 倍率约 $2.1\times10^8$，远离窗口。切换处两侧倍率不连续，例如 0.90 的 Deutsch 8→7 轮在 0.5424918459 从约 525.37 跳到 1254.51；全部切换均已核对左右轮数与跳变。

0.55 处回查既有停止表最大绝对差 $4.54\times10^{-17}$，与敏感性表 0.90 比值相对差 $8.20\times10^{-15}$，轮数一致。50/90 位十进制递推求根的最大差为 $2.63\times10^{-38}$，切换点导数符号与窗口端点均为数值核验；未作区间证明，故结论限定为上述有限精度数值结果。局限：未作全域证明；复查原文及公开检索（含编号仓库 README）仍未确认作者实现，原文比较规则未知，整篇复现状态不变。

来源沿用[原图复现与公开实现检索](DEJMPS_COMPARISON.md)、[停止条件对照](DEJMPS_STOPPING_COMPARISON.md)和[单位口径](DEJMPS_UNITS_COMPARISON.md)；[原文图 2](https://arxiv.org/pdf/quant-ph/9604039v1#page=13)及图 1 的容差不变，本次不改读图结论。无训练、随机采样或择优。

[程序](scripts/dejmps_tolerance.py) · [测试](tests/test_dejmps_tolerance.py) · [指标](results/dejmps-tolerance-20261216/metrics.json) · [逐段数据](results/dejmps-tolerance-20261216/comparison.csv) · [运行记录](results/dejmps-tolerance-20261216/run.json) · [事前约定](results/dejmps-tolerance-20261216/protocol.md)

Python 3.11 兼容标准库，复用 `scripts/dejmps_stopping.py` 的 `trajectory`；输出 UTF-8/LF、确定性、无耗时或机器路径。

```sh
python3 -B scripts/dejmps_tolerance.py --output results/dejmps-tolerance-20261216/metrics.json
python3 -B -m unittest discover -s tests -p test_dejmps_tolerance.py
```
