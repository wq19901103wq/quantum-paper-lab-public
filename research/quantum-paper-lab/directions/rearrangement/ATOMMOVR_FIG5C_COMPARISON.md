# AtomMovr 图 5c 的双物种原子重排成功率

2026 年 12 月 10 日，按论文图 5c 的设置，从新生成的 1,000 个随机初态分别运行作者的 InsideOut 和 NaiveParHung。InsideOut 在六种规模上均达到 1,000/1,000。目标从 4 个位点扩大到 144 个时，并行匈牙利基线的成功率从 99.9% 降至 9.5%，作者归档从 100.0% 降至 6.3%。两批仿真都显示，目标越大，两种方法的差距越明显。[论文 §6 与图 5](https://arxiv.org/html/2508.02670v2)

## 逐规模对照

表中为每 1,000 次的成功次数。只要一个目标位点空缺或物种错误，该次就计为失败。最后一列为本次基线成功率减去作者归档成功率，两者相差最大的是 144 个位点，相差 3.2 个百分点。

| 目标位点数 | InsideOut 本次 | InsideOut 作者 | NaiveParHung 本次 | NaiveParHung 作者 | 基线差值（百分点） |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 4 | 1,000 | 1,000 | 999 | 1,000 | -0.1 |
| 16 | 1,000 | 1,000 | 998 | 999 | -0.1 |
| 36 | 1,000 | 1,000 | 876 | 894 | -1.8 |
| 64 | 1,000 | 1,000 | 628 | 622 | +0.6 |
| 100 | 1,000 | 1,000 | 328 | 316 | +1.2 |
| 144 | 1,000 | 1,000 | 95 | 63 | +3.2 |

![AtomMovr 图 5c。两种算法的新仿真和作者归档成功率随目标位点数的变化。](results/atommovr-fig5c-20261210/comparison.png)

实线和圆点表示本次仿真，虚线和叉号表示从作者的逐次归档重画的曲线。InsideOut 的两条曲线重合。实线的误差条沿用作者公式 `p/√1000`，其中 `p` 为整阵列成功率。该公式不表示 95% 置信区间。矢量图（公开版未附） · [作者曲线及原误差条](results/atommovr-fig5c-author-20261106/figure5c.png) · [逐点差值](results/atommovr-fig5c-20261210/comparison.json)

## 两种算法面对的任务

- 20×20 光镊阵列按 60% 总概率装载铯、铷两种原子。中央方形目标的左半区要放铯，右半区要放铷。六个目标边长依次为 2、4、6、8、10、12，目标外允许有剩余原子。
- InsideOut 从中心向外逐层摆放，保持已经完成的内层并向外推开阻挡的原子。原文基线 NaiveParHung 使用双物种并行匈牙利重排。两者都调用作者实现、执行一次重排，使用 `ZeroNoise`。光镊速度为 0.1 m/s，格距为 5 μm，额外交接、加减速时间均为零。
- 每种算法在每个规模运行 1,000 次。两种算法和六种规模共用这 1,000 个初始阵列，合计 12,000 次算法评估。所有失败都计入分母。此次初态中两种原子各自至少有 93 个，最大目标各需 72 个，全部初态直接进入比较。基线的失败发生在原料充足的情况下。
- 随机初态采用脚本默认种子 `20261107`。本次使用 Python 3.11.15、固定作者源码和原环境中的科学计算包，10 个进程用时 9.5 分钟。计算从头开始，训练和参数搜索次数均为零。公开数据未给出作者的原始初态、种子和生成环境，因此比较的是两批样本的成功率。六个点均观测到满成功只适用于这批随机初态和此处的无噪声设置。

在 144 个目标位点的 40 个批次中，基线有 5 批各 25 次全部失败。这些批次的成功条件平均耗时为空，125 次失败均已计入该点的成功率。

## 数据与复跑

作者代码固定在 `cca2553985bb9d81b19cae9b83074df4816502f9`。Notebook 的单元 36、38、44（从 0 起算）分别给出仿真、数据提取和绘图。作者成功次数由 `fig5c_final_260507.nc` 的逐次填充率重算，与 NetCDF 存储的成功率逐点一致。新仿真使用相同判据，240 批逐次记录均计入总数。[作者 Notebook](https://github.com/bernienlab/atommovr/blob/cca2553985bb9d81b19cae9b83074df4816502f9/paper_figures.ipynb) · [作者原始数据](https://raw.githubusercontent.com/bernienlab/atommovr/cca2553985bb9d81b19cae9b83074df4816502f9/data/fig5c_final_260507.nc) · [作者数据重算](results/atommovr-fig5c-author-20261106/metrics.json)

[本次运行与环境](results/atommovr-fig5c-20261210/run.json) · [公开设置对应的本地配置](results/atommovr-fig5c-20261210/config.json) · [本次成功与失败次数](results/atommovr-fig5c-20261210/metrics.json) · [合并后的逐次结果](results/atommovr-fig5c-20261210/arrays.npz) · [共享初始阵列](results/atommovr-fig5c-20261210/initial-pool.npy)

以下命令在本报告所在目录执行，输出写到新目录。仿真入口复用固定版本的作者算法和基准程序，外层负责初态、随机流、分批保存及绘图。

```sh
export PYTHONPATH="third_party/atommovr:.venv-atommovr/lib/python3.11/site-packages"
VECLIB_MAXIMUM_THREADS=1 python3.11 scripts/run_atommovr_fig5c.py simulate \
  --shots 1000 --seed 20261107 --workers 10 --batch-size 25 \
  --author-metrics results/atommovr-fig5c-author-20261106/metrics.json \
  --output results/atommovr-fig5c-repeat
```

图 2a、2b、4、5c、5d 和 5e 已有按原预算生成的新样本。[图 2a 成功率与阈值](ATOMMOVR_FIG2A_COMPARISON.md) · [图 2b 填充率分布对照](ATOMMOVR_FIG2B_COMPARISON.md)

图 3 与表 1 也已重跑。公开下界代码的目标数大于绘图横轴，发表批次缺少可确认规模的逐次数据。[图 3 与表 1 对照](ATOMMOVR_FIG3_COMPARISON.md) · [图 5d、5e 成功率和搬运时间](ATOMMOVR_FIG5DE_COMPARISON.md) · [图 4 结果](ATOMMOVR_COMPARISON.md) · [各面板的原设定和剩余条件](../../docs/ATOMMOVR_REARRANGEMENT.md#61-后续仿真可行性评估2026-11-06)
