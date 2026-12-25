# Sivak 等图 5c：受控灵敏度均值扫描与红线差距

[正式版图 5](https://www.nature.com/articles/s41586-026-10759-2/figures/5) · [补充 VI B 式 (8)](https://arxiv.org/pdf/2511.08493v4#page=21) · [先导延长检验](SIVAK_EXTEND_COMPARISON.md) · [速度排序](SIVAK_SPEED_ORDER_COMPARISON.md) · [完整结果](results/sivak-sensitivity-sweep-20261225/metrics.json) · [对照约定](results/sivak-sensitivity-sweep-20261225/protocol.md)

**部分复现（推进一项）。** 在先导延长检验排除"训练不足"后，本轮单变量检验灵敏度均值：固定灵敏度批协议原样，只改每参数灵敏度均值 mean_omega（Ω 随机图形种子不变、按图形实际均值精确归一、批键不变使初始控制与扰动流跨尺度一致），P=10 取 {1e-3, 2e-3, 4e-3}、P=1 取 {8e-3, 2e-2, 4e-2}，各训 500 轮。结果 **7 组完成、11 组记录饱和失败**（检测器模型 Wilson 反演失败，failed.txt 存档）。

## 结果

受控点（固定窗、倒数坐标、三距合并、过原点拟合，同 [延长检验](SIVAK_EXTEND_COMPARISON.md) 口径）：

| P | mean_omega | γ | 备注 |
|---|---:|---:|---|
| 1 | 1.33×10⁻⁴（名义） | 0.340 | 固定批锚点（同口径重算；各 d 实际样本均值 1.275–1.334×10⁻⁴） |
| 1 | 8×10⁻³ | 3.279 | 幂律 α=0.55；全码距可训练与可拟合的最大实测均值 |
| 1 | 2×10⁻² | 2.125 | 仅 d=3 成功（单距，不入合并拟合） |
| 10 | 1.33×10⁻⁴（名义） | 1.150 | 固定批锚点 |
| 10 | 1×10⁻³ | 0.897 | γ 随灵敏度略降，方向相反 |
| 10 | ≥2×10⁻³ | — | 全部码距饱和失败（含 2×10⁻³） |

## 判定（限定范围）

**在固定批协议、既定随机种子、500 轮训练与 d=3、5、7 联合评价的已测区间内，没有任何灵敏度均值重现两条红线**：P=1 的两点幂律外推需要 mean≈0.0403，高于三个码距均成功的最大实测均值 8×10⁻³，且相邻更高均值出现饱和失败；P=10 在已测可拟合区间内 γ 随灵敏度反向变化，3.03 的红线无从达到。两点幂律未经额外点检验，(8×10⁻³, 2×10⁻²) 之间无采样，0.0403 是条件性外推——**其他取值与协议交互仍待确认，本轮不声称排除灵敏度**。

## 与先导批的关系（修正说明）

先导批的 P=10 名义均值为 5.29×10⁻⁴（0.004/10 × 校准系数 1.32227），约为固定批名义均值的 4 倍，**并非同均值**；其 γ=2.16 与固定批的 0.90–1.15 之间的差同时混有均值与协议（门类型 DEM 标记、底噪标定、基线估计）两种成分，不能单独归因于协议。协议成分对 γ 的影响仍未分离，是剩余嫌疑之一。

## 仍缺什么

差距定位的剩余候选：底噪标定、DEM/横轴口径、基线估计、作者评估/取点规则，以及这些成分与灵敏度、训练预算的交互。作者未公开的逐门噪声、初始化区间与选点规则仍是必要条件。

## 复跑

```sh
cd directions/qec
out=results/sivak-sensitivity-sweep-rerun   # 新空目录
env PYTHONPATH=scripts:.upstream/sivak-0610fa0 OMP_NUM_THREADS=1 \
  .deps/cmda/bin/python -B scripts/sivak_sensitivity_sweep.py "$out" --workers 6
env PYTHONPATH=scripts:.upstream/sivak-0610fa0 .deps/cmda/bin/python -B \
  scripts/sivak_sensitivity_sweep_analysis.py "$out" --output "$out/metrics.json"
env PYTHONPATH=scripts:.upstream/sivak-0610fa0 .deps/cmda/bin/python -B \
  -m unittest discover -s tests -p test_sivak_sensitivity_sweep.py
```

训练 `.deps/cmda`（stim 1.16.0、pymatching 2.4.0、qec-sparse-exploration 0610fa0，PYTHONPATH）；分析 NumPy 1.26.4。5 项单测全过。饱和失败以 failed.txt 记录、不中断扫描。
