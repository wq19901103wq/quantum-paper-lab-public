# Sivak 等图 5c：把先导训练延长到 2000 轮能否缩小学习速度差距

[正式版图 5](https://www.nature.com/articles/s41586-026-10759-2/figures/5) · [预印本 v4 图 5](https://arxiv.org/pdf/2511.08493v4#page=6) · [补充 VI B 式 (8)](https://arxiv.org/pdf/2511.08493v4#page=21) · [先前速度排序](SIVAK_SPEED_ORDER_COMPARISON.md) · [对照约定](results/sivak-extend-20261225/protocol.md) · [截断扫描](results/sivak-extend-20261225/cutoffs.csv) · [末段回归](results/sivak-extend-20261225/regression.csv) · [完整结果](results/sivak-extend-20261225/metrics.json)

**部分复现（推进一项）。** 500 轮先导训练在 P=1、10 上的汇合学习速度比论文红线低约 30%，候选解释之一是训练不足。本轮把九组先导训练（P∈{1,10,30} × d∈{3,5,7}）从 500 轮断点原样延长至 2000 轮（超参数、候选键、噪声与评估全部沿用，见[约定](results/sivak-extend-20261225/protocol.md)），在轮数截断 T∈{100,…,2000} 上按固定窗口规则重拟合汇合斜率。**在本地先导协议、固定随机种子与该累计拟合窗口下，延长训练未缩小与论文红线的差距，结果不支持"仅靠延长训练消除差距"的解释；差距来源仍未确定**（环境设定、作者取点规则或其他训练预算与优化过程的交互均可能）。

## 截断扫描（倒数坐标，三距合并，过原点拟合）

| P | 论文红线 | T=300 | T=500 | T=1000 | T=2000 |
|---|---:|---:|---:|---:|---:|
| 1 | 8.0197 | 5.575 (−30%) | 4.292 (−46%) | 3.147 (−61%) | 2.172 (−73%) |
| 10 | 3.0309 | 2.543 (−16%) | 2.161 (−29%) | 0.723 (−76%) | 0.279 (−91%) |
| 30 | 1.3572 | 1.396 (+3%) | 1.342 (−1%) | 0.414 (−70%) | 0.048 (−96%) |

三档 P 的斜率在各自有效截断序列上严格单调下降。在已扫描的 T≥500 截断中，三档均在 T=500 最接近红线；更早的 T=100–300 对 P=1、10 给出更高斜率（5.64/2.60），是截断窗而非训练长度的效应。

## 末段回归

斜率下降不能统一解释为"轨迹深入近优区后的平缓段"：[回归表](results/sivak-extend-20261225/regression.csv)（中心差分取点，末有效点为第 1990 轮）显示 P=10、P=30 全部六条轨迹在后期显著**远离**最优点——P=30 三距的倒数坐标 x 从第 500 轮的 0.077–0.123 升至末有效点的 0.640–0.683，P=10 三距从 0.135–0.254 升至 0.256–0.292；两档扩展段平均 x（P=10 0.295–0.324、P=30 0.501–0.549）均高于各自前缀（0.136–0.152、0.187–0.215）。P=1 不在此列（d=7 的 x 从 0.089 降至 0.027，d=3、d=5 扩展段均值也不高于前缀）。即延长训练中 P=10、P=30 存在末段性能回退，汇合拟合被这些点进一步拉低。

## 口径说明

本扫描用固定截断窗 + 中心差分（失败数 ≥25，倒数 0<x<1）。旧速度排序分析（[SIVAK_SPEED_ORDER_COMPARISON](SIVAK_SPEED_ORDER_COMPARISON.md) 的 5.63/2.13/1.34）按论文散点长度截取轨迹并用二阶端点差分，取点规则不同，数值不直接可比；两口径下 P=1 的差距分别约 −46%（T=500 固定窗）与约 −30%（旧口径）。学习速度排序（P=1 > P=10 > P=30）在全部共同有效截断上保持。

## 复跑

复跑须用**新的空输出目录**（train() 见 completed.csv 即返回，不复训已完成的目录）：

```sh
cd directions/qec
out=results/sivak-extend-rerun   # 新空目录，避免与已完成目录重名
env PYTHONPATH=scripts:.upstream/sivak-0610fa0 OMP_NUM_THREADS=1 \
  .deps/cmda/bin/python -B scripts/sivak_extend.py "$out" --epochs 2000 --workers 6
env PYTHONPATH=scripts:.upstream/sivak-0610fa0 .deps/cmda/bin/python -B \
  scripts/sivak_extend_analysis.py "$out" --output "$out/metrics.json"
env PYTHONPATH=scripts:.upstream/sivak-0610fa0 .deps/cmda/bin/python -B \
  -m unittest discover -s tests -p test_sivak_extend.py
```

播种所需检查点（九组 state.npz 与三组 rates_500.npy）已入库；P=30 的符号链接为相对路径。延长训练用 `.deps/cmda` 环境（stim 1.16.0、pymatching 2.4.0、qec-sparse-exploration 0610fa0，经 PYTHONPATH）。分析用 NumPy 1.26.4。9 项单测全过。
