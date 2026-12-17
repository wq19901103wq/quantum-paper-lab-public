# Smith 与 Smolin 图 1：非对称独立错误率

**沿正文的大小关系取 `qx/qz=9` 计算，最优长度为 33，零速率阈值为 0.2951707204，符合图注的 `.295±.0005`；hashing 阈值为 0.2735895294，严格低于 `.274`。** 按图注字面 `qz/qx=9` 独立计算时，最优长度为 1，阈值为 0.2735895294，不能同时解释图中 Z-cat 码在散列阈值之后仍保留的正速率。两种条件都保留在结果里。

[协议与复跑命令](results/smith-rates-20261217/protocol.md) · [766 个原图顶点逐点比较 CSV](results/smith-rates-20261217/comparison.csv) · [完整指标、逐长度根与校准信息](results/smith-rates-20261217/metrics.json) · [计算脚本](scripts/smith_rates.py) · [unittest](tests/test_smith_rates.py)

## 原文条件和计算

复算对象是 arXiv:quant-ph/0604107v2 第 3 页图 1，原文版本与图 2 的既有记录相同。图注称该码为 Z-cat，横轴是总错误概率 p，曲线是 hashing rate 与 `max over m≤33`。原图读数来自现有 `results/smith-rates-20261217/reference.csv`；本文不改原始坐标或 `read_smith_rates.py`。

实现前查阅了本地论文条目、作者代码状态以及图 2 的 `smith_smolin.py`、`cat_capacity.py`。本地目录未确认作者源码；图 2 程序的退极化信道概率不能替代本图独立 X/Z 翻转模型，因此复用其全综合征与阈值记录约定，按本图公式独立计算。

独立 X、Z 翻转率为 qx、qz，并使用正文的映射 `px=qx(1-qz)`、`py=qx*qz`、`pz=qz(1-qx)`，因此 `p=qx+qz-qx*qz`。Z 型重复码纠正 X 错误，保留全部 X 综合征，逻辑 Z 是物理 Z 奇偶。速率按每个物理位的相干信息 `[1-H(X_logical|syndrome)-H(Z_logical)]/m` 计算，绘图值截在零。每个总 p 都对 m=1..33 取逐点最大值；每个长度的零点和 hashing 零点分别二分，不以图注数字作为迭代起点。无训练和抽样。

[图注](https://arxiv.org/pdf/quant-ph/0604107v2#page=3)的表述为： “Best Z-cat code rates for independent phase and amplitude errors with q_z/q_x=(p_z+p_y)/(p_x+p_y)=9 (and where p=p_x+p_y+p_z). The optimal m increases with p. m=33 gives the best threshold of ≈.295, compared to a hashing threshold less than .274. The rule of thumb m≈1/p_z gives an estimated m=36, not far from the optimum.” 由于原文同时写出比值方向和 `qx≫qz` 的正文关系，两种方向分别计算，没有只保留吻合者。

## 阈值结果

| 参数解释 | 最优包络阈值 | 阈值处 m | hashing 阈值 | 与图注判据 |
|---|---:|---:|---:|---|
| 字面 `qz/qx=9` | 0.2735895294 | 1 | 0.2735895294 | hashing `<.274` 通过；最佳阈值不在 `.295±.0005` 内 |
| 正文方向 `qx/qz=9` | 0.2951707204 | 33 | 0.2735895294 | 两项均通过；最佳阈值比 .295 高 0.0001707204 |

两条方向下的 hashing 阈值相同，是因为 hashing 表达式 `1-H2(qx)-H2(qz)` 在交换 qx 与 qz 后不变。完整 JSON 保存每个 m=1..33 的独立零点；逐点 CSV 对两种解释都保存 766 个原图坐标处的 hashing 速率、包络速率、选中 m 和差值。

在横轴七个带标签刻度之间 `.24.. .30` 内，正文方向的包络与读出的曲线差值范围为 `−5.12×10⁻⁵` 至 `+1.71×10⁻⁵`，小于原线半宽对应的速率 `9.97×10⁻⁵`；hashing 曲线差值范围为 `−5.18×10⁻⁵` 至 `+1.71×10⁻⁵`。字面方向的包络差值达到 `−0.01290`，与图形曲线不符。图中阈值结论因此支持正文方向，但这不能消除图注比值方向与正文关系之间的文字冲突。

## `m≈1/pz` 的参数核对

按明确给出的物理 Pauli 映射，在正文方向阈值处 `pz=qz(1-qx)=0.0220580`，所以 `1/pz≈45.335`，不等于图注估算 36。若这里的 `p_z` 实际指独立相位翻转参数 qz，则阈值处 `qz=0.0303459`，`1/qz≈32.953`，与长度 33 接近。指标中并列保存两者；现有文字不足以确认图注符号是否采用后一种简写。

## 读图、交叉检查与限制

横轴用七个刻度做最小二乘拟合，端点标定纵轴；所有原始顶点与坐标仍完整保留。半线宽 3 个 EPS 纵坐标单位折算为速率 `9.97×10⁻⁵`。对照 EPS 第 199–263 行，最右的 0.30 刻度 x=4690 在图框以内。图框跨 x=699 至 4865，裁剪命令为 `699 307 4167 3333 rc`。最右顶点 x=4866 单列并保留。

| 取点范围 | 顶点数 | 两种方向的散列线各通过 | 图注方向的最优速率 | 正文方向的最优速率 |
|---|---:|---:|---:|---:|
| 0.24 至 0.30 刻度间 | 631 | 631 | 213 | 631 |
| 图框内 | 765 | 765 | 347 | 765 |
| 全部路径 | 766 | 766 | 348 | 766 |

正文只给出 qx 远大于 qz 的方向。比值大小 9 取自图注。按字面方向求出的阈值比 0.295 低 0.02141047。两种方向的散列阈值均比 0.274 低 0.00041047。正文另以 1/qz 讨论近似码长。若在散列阈值而非最优点处计算，正文方向给 1/qz≈35.63，接近图注的 36。这是可能的取值位置，原文没有写明取点。

[运行记录](results/smith-rates-20261217/run.json) · [原图坐标](results/smith-rates-20261217/reference.csv) · [图 2 的原始对照](SMITH_SMOLIN_COMPARISON.md)

在 qec 目录下用 Python 3.11 运行。首条命令仅在需要从[作者源包](https://arxiv.org/src/quant-ph/0604107v2)重新读图时使用。

```sh
python3 -B scripts/read_smith_rates.py Indep10PercentBestRateFig.eps replay-reference.csv
python3 -B scripts/smith_rates.py --output replay/smith-rates/metrics.json
python3 -B -m unittest discover -s tests -p test_smith_rates.py
```

unittest 独立枚举 m=1..6 的全部 X 错误字符串并按综合征分组，与解析公式比较；另检查两个比值、总 p 映射、m=1 时与 hashing 恒等、766 个坐标、每种解释的 33 个根和结果文件。此任务只对照图 1 的指定重复码模型和图形，不代表论文整体复现，也不证明其对任意量子码最优。作者原始仿真代码未在本轮另行检索或取得；图形曲线按图中坐标读取。
