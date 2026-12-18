# Yan 表 18 的探测器错误分解对照

**把拆分后的边当成独立错误，能让 BP+OSD 两行靠近原文，但四项都仍超出原定范围。** [表 18](https://raw.githubusercontent.com/mlresearch/v306/main/assets/yan26g/yan26g.pdf#page=32)给出下列经典基线。沿用[完整超边对照](YAN_BP_COMPARISON.md)的物理电路、样本预算、种子和打分方法。新计算共 30 万次，每个码距三个种子各 5 万次。协议、输入和逐项结果见[运行前约定](results/yan-bp-edges-20261218/protocol.md)、[原始计数和结果](results/yan-bp-edges-20261218/metrics.json)、[对照表](results/yan-bp-edges-20261218/comparison.csv)。

| 码距 | 经典解码器 | 表 18 | 原完整超边 | 本次边际模型 | 本次减表 18，百分点 | 允许差，百分点 |
|---|---|---:|---:|---:|---:|---:|
| 3 | BP | 9.96% | 2.53600% | 1.94200% | −8.01800 | 0.11189 |
| 3 | BP+OSD | 2.05% | 1.57267% | 1.73267% | −0.31733 | 0.10607 |
| 5 | BP | 23.64% | 7.23600% | 4.02867% | −19.61133 | 0.15731 |
| 5 | BP+OSD | 1.59% | 1.01400% | 1.35067% | −0.23933 | 0.09441 |

## 拆分后保留了什么

[作者代码](https://github.com/GrahamYan/QEC-neural-decoder-benchmark/blob/aeca633b4c30022193dfe1b18a41e860d3496b87/qec_decoder/data.py#L58)使用 Stim 的 `decompose_errors=True`。一个物理错误可同时引起多条边翻转。核对每条超边的探测器集合和逻辑标记后，拆分前后的 219、1,677 条超边分别一一对应，先验最大差值 6.94×10⁻¹⁸。按分解矩阵逐列异或也能恢复所有探测器和逻辑标记。

本次在解码端用 78、502 条边代替这些超边。单边翻转率为所有涉及它的独立错误出现奇数次的概率，即 (1−∏(1−2pᵢ))/2。对不同边忽略共享来源产生的相关性。实际电路抽样保持不变。BP 的残余综合征非零率为 1.978% 和 17.95867%，加上 OSD 后都为零，仍有逻辑错误。作者没有公开经典 BP 的参数或是否作了这种独立近似，不能据此归因。图 3a 的神经网络结论不变。

## 复跑

在本方向目录执行以下命令。默认读取两份逐种子计数并重新计算指标。完整解码需按[基线环境](YAN_BP_COMPARISON.md)准备作者仓库及 Python 3.11、Stim 1.16.0、ldpc 2.4.1、NumPy 1.26.4、SciPy 1.12.0 和 Torch 2.5.1，令 YAN 指向对应的干净检出目录。

```sh
python3 -B scripts/yan_bp_edges.py --output replay/edges/metrics.json
python3 -B -m unittest discover -s tests -p test_yan_bp_edges.py
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1 python3 -B scripts/yan_bp_edges.py --source "$YAN" --output replay/edges-new/metrics.json
```
