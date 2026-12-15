# Peters 等新版图 4c 的十二条摩擦曲线

**冻结策略下，12 条曲线的 764 个点和 48 项汇总值全部吻合。** 此前大网络的 109 个点超差。仅将第二层 64×64 的线性运算分为四组，每组计算连续 16 行，重新仿真 16,000 回合。沿用另五类控制器的 80,000 回合。合并后与作者归档同为 468,902 对穿越记录，529 个数组逐项相等，曲线最大绝对差为 0。

这里的图号来自[作者 af85637 版](https://github.com/math2peters/deep_RL_cavity_feedback_cooling/tree/af8563734883c9922476a176fb42d72713aafc60)，与 [arXiv 初稿](https://arxiv.org/abs/2606.30765v1)和早期仓库有区别。[旧版仿射策略从头训练](PETERS_AFFINE_COMPARISON.md)仍有三个时点超差，整篇维持部分复现。

## 从输出形状找到线索

核对作者版本后，在 GitHub README 搜论文编号与仓库名，没有找到更直接的替代实现。沿作者 [evaluate_friction.py](https://github.com/math2peters/deep_RL_cavity_feedback_cooling/blob/af8563734883c9922476a176fb42d72713aafc60/scripts/evaluate_friction.py) 追到 [FrozenActor](https://github.com/math2peters/deep_RL_cavity_feedback_cooling/blob/af8563734883c9922476a176fb42d72713aafc60/src/evaluation/fig4.py#L130-L154)。两种网络共用一套前向计算。小网络全部吻合，偏差只出现在宽度 64 的网络。此前切换 Python、NumPy 和 Torch 版本，三例穿越次数差仍存在。

保留 28 维观测、权重、激活、动作重缩放和种子，按层改变矩阵运算方式。标准工况、训练种子 11、初温 500 μK、前十个回合共有 50 对穿越。28 组计算中，原运算只对上 7 个速度、1 个力。只有第二层按 16 行分块将 100 个数全部对上。首轮诊断使用了作者数据，故另在两种工况、五个训练种子和四档温度上复跑全部 40 组，不针对单点改动。[28 组明细](results/peters-kernels-20261215/probe.csv) · [三例对数差由 −1、−1、+1 变为 0](results/peters-kernels-20261215/cases.csv)

## 原图主指标

按[前次原模型](PETERS_UPDATE_COMPARISON.md)的 domokos-corrected-v5 噪声，每回合最多 45 步。计算同向连续穿越阱中心的平均阻力分量，使用 0.01 m/s 高斯核，每档有效样本至少 300。数值来自作者 Fig4.json 与穿越数组，单位为 m/s²。逐点容差仍为 10⁻¹⁰。

| 大网络指标 | 作者 | 分块后 | 差值 |
| --- | ---: | ---: | ---: |
| +25 MHz 峰值 | 380.743392 | 380.743392 | 0 |
| +12.5 MHz 峰值 | 369.942019 | 369.942019 | 0 |
| +25 MHz，0.14 至 0.16 m/s 均值 | 307.771466 | 307.771466 | 0 |
| +12.5 MHz，0.14 至 0.16 m/s 均值 | 169.244138 | 169.244138 | 0 |

前次最大偏差为 +0.074350 m/s²。分块前后模型在实数域等价，在本机改变了浮点结果。本次证明这个改动足以恢复数据，作者生成归档时的底层计算路径仍未知。这项结果只覆盖冻结权重与指定种子。

[完整条件和命令](results/peters-kernels-20261215/protocol.md) · [逐点含原运行](results/peters-kernels-20261215/curves.csv) · [汇总对照](results/peters-kernels-20261215/comparison.csv) · [指标](results/peters-kernels-20261215/metrics.json) · [仿真代码](scripts/peters_kernels.py) · [测试](tests/test_peters_kernels.py)
