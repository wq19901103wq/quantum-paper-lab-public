# Fern 五位码纯双 Pauli 阈值协议

## 目标与比较

原文主指标为自适应保留综合征后，逻辑条件 Shannon 熵达到 1 bit 时的物理噪声阈值。原文 Jesse Fern, arXiv:quant-ph/0703258v3，第 5 页 §IX 报告该阈值处五位码熵从 `(p,0,p)` 噪声的 0.993 bit 起可超过 1。本次计算纯双 Pauli 通道 `(I,X,Y,Z)=(1−2p,p,0,p)` 的 0、1、2 级阈值，并在各阈值报告物理四元熵及相对 0.993 bit 的差。0.0005 bit（半个末位）只作有限层参照，不作为极限判据。

## 模型、基线与选取

模型为 iid Pauli 物理噪声与 Fern 自适应五位 `[[5,1,3]]` 码综合征递归。0 级为无编码物理信道熵。1 级枚举全部 16 个综合征的四元联合概率。2 级保留内层综合征后再组合五个区块。主比较对象是论文的 0.993 bit 报告值。原文没有本通道单独的数值基线。沿用 `scripts/fern_adaptive.py` 的综合征增量、逻辑轴次序与 `outer_orbit_entropy`，仅合并四个有序整数权重均相同的行，不交换 Pauli 轴。

## 预算和运行

概率以 `2^50` 整数刻度表示，根区间固定为 `[0.09,0.13]`，每层二分 36 次。编码层对每个二分网格点精确枚举单层 `4^5` 个错误串。二层按五位循环旋转将 1024 个有序四类组合归并为轨道，逐轨道调用既有 XOR 递推。无抽样、训练或参数挑选。一级结果另与逐综合征直接计算对照，总质量应为 1。

从 `directions/qec` 运行。

```sh
python3 -B scripts/fern_five_two.py --output replay/fern-five-two/metrics.json
python3 -B -m unittest discover -s tests -p test_fern_five_two.py
```

## 适用范围

只报告有限层计算。0.993 的原文数值经过舍入，不能据半末位差推断收敛极限。没有涉及 Steane 码或表 III。
