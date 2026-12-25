# Sivak 等图 5c：受控底噪扫描——电平与图案对 γ 的分离影响

[正式版图 5](https://www.nature.com/articles/s41586-026-10759-2/figures/5) · [补充 VI B 式 (8)](https://arxiv.org/pdf/2511.08493v4#page=21) · [灵敏度扫描](SIVAK_SENSITIVITY_SWEEP_COMPARISON.md) · [先导延长检验](SIVAK_EXTEND_COMPARISON.md) · [完整结果](results/sivak-floor-sweep-20261225/metrics.json) · [对照约定](results/sivak-floor-sweep-20261225/protocol.md)

**部分复现（推进一项）。** 在排除训练不足、已测区间灵敏度缩放未重现红线之后，本轮分离协议成分里的底噪：固定灵敏度均值（exact 4e-3/30，同灵敏度扫描），只改底噪——电平臂把逐门 irreducible_error（上游默认为 spread=0.56 的逐门均匀随机抽样）整体乘 c∈{0.5,1,2,4}（逐门抽样图案不变），图案臂在 c=1 把该逐门随机底噪换成先导批的门类两级图案（前 2d²−1 位权重 1、其余 2）并保持均值不变。30 组全部完成、零饱和失败。

## 结果（固定窗、倒数坐标、过原点拟合；合并按 learning_speed 既定约定取有 ≥5 有效点且底噪参照 ≥25 失败的码距）

| P | 臂 | γ（合并） | 参与码距 |
|---|---|---:|---|
| 1 | f0.5 | 0.306 | d=3,5（d=7 底噪参照不足） |
| 1 | f1（参照） | 0.322 | 3,5,7 |
| 1 | f2 | 0.476 | 3,5,7 |
| 1 | f4 | 1.036 | 3,5,7 |
| 1 | 门类图案（均值不变） | 0.349 | 3,5,7 |
| 10 | f0.5 | 0.863 | d=3,5（d=7 因底噪参照仅 16 次失败 <25 按约定不并入；该距有 5 个有效评估点） |
| 10 | f1（参照） | 1.147 | 3,5,7 |
| 10 | f2 | 1.510 | 3,5,7 |
| 10 | f4 | 0.912 | 3,5,7 |
| 10 | 门类图案 | 1.072 | 3,5,7 |

**电平效应**：P=1 的 γ 随底噪电平单调上升（f0.5→f4：0.306→1.036；f4/f1=3.22，f4/f0.5=3.38）；P=10 先升后降（峰值在 2×，f4/f1=0.80）。**图案效应**：均值不变的两级门类图案在共同码距上只移动 γ 约 ±8%（P=1 ×1.08，P=10 ×0.93）——在本扫描的单一图案、单一批键下，图案形状的影响明显小于电平；更一般的图案结论需要更多图案族。

**与红线的距离**：已测全部电平与图案组合均未重现红线（P=1 最大 1.04 对 8.02；P=10 最大 1.51 对 3.03）。参照臂与灵敏度扫描锚点数值一致（P=10：f1=1.147 对锚 1.150；配置差异仅剩 Ω 的精确均值归一，评估预算已对齐）。

## 判定（限定范围）

在固定灵敏度均值、固定批协议、d=3,5,7 与既定评估预算下：**底噪电平是 γ 的真实成分**（P=1 电平效应约 3.2–3.4 倍，大于本次所测图案效应），但已测电平范围内不能重现红线；把电平与灵敏度同时抬高（两者各自都使 P=1 的 γ 上升）的联合扫描未做，是下一个候选。低底噪 d=7 臂（f0.5）因底噪参照不足 25 次失败按约定不并入，逐距记录保留。

## 仍缺什么

作者侧：逐门噪声真值、初始化区间、选点规则。本地侧：电平×灵敏度联合臂、评估预算对低底噪臂的补足（加大采样）、解码先验随底噪的匹配（本轮解码器固定在 SI1000@1e-3，4× 底噪下失配）。

## 复跑

```sh
cd directions/qec
out=results/sivak-floor-sweep-rerun   # 新空目录
env PYTHONPATH=scripts:.upstream/sivak-0610fa0 OMP_NUM_THREADS=1 \
  .deps/cmda/bin/python -B scripts/sivak_floor_sweep.py "$out" --workers 8
env PYTHONPATH=scripts:.upstream/sivak-0610fa0 .deps/cmda/bin/python -B \
  scripts/sivak_floor_sweep_analysis.py "$out" --output "$out/metrics.json"
env PYTHONPATH=scripts:.upstream/sivak-0610fa0 .deps/cmda/bin/python -B \
  -m unittest discover -s tests -p test_sivak_floor_sweep.py
```

训练 `.deps/cmda`（stim 1.16.0、pymatching 2.4.0、qec-sparse-exploration 0610fa0，PYTHONPATH）；分析 NumPy 1.26.4。5 项单测全过。
