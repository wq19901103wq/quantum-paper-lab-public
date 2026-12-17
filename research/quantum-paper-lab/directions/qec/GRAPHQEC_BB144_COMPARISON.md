# GraphQEC 表 1 的 BB144 网络解码

## 全量网络结果

[Hu 等 v2 表 1](https://arxiv.org/pdf/2502.19971v2#page=15)的物理错误率为 0.005。使用首发的 BB144 权重，按式 S11 换算每逻辑位每周期错误率。

**BB144 全部 40 万次中有 1,277 次出错、错 5,465 位。每逻辑位每周期错误率 0.0000949776，相对首发计数判定为相容。** 16 条独立流各取 25,000 次。逐流比对后，先前报告的 4,000 次全部位于此次计数内，新增 396,000 次。BP-OSD 复用既有的 80,000 次，不和网络配对。

| 方法 | 计分次数 | 表 1 | 首发换算 | 本次 | 本次减表 1 | 本次减首发 |
|---|---:|---:|---:|---:|---:|---:|
| GraphQEC | 400,000 | 0.0000955000 | 0.0000955344 | 0.0000949776 | -0.0000005224 | -0.0000005567 |
| BP-OSD | 80,000 | 0.0017400000 | 0.0017378751 | 0.0018611585 | +0.0001211585 | +0.0001232834 |

网络首发计数为 1,273 个错块、5,497 个错位。本次多 4 个错块，少 32 个错位。以整次为统计单元，保留 12 个逻辑位间的相关性。网络的本地标准误为 0.0000030132。首发未列逐次分布，网络的三倍合并标准误介于 0.0000121213 和 0.0000153155。按事前约定，绝对差小于下界为相容，大于上界为超差，其余为未定。

网络与首发换算值的绝对差为 0.0000005567，小于下界。基线的绝对差约 0.00012328，同样小于其[下界 0.00013052](GRAPHQEC_BB72_COMPARISON.md)。本次只对照固定权重的解码精度。未按原预算重训，也未还原作者的动态停机过程，整篇仍为部分复现。

[汇总指标](results/graphqec-bb144-full-20261218/metrics.json) · [全部分块](results/graphqec-bb144-full-20261218/counts.json) · [差值](results/graphqec-bb144-full-20261218/comparison.csv) · [运行条件](results/graphqec-bb144-full-20261218/run.json) · [判据](results/graphqec-bb144-full-20261218/protocol.md)

在 qec 目录用 Python 3.11 标准库复算全部计数。重新运行作者网络的方法见下文。

```sh
python3 -B scripts/graphqec_bb144_full.py --output replay/bb144-full/metrics.json
python3 -B -m unittest discover -s tests -p 'test_graphqec_bb144*.py'
```

## 首批进度记录

**首批 4,000 次中有 12 次出错，共错 51 位。** 这是[预定预算](results/graphqec-bb144-20261216/protocol.md)的 1%。涉及错误的样本太少，首批单独不作达标判断。另列 [BB144 的 BP-OSD 基线](GRAPHQEC_BB72_COMPARISON.md)，沿用原先跑完的 80,000 次，不纳入本次样本量。

| 解码器 | 论文 | 首发计数换算 | 本次 | 本次减论文 | 本次减首发 | 本地整次标准误 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GraphQEC，进度 4,000/400,000 | 0.0000955 | 0.0000955344 | 0.0000886280 | −0.0000068720 | −0.0000069063 | 0.0000279629 |
| BP-OSD，80,000/80,000 | 0.00174 | 0.001737875 | 0.001861158 | +0.000121158 | +0.000123283 | 0.0000321618 |

[Hu 等 v2 表 1 与式 S11](https://arxiv.org/pdf/2502.19971v2)的物理错误率为 0.005，单位是每逻辑位每周期的错误概率。[首发](https://github.com/Fadelis98/graphqec-paper/releases/tag/initial_submission)的 full_acc_results.csv 第 241 行记录 400,000 次、1,273 次出错、5,497 个错位，[参考表](references/graphqec-table1.csv)保留印刷数和原始错位数。以 q=错位数/(12×次数)，r=rmax+1=12，取 [1−(1−2q)^(1/r)]/2。保留每次错 0 到 12 位的直方图，计算标准误时同一次的 12 位相关。原始网络一行的印刷误差为 0.0000013。仅在全量时，按首发错块数和错位数确定平方和范围，比较两组结果的差值与三倍合并标准误上下界。

## 如何确定模型与样本

沿表 1 的码名查到首发 BBcode.zip 内的 BB144/pretrain.json 和唯一检查点。对比[公开 benchmark 配置](https://github.com/Fadelis98/graphqec-paper/blob/121405599013db25a669f3c9b7f48da10484ddff/configs/benchmark/graphqec_acc/BB144_high.json)，去掉检查点路径后模型字段完全一致。沿用前次已比对首发的电路版本。载入网络时分别检查 Tanner 图的两套索引，再严格载入 28,060,337 个参数。[后来发布的最小示例](https://github.com/Fadelis98/graphqec-paper/blob/121405599013db25a669f3c9b7f48da10484ddff/scripts/minimal_bb144_example.py)采用不同噪声点与统计变换，本次沿用[原版错误率定义](https://github.com/Fadelis98/graphqec-paper/blob/51c40743d9cb83a468c4512e34752ea807f1ce21/graphqec/benchmark/utils.py#L59-L66)。

每条流一次生成 25,000 份 ZX 输入，种子 424242 至 424257，每份 1,728 个探测位和 12 个逻辑真值。首批取每流前 250 份，和全量样本重叠。先导试算用第 0 流首 50 份比较 CPU 与启用部分算子回退的 Metal，600 位判定相同，概率最大差 0.0160851。正式计算只用 CPU，批量 50。重跑时按流和块序号跳过配置一致的完整块。固定样本量、未复原首发的动态停止条件，没有重训、挑权重或测速对照。

[分流计数和摘要](results/graphqec-bb144-20261216/counts.json) · [完整数值](results/graphqec-bb144-20261216/comparison.csv) · [环境和文件版本](results/graphqec-bb144-20261216/run.json)

## 复跑

在 qec 目录，以下命令只复算首批 4,000 次。全量计数复算见页首。

```sh
python3 -B scripts/graphqec_bb144.py --output replay/summary/metrics.json
python3 -B -m unittest discover -s tests -p test_graphqec_bb144.py
```

重新解码使用[原模拟环境](GRAPHQEC_VERSIONS_COMPARISON.md)和 [CPU 实现](scripts/graphqec_cpu.py)。实测 Python 3.11.15、NumPy 1.26.4、SciPy 1.12.0、Stim 1.15.0、ldpc 2.3.6、PyTorch 2.5.1、einops 0.8.1、safetensors 0.8.0。将 src 设为作者仓库的完整克隆路径，在干净检出 51c40743d9cb83a468c4512e34752ea807f1ce21 上运行，需有上面配置的 Git 对象。把 weights 设为首发压缩包解出的 BB144 目录，含 pretrain.json 和 pretrain_latest/model.safetensors。权重与上游程序不随库分发。

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
python3 -B scripts/sample_graphqec_bb144_nn.py --upstream "$src" --weights "$weights" --output replay/blocks --blocks 1
python3 -B scripts/graphqec_bb144.py --blocks-dir replay/blocks --output replay/first/metrics.json
```

全量时把上面第一条 Python 命令改为 `--blocks 100`，原目录可续算。可按内存设置 `--workers N`，逐个启动 `--worker 0` 到 `--worker N-1`，每个进程负责互不重叠的流。全部完成后运行下式，少一块就会停止。

```sh
python3 -B scripts/graphqec_bb144.py --blocks-dir replay/blocks --full --output replay/full/metrics.json
```
