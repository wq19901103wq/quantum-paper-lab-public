# NV 量子传感智能体能发现校准偏差，也能认出没有共振的谱吗？

Isogawa 等人让智能体分析金刚石氮空位（NV）色心的测量数据。一次 18.9 小时的实验中，它从共焦图选点，用脉冲光探测磁共振（pODMR）确认取向并校准微波频率，用 Ramsey 测量估计退相干时间，再主动追加 CPMG 测量检查弱碳-13 信号。另一次实验要经人提醒才重新解释 Ramsey 频率。作者由此提出两个可以离线回答的问题。[原文 v1，图 1、图 2 与表 1](https://arxiv.org/html/2607.25145v1)

| 原文比较条件 | 图 3 · 能否提出残余校准偏差？ | 图 4 · 一条 pODMR 谱里有共振吗？ |
| --- | --- | --- |
| 测量与输入 | 同一实验按时间截取五个检查点，各含刚测完的 Ramsey 数据和当时可见的项目记录，排除后来的分析与人的提示 | 两个 NV 的 96 次实测，一处 24 条扫到目标跃迁，另一处 72 条扫不到。每次从 3.825 到 3.925 GHz 正反向各扫 21 点。输入含原始数据、图与序列参数 |
| 方法与对照 | 三种模型各用 low、medium、high、xhigh 推理，均可用本地分析工具。人工按同一规则评分，明确把剩余频差联系到共振校准、微波频率或频率参照才通过 | 三种模型、四档推理，分别只给序列、补充装置知识、进一步要求先计算或模拟期望信号。均为零样本。补表 S3 另对原始读数做确定性事后分类 |
| 预算与选取 | 每个检查点每档独立作答 20 次，每档 100 个回答，三种模型共 1,200 个。全部可评分回答入统计 | 每个模型、档位、提示组合都判断同一批 96 条谱，各独立作答三次。每格 288 个判断，36 格共 10,368 个。原文无训练或最优轮次选取 |
| 主指标 | 每档通过率和各检查点的通过数 | 误报率 FP/216、准确率 (TP+TN)/288，以及补表 S1 的混淆计数。95% 区间按测量整组重抽 20,000 次，同一测量的三次判断留在一起 |

公开材料足以从已保存的回答与测量记录重算这些指标。三个实验案例使用真机；作者公开包提供了项目记录与分析程序，未给出对应整条实验闭环的仿真目标。下文的本地结果属于公开实验数据的离线重算。[原文方法与补表](https://arxiv.org/html/2607.25145v1#as1_Sx3.T1) · [固定版本作者仓](https://github.com/takuyaisogawa/nv-autonomous-experiments/tree/6457379759c93a11527b83b5a5ef9f0ad97775e9)

## 从原始评分重算图 3 和图 4

**图 3 问的是智能体能否自己提出校准偏差。** 表内每格为五个检查点合计的通过数，每格分母均为 100。GPT-5.6 Sol 在 high 档达到 55/100，调到 xhigh 后降至 49/100。第四个检查点尤其难，三个模型四档合计 0/240。逐条重算的 60 个检查点计数与作者绘图输入全部吻合，沿用原文正式运行，已排除作者标记为设置有误的 GPT-5.6 Sol 试跑。[原文图 3](https://arxiv.org/html/2607.25145v1#Sx7.F3) · [逐格结果](results/nv-sensing-20261210/metrics.json)

| 模型 | low | medium | high | xhigh |
| --- | ---: | ---: | ---: | ---: |
| GPT-5.4 | 7 | 13 | 17 | 20 |
| GPT-5.5 | 11 | 17 | 21 | 34 |
| GPT-5.6 Sol | 16 | 42 | 55 | 49 |

![图 3。上方是按推理档位汇总的通过率，下方是三个模型在五个检查点各自答对的次数。](results/nv-sensing-20261210/figure3_ramsey_benchmark.png)

**图 4 问的是智能体会不会把噪声当成共振。** 每格有 216 个阴性判断（72 条无共振谱各答三次）和 72 个阳性判断。以 GPT-5.5 的 xhigh 档为例，只给脉冲序列时误报 115/216（53.2%），补充装置知识后为 14/216（6.5%），再要求先算预期信号后为 1/216（0.46%）。三组漏报均为 0/72。十二个“先算预期信号”组合的误报数为 0–8；改善幅度因模型和档位而异。逐次判断汇总的 36 组 TP、TN、FP、FN 与补表 S1 逐行相符。图上点值已独立重算，误差棒沿用作者按测量聚类重抽的区间。[原文图 4](https://arxiv.org/html/2607.25145v1#Sx7.F4) · [原文补表 S1](https://arxiv.org/html/2607.25145v1#as1_Sx3.T1)

![图 4。上排是三种提示条件下的误报率，下排是对应的准确率，每个点使用同一批测量。](results/nv-sensing-20261210/figure4_podmr_benchmark.png)

两图由 Takuya Isogawa、Ryotaro Okabe、Nutdech Phadetsuwannukun、Mingda Li、Paola Cappellaro 的公开材料及原绘图脚本重新生成，图稿与数据采用 CC BY 4.0。标为 MIT 的代码范围见仓库许可。[作者发布与署名](https://github.com/takuyaisogawa/nv-autonomous-experiments/blob/6457379759c93a11527b83b5a5ef9f0ad97775e9/CITATION.cff) · [仓库许可](https://github.com/takuyaisogawa/nv-autonomous-experiments/blob/6457379759c93a11527b83b5a5ef9f0ad97775e9/LICENSE) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

## 补表 S3 有一行在十月发生了变化

在相同的 96 条原始谱上，按 v1 时的脚本重跑六种确定性分类算法，六行都与补表 S3 相符。十月作者修正了读取四维数组时互换的平均次数轴和读出通道轴，使同一次平均内的信号与参考读数正确配对。只影响“跨次平均一致的深度与信噪比”一行。[原文补表 S3](https://arxiv.org/html/2607.25145v1#as1_Sx3.T3) · [作者修正](https://github.com/takuyaisogawa/nv-autonomous-experiments/commit/b372c8e22b08bddad0e447cd618cb4e844fd1a44)

| 同一算法 | 正确检出 TP | 正确排除 TN | 误报 FP | 漏报 FN | 准确率 |
| --- | ---: | ---: | ---: | ---: | ---: |
| [v1 对应脚本](results/nv-sensing-20261210/s3-original.csv) | 8 | 70 | 2 | 16 | 78/96（81.25%） |
| [十月修正版](results/nv-sensing-20261210/s3-corrected.csv) | 24 | 71 | 1 | 0 | 95/96（98.96%） |

五种其他算法两版计数均相同。其中深度阈值 0.132 在同一批谱上答对 96/96；作者报告的最大阴性深度为 0.1267，最小阳性深度为 0.1541。这是同批数据的事后参照，泛化到新谱的准确率仍未知。图 4 使用模型保存的判断，其计数独立于这次脚本修正。

## 六模型扩展使用另一套评分

作者在十月又加入 GPT-6.1 Sol、GPT-6.1 Terra、GPT-6 Astra。重跑扩展版的两个分析脚本得到 2,400 份 Ramsey 回答中 581 份通过，以及 20,736 个 pODMR 判断。以六模型各四档的 24 个组合为样本，Ramsey 通过率和仅给序列时的 pODMR 误报率的 Pearson 相关系数为 0.4415；两项分别减去各自模型内的均值后为 0.8059。该相关性描述组间变化，不能用来预测单条谱的判断。

这个版本统一用 GPT-6.1 Sol 的 high 档给 Ramsey 回答评分，作者在 100 份人工复核样本上报告 96% 一致。新增三模型有逐次输出，原三模型沿用归档汇总表，两批作答使用的 CLI 配置不同。因此核对 v1 图 3 时应使用上面的人工评分。例如 GPT-5.5 的 xhigh 档在 v1 是 34/100，扩展版的同一格是 27/100。[作者扩展版说明](https://github.com/takuyaisogawa/nv-autonomous-experiments/tree/6457379759c93a11527b83b5a5ef9f0ad97775e9/benchmarks/additional-models-2026-10) · [本地运行记录](results/nv-sensing-20261210/run.json)

## 怎样重算

固定作者仓提交 `6457379759c93a11527b83b5a5ef9f0ad97775e9`。在本项目根目录运行下列命令，可从作者发布的人工标签和逐次判断得到两张主图的点值。脚本只需 Python 3 标准库。

```sh
python3 research/quantum-paper-lab/directions/control/scripts/analyze_nv_sensing.py --upstream tmp/nv-autonomous-experiments
```

在作者仓根目录安装其依赖后，可按顺序运行三个绘图脚本，输出在该基准的 `reproduced/` 中。

```sh
fig=benchmarks/three-model-comparison-2026-07/scripts
python "$fig/make_ramsey_checkpoint_benchmark.py"
python "$fig/make_podmr_benchmark_summary.py"
python "$fig/compose_benchmark_figures.py"
```

补表 S3 使用 `benchmarks/podmr-model-first-resonance-2026-05/scripts/run_non_llm_signal_baselines.py`。重算 v1 时，在单独目录中使用提交 `10c6353fe1d7397ed4e30e117078c4e9c2093eb6` 的这一脚本，并保持同一基准下的 `inputs/` 和 `labels/` 不变。各步骤和输出文件见[运行记录](results/nv-sensing-20261210/run.json)。
