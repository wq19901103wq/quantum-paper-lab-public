# Snowflake 逐轮解码运行约定

日期：2026-11-01。任务是复用作者 localuf，取得逐层输入、持续状态、底层修正输出和同模型 FM(UF) 对照。本文件在正式采样前固定设置；结果见后续运行文件。不接入中性原子丢失数据，也不新增训练。

## 原文与代码

![两种持续解码怎样共用比较条件？ 同一表面码噪声设置，预先固定码距、流长度及指标分母 → 分为「Snowflake，在持续窗口中逐层推进」和「FM(UF)，沿作者基线处理同模型的数据流」两路 → 同口径计数，保留逻辑翻转、运行范围与成本。](figures/snowflake-protocol.svg)

- Tim Chan，*Snowflake: A Distributed Streaming Decoder*，arXiv:2406.01701v3（2026-03-15），Quantum 10, 2033。[正文](https://arxiv.org/html/2406.01701v3)，重点 §4、§5、Appendix A、D、E。
- [localuf](https://github.com/timchan0/localuf/tree/daf81a10ed5d201c0bcaf6a1d5cdc6563a06b96c)，commit `daf81a10ed5d201c0bcaf6a1d5cdc6563a06b96c`，3.4.4，MIT。只调用作者 `Surface`、`Snowflake`、`UF`、`Frugal.run` 和 `Forward.run`，不重写算法。
- 采用非旋转表面码 Z memory、电路级 balanced noise，物理故障参数 `(p_M,p_1,p_2)=(8/15,4/5,1)p`。调用 `parametrization='balanced', demolition=False, monolingual=False`。库内部四类边概率系数不是这三个物理参数本身。

## 方法、指标和预算

| 项目 | 原文 | 本地采用范围 |
| --- | --- | --- |
| 方法 | Snowflake、2:1 生长、frugal 提交 c=1、缓冲 b=2 floor(d/2) | 相同；`unrooter='full'`、默认邻居顺序；显式 `merger='slow'`，按 Appendix D.3 先 syncing 后 flooding。当前库默认 fast，不能默用默认并称完全同论文 |
| 准确率基线 | FM(UF)，c=b=d | 作者 `Forward` + `UF(dynamic=False,inclination='default')`；没有替换为 MWPM 或 west 倾向变体 |
| 主指标 | `f_hat=l*d/n_rounds`，每 d 轮逻辑翻转频率 | 用作者返回 `(m,slenderness)`，计算 `m/slenderness`；奇数 d、本设置下 `slenderness=n+2`，预热和末端有噪声轮计入分母 |
| 规模 | Fig.1 d=3,5,…,17，多档 p；每点 10⁴–10⁷ 组 d 轮 | d=3,5、p=0.005；每种方法每个码距 3 条独立流，各 n=10000 组 d 轮，见下节 |
| 论文速度 | Snowflake 与 FM(Macar) 的分布式 timestep 比较 | 本轮只记录作者 Snowflake 返回计数及 Python 墙钟/CPU/RSS；UF 墙钟不是论文速度基线，不换算硬件时钟 |
| 训练 | 无 | 无训练或权重选择 |

每次运行是一条连续长流，不能把每 d 轮当作独立 Bernoulli shot。正式结果报告每条流的翻转计数、分母、频率，以及跨独立种子的均值与标准差；不套用独立 shot 的 Wilson 区间。两方法采样同一模型但不是同一条错误轨迹，不做配对统计。所有正式种子都保留，不选最好结果，不因效果大小追加样本。

`random.seed` 固定噪声采样，`PYTHONHASHSEED=0` 一并记录。但作者 UF 的 `active_clusters` 是对象集合，`BaseCluster` / `_Cluster` 没有自定义散列或相等方法，其遍历顺序不由这两个种子完全固定。保留原算法，不强行排序；种子不能保证跨进程的 UF 修正及统计结果逐条相同。Snowflake 的短流另用相同 syndrome 重放检查输出。

`Frugal.run` 保留作者预热、n*d 稳态轮、末端 d 个有噪声轮以及 2h 个无噪清空轮。`Forward.run` 沿用自己的起止边界。主运行不存完整节点历史；短示例另用作者 `log_floor_history` 记录每轮移出的底层修正 bitstring，并存位序到图边的映射。图边含时间方向，不等于可直接下发装置的数据比特门指令。真值统计 `pairs` 不作为独立修正输出。

## 正式预算

2026-11-01，正式结果产生前固定：d∈{3,5}、p=0.005、方法为 Snowflake 与 FM(UF)，每格 3 条独立流，每条 n=10000 组 d 轮，共 12 条。种子标签为 101、102、103；实际 Python 种子为 `label + 10000*d + 1000000*method_index`，Snowflake 的 method_index=0，FM(UF)=1。每条主指标分母为 10002 组，每格汇总分母为 30006 组。

依据 [pilot](results/snowflake-pilot-20261101/run.json) 中每 100 组的模拟墙钟：d=3 两方法分别约 0.053/0.019 秒，d=5 约 0.511/0.094 秒，正式模拟预估约 203 秒；统一 runner 超时设为 900 秒。pilot 只估成本，不纳入正式效果，也未依据其错误率选配置。全部正式种子保留，不追加网格或择优选结果。

## 运行与成本

环境独立放在 `.venv-snowflake`，以免改变既有中性原子模型环境。记录版本、上游 commit、脚本哈希、每条流的构造/运行墙钟与 CPU 时间、进程累计峰值 RSS。峰值 RSS 不是方法独享内存；计时不含依赖下载和安装，不是读出到反馈的端到端延迟。

前置过程包括公开论文和源码检索、正文/checkout 下载、依赖安装和作者测试。它们与正式解码耗时分列。先运行作者已有的 Frugal、Forward、Snowflake 集成测试，再以零噪声作基本运行检查。失败目录原样保留。

本次状态最多为小范围作者代码复跑；不据两个小码距宣布重现阈值、全网格寿命平均提高 24.9(5)% 或硬件实时性能。既有中性原子神经解码仍为部分复现，身份不变。
