# AlphaQubit 的第三方训练标签能否逐条配对

从 [GitHub 同名项目](https://github.com/search?q=AlphaQubit&type=repositories) 追到 [archboy03 的训练数据生成器](https://github.com/archboy03/AlphaQubit_Project/blob/8f8fa2beeee53fbd08a7e7ee23124b24ea9bfac0/data_generation_types/generate_SI1000_data.py#L15-L62)。该项目分别生成原始测量和逐轮逻辑标签，使用相同的随机种子。这里独立检查 25 轮电路终轮能否逐条对应。

| 噪声 p | 样本 | 同种子终轮标签不一致 | 同种子探测记录不一致 | 不同种子标签不一致 |
| --- | ---: | ---: | ---: | ---: |
| 0 | 12,288 | 0 | 0 | 0 |
| 0.003 | 12,288 | 0 | 0 | 4,269 |
| 0.008 | 12,288 | 0 | 0 | 5,941 |

三档均与同一条记录转出的标签及末端三个数据位的逻辑奇偶相符。在零噪声下，换种子也会碰巧一致。这个对照能检查有噪声时的终轮配对。中间轮重建使用了长度不同的电路，尚不能沿用此结论。

[原文](https://doi.org/10.1038/s41586-024-08148-8)比较每轮逻辑错误率。这里采用第三方简化 CSS/CX 电路，未进入软读出和网络训练，既不提供论文 Pauli+ 指标的估计，也不填补原训练预算。原比较保留在[主报告](ALPHAQUBIT_COMPARISON.md)。

[九组结果](results/alpha-trajectory-20261215/comparison.csv) · [汇总](results/alpha-trajectory-20261215/metrics.json) · [复跑](results/alpha-trajectory-20261215/protocol.md)
