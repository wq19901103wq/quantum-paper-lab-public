# BB72 在低噪声区和表 1 的 BP+OSD 对照

[Hu 等，表 1](https://arxiv.org/html/2502.19971v2#Sx2.T1) · [作者工程及版本](https://github.com/Fadelis98/graphqec-paper/tree/51c40743d9cb83a468c4512e34752ea807f1ce21) · [作者数据包](https://github.com/Fadelis98/graphqec-paper/releases/download/initial_submission/benchmark_result_data.zip) · [事先约定的比较方法与追加顺序](results/graphqec-band-20261215/protocol.md) · [逐点计数、旧结果和差值](results/graphqec-band-20261215/comparison.csv) · [汇总](results/graphqec-band-20261215/metrics.json) · [复算记录](results/graphqec-band-20261215/run.json)

**物理错误率 0.35% 至 0.45% 的三个点均落在预定范围内。表 1 的 0.50% 点仍有偏差。** 作者锁定版本下，基线的每逻辑位每轮错误率为 0.709657%，比原表中心高 0.044657 个百分点。三点符合预期不能推及全部噪声区，也不足以验收神经解码器。

## 原文条件与本次取值

固定 ETHBBCode [[72,12,6]] 的 Z 检查、5 轮 syndrome、电路级噪声和作者的探测器错误模型。使用作者 BP+OSD（minimum sum，最多 3000 次，OSD-CS 阶数 10），每批解码 25 次。作者配置每个进程一次采样 10000 个样本，共 8 个随机流。这里逐流运行，初始种子 424242，每流加一，不丢弃任何样本。按发布表的实际样本量停止，未模拟跨进程定时同步、累计失败数与断点恢复。全程不训练、不选权重。旧神经网络结果使用作者权重与 ZX 输入，详见[原报告](GRAPHQEC_COMPARISON.md)。

令 K 为单次采样中出错的逻辑位数，q 为 K 的均值除以 12。主指标为 (1−(1−2q)^(1/6))/2，另列整块失败概率 Pr(K>0)。同一次的 12 位可能一起错，标准误按整次采样计算。原始 CSV 只有错误块数与错误位总数。固定这两项后，让出错块的 K 尽可能均匀或尽可能靠近 1 和 12，分别得到方差的下界和上界。本地由每流 13 档计数求方差，再对主指标作一阶传播。下表的窄、宽界均取两侧标准误平方和开根号的三倍。差值小于窄界为范围内，大于宽界为超差，中间无法判定。独立抽样的近似没有校正共用随机数或作者的停止条件，不构成等效性检验。

## 结果

表中概率、差和界均以 **10⁻³** 为单位。原值取自 full_acc_results.csv（含表头第 7–10、15 行），SHA-256 为 `b1cab7acaafb7eb2b128b566cd14d606c5185910c4380b2f17e97974e40028b5`。每行两侧各 80000 次。本次新增 48 万次，其中 p=0.005 的三组分别列出，未合并。p=0.0075 复用[已有样本](results/graphqec-bposd-budget-20261211/metrics.json)。

| p 和条件 | 作者 CSV | 本地 | 本地减作者 | 窄界至宽界 | 判定 |
| --- | ---: | ---: | ---: | ---: | --- |
| 0.0035  | 1.459921 | 1.517192 | +0.057271 | 0.174033–0.203805 | 范围内 |
| 0.0040  | 2.429495 | 2.630894 | +0.201399 | 0.225738–0.265180 | 范围内 |
| 0.0045  | 4.176529 | 4.401464 | +0.224935 | 0.294845–0.348179 | 范围内 |
| 0.0050 当前版 | 6.646519 | 7.082959 | +0.436440 | 0.374045–0.443624 | 无法判定 |
| 0.0050 锁定版 | 6.646519 | 7.096571 | +0.450052 | 0.374579–0.444074 | 超差 |
| 0.0050 锁定版新种子 | 6.646519 | 6.981211 | +0.334692 | 0.372128–0.442009 | 范围内 |
| 0.0075 此前归档 | 35.943161 | 36.377788 | +0.434627 | 0.907996–1.147983 | 范围内 |

论文表 1 的 BB72 行只在 p=0.005 列给出这两种方法的结果。下表直接以论文印刷值为参照，单位也是 10⁻³。原表的误差项原样列出。上表的判定使用作者 CSV 的精确值和按整次采样估计的误差。

| 方法 | 表 1 | 本地 | 差值 |
| --- | ---: | ---: | ---: |
| BP+OSD，当前版 | 6.65 ± 0.04 | 7.082959 | +0.432959 |
| BP+OSD，锁定版 | 6.65 ± 0.04 | 7.096571 | +0.446571 |
| GraphQEC，[旧 1024 次推理](results/graphqec-comparison-grid-20261209/metrics.json) | 1.53 ± 0.02 | 1.723773 | +0.193773 |

当前版为 Stim 1.16.0 与 ldpc 2.4.1，锁定版为作者 uv.lock 中的 1.15.0 与 2.3.6。两组表 1 的整块错误分别为 6498 和 6486 次，作者 CSV 为 6116 次。版本切换后主指标变化 +0.013612 × 10⁻³。版本一起换，解码工作进程也从 3 个改为 6 个，不能据此分离库的影响。

### 为什么不能把两个版本合并成 16 万次独立采样

用相同版本在本机重建每个随机流，对按顺序排列的 10000×252 个 syndrome 位和 10000×12 个逻辑观测位分别做 SHA-256。[锁定版](results/graphqec-band-20261215/locked/inputs.json)第 0、1、2、3 流与[当前版](results/graphqec-band-20261215/table1/inputs.json)第 3、2、1、0 流的两项摘要都一致，错误位数直方图也完全一致。其余四流均无整流匹配。摘要来自事后重新采样，无法据此确定作者机器上的序列。

再用 524242 至 524249 这组新种子，锁定版得到 0.698121%，相对论文表 1 为 +0.033121 个百分点。原表采用的随机流与编译环境仍需核实。三组结果全部保留，新种子只检验对随机流的敏感性。

## 复跑

在本方向目录用 Python 3.11 标准库复算全部表格，不需要网络或第三方软件包。

```sh
python3 -m unittest discover -s tests -p test_graphqec_band.py
python3 scripts/graphqec_band.py --output results/graphqec-band-20261215/metrics.json
```

若从头生成采样，请另备上述作者工程的固定提交和解压出的 CSV。设 G、CSV 分别指向工程根目录和该文件，使用 Python 3.11.15，NumPy 1.26.4、SciPy 1.17.1、PyTorch 2.5.1、einops 0.8.2、matplotlib 3.11.2、Stim 1.16.0、ldpc 2.4.1 及其依赖。下列命令在新目录中写入数据，避免覆盖归档。首次在受限环境运行时，OpenMP 无法建立共享内存（错误 179），没有产生有效数据。改在可用共享内存的 CPU 环境执行。两个旧版包的[哈希](results/graphqec-band-20261215/versions.txt)对应本次 macOS arm64 的 CPython 3.11 轮子。其他平台须从同一上游 uv.lock 核对对应平台的哈希，随机数序列可能不同。

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
D=$(mktemp -d)
B=scripts/graphqec_bposd_budget.py
python3 "$B" --upstream "$G" --author-csv "$CSV" --output "$D/raw" --rates .0035 .004 .0045 --workers 6
python3 "$B" --upstream "$G" --author-csv "$CSV" --output "$D/table1" --rates .005 --workers 3
python3 scripts/graphqec_band.py --sampler "$G" --output "$D/table1/inputs.json"
python3 -m pip install --target "$D/old" --no-deps --require-hashes -r results/graphqec-band-20261215/versions.txt
export PYTHONPATH="$D/old"
python3 "$B" --upstream "$G" --author-csv "$CSV" --output "$D/locked" --rates .005 --workers 6
python3 scripts/graphqec_band.py --sampler "$G" --output "$D/locked/inputs.json"
python3 "$B" --upstream "$G" --author-csv "$CSV" --output "$D/alternate" --rates .005 --seed 524242 --workers 6
```

原始命令、版本和模型配置见[三点](results/graphqec-band-20261215/raw/run.json)、[表 1](results/graphqec-band-20261215/table1/run.json)、[锁定版](results/graphqec-band-20261215/locked/run.json)和[新种子](results/graphqec-band-20261215/alternate/run.json)。前三项沿用公开提交 [5e545bfd](https://github.com/wq19901103wq/quantum-paper-lab-public/commit/5e545bfd50fa89ff87a167a8f626dea1ddd57700) 的[采样程序](scripts/graphqec_bposd_budget.py)。本次增加可选起始种子，默认值仍从作者配置读取。
