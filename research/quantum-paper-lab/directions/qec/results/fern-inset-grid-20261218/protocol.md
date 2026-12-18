# Fern 与 Whaley 图 3 放大图五条边界：固定比较约定

截至 2026-12-18。本次只检查 v3 图 3 左侧概览图和右侧放大图的几何一致性，不新增量子信道模型或拟合。

## 原文、来源与模型

Jesse Fern 与 K. Birgitta Whaley，[New lower bounds on the non-zero capacity of Pauli Channels](https://arxiv.org/pdf/0708.1597v3#page=8)，图 3（第 8 页）。图线来源为 v3 源包 ind.eps、inds.eps。既有原 EPS 折点与轴标定已归档。此前离线检索未找到作者代码或绘图脚本；本次沿用同版归档模型产物，不访问网络。

五条边界分别为 HASHING 散列线、SINGLE 位翻转单层线、SINGLE 相位翻转单层线、PAIR 位接相位级联线、PAIR 相位接位级联线。SMOOTHING 是既有绘图诊断，GEOMETRY 是既有交点和坐标分析，不是额外物理曲线。HASHING 用 h₂(qX)+h₂(qZ)=1；SINGLE 对 n=1…1500 全部求独立错误模型下的条件熵阈值并择优；PAIR 按图注范围 n≤8、m≤219 全范围选优。沿用已归档低噪声根、全综合征条件熵判据和结果选取规则。均为确定性求根/枚举，无训练与抽样预算。本次不将平滑候选并入理论模型。

## 比较与判据

主指标为原图折点在两面板原始 EPS 坐标中的半线宽符合情况，半径仍为 2.5 EPS 单位。左右面板分别使用各自的原刻度标定，不逐条平移拟合。选取右图全部 58 个内部折点：散列 4、单层 12、级联 42；裁切端点不计。逐点差值使用前置存档的两轴换算结果。

诊断栏沿用各曲线此前的平滑/采样候选，报告其两轴残差、线宽符合与是否可取整。它只能衡量几何解释范围，不能证明作者采用同一绘图流程。原始 EPS 文件和标定协方差不在本轮可读输入中，因此本轮没有重新读取图像，也未新增刻度量化误差协方差传播；该限制不改变已存的原判定。

## 输入与复跑

脚本读取的全部文件（相对量子纠错目录）：

- results/fern-hashing-20261217/metrics.json
- results/fern-single-20261217/metrics.json
- results/fern-pair-20261217/metrics.json

不读取其他文件或网络。命令：

```sh
python3 -B scripts/fern_inset_grid.py --output results/fern-inset-grid-20261218/metrics.json
python3 -B -m unittest discover -s tests -p test_fern_inset_grid.py
```
