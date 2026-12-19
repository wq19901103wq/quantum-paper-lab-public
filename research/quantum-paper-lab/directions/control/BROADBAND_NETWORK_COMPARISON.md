# 图6独立四模腔噪声仿真

**图6逐点与五峰达标；连续带宽仍仅1/5符合原±0.05。** 用图4式(27)–(35)的两台独立无损双模腔散射解构造四模真空噪声，实际传播中继Bell测量与末端单位增益传态，二次方差最小化前馈增益；未调用式(71)闭式。398个量子顶点、25个经典线点和5个正文峰值均在半线宽或原精度内；对称性与临界极限通过。步长0.1离散扫描5/5吻合只作已知诊断，不替代连续判定。

来源：van Loock、Braunstein、Kimble，[Broadband teleportation](https://doi.org/10.1103/PhysRevA.62.022309)，[预印本v2](https://arxiv.org/pdf/quant-ph/9902030v2) 图4、图6及式(27)–(35)、(68)–(71)。沿用[原比较](BROADBAND_COMPARISON.md)、[腔场对照](BROADBAND_CAVITY_COMPARISON.md)、[阈值对照](BROADBAND_THRESHOLD_COMPARISON.md)及既有公开实现检索（未找到作者实现）。[reference.csv](results/broadband-20261214/reference.csv)校验SHA-256后用全部图6顶点；经典基线F=0.5。

固定模型：γ+ρ=2、γ=2、κ=ε、Ω=ω频域耦合腔方程直接求复散射G、h；吸收共同散射相位后，两相同源提供四路独立真空X/P噪声。中继测`x_ap−x_bp`与`p_ap+p_bp`，增益k前馈至保留模，末级单位增益传态，`F=1/sqrt((1+Nx)(1+Np))`。每频率最小化二次总方差`Nx+Np`（含k=0、1）。临界点ε=1、ω=0取极限F=1、k=1、Nx=Np=0。详见[协议](results/broadband-network-20261216/protocol.md)。

另按预印本号和论文题名查找实现。式 (78) 引用的 [1992 年 Applied Physics B 论文](https://doi.org/10.1007/BF00325015)未取得可读全文。同组同期 [PRL 的图 2 和图 3](https://authors.library.caltech.edu/api/records/x6hzp-11v78/files/OUZprl92.pdf/content#page=2)明确给出 1.1 MHz，不能据此把频率改为 1.229 MHz 来凑足 0.56。仍保留原文归一化频率和式 (62) 换算值 0.501266 的差异。

## 原图与正文对照（差值为本次减原文）

| 泵浦ε | 峰值原文 | 本次 | 差值 | 带宽原文 | 连续本次 | 差值 |
|---:|---:|---:|---:|---:|---:|---:|
| 0.1 | 0.52 | 0.519606 | -0.000394 | 1.2 | 1.271556 | +0.071556 |
| 0.2 | 0.57 | 0.573964 | +0.003964 | 2.6 | 2.674642 | +0.074642 |
| 0.4 | 0.74 | 0.737812 | -0.002188 | 4.2 | 4.241158 | +0.041158 |
| 0.6 | 0.89 | 0.889273 | -0.000727 | 5.2 | 5.338645 | +0.138645 |
| 1.0 | 1.0 | 1.000000 | 0.000000 | 6.8 | 6.969113 | +0.169113 |

- 图6量子曲线：398/398点在原图半线宽内，最大绝对差1.996×10⁻⁵；经典线25/25点，最大绝对差1.633×10⁻⁶。
- 峰值：5/5符合原精度（非精确值±0.005，ε=1精确值±1e-9）。
- 连续带宽：仅ε=0.4的|差|≤0.05，1/5通过。步长0.1、从零起最后F≥0.51点乘2的离散诊断为5/5吻合（与正文差约0），只解释差距，不改连续结论。
- 模型核验：散射Bogoliubov关系最大误差8.88×10⁻¹⁶；正负频率保真度与增益最大差0；临界极限及ε=1、ω=10⁻⁴（F=0.999999995）、ε=1−10⁻⁶、ω=0（F=0.9999999999995）趋近通过。独立测试另与式(71)闭式交叉核对，最大差在1e-9内，生产计算不引用闭式。

## 局限与程序

模型仅含线性无损腔场噪声、独立真空与理想探测，吸收共同散射相位，不含器件失配、额外损耗、相位噪声或硬件；原图顶点受EPS离散坐标与半线宽限制。连续带宽系统性偏宽，1/5达标；式 (62) 的频率换算差异仍保留。原文没有说明取样步长。 [整篇按推断步长 0.1 复算正文约数后达标](BROADBAND_COMPARISON.md)。

依赖 Python 3.11 标准库，无随机、训练或外部包；不导入旧求解器。在 `directions/control` 运行：

```sh
python3 -B scripts/broadband_network.py --output "$TMPDIR/broadband-network/metrics.json"
python3 -B -m unittest discover -s tests -p test_broadband_network.py
```

[程序](scripts/broadband_network.py) · [测试](tests/test_broadband_network.py) · [固定协议](results/broadband-network-20261216/protocol.md) · [指标](results/broadband-network-20261216/metrics.json) · [逐点表](results/broadband-network-20261216/comparison.csv) · [运行记录](results/broadband-network-20261216/run.json) · [原比较](BROADBAND_COMPARISON.md)
