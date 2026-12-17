# Fern 七比特码信道诊断

按 [Fern 等第 9–10 页](https://arxiv.org/pdf/quant-ph/0409084v2#page=9)和[已有单行计算](../../FERN_ROW_COMPARISON.md)，比较 X 行与 [1,0,0,0] 的最大分量差。固定六点 ε=.001、.03、.05、.074、.075、.3，后两点为物理可行区外的代数对照。无训练、抽样或选优。论文未指定轮数，本地固定 120 级，记录首次误差 ≤10⁻¹² 的级数。非目标 Y、Z 行全程保持零的容差也为 10⁻¹²。

以 [a,b,c,d]=[xc+7ε⁴,ε,ε,ε] 构造 A=aI+bX+cY+dZ。测量 (I±A)/2 后制备对应的 X 本征态。保迹行固定，对 X 行应用论文递推，零行一直为零。独立展开首步的 64 个稳定子和恢复符号。另报初始归一化 Choi 最小本征值、相对恒等门的初末平均保真度。初值由 (2Fₑ+1)/3 得到，末值由 1/2 加上 Bloch 线性部分迹的 1/6 得到。Choi 有负本征值的输入仅保留公式值。这些补充量均无原文数值基线。

在 qec 目录用 Python 3.10 或以上版本运行

```sh
python3 -B scripts/fern_physical_row.py --output results/fern-physical-row-20261217/metrics.json
python3 -B -m unittest discover -s tests -p test_fern_physical_row.py
```
