# Peters 图 4 的冷却优势是否依赖幸存条件

高温下，按图 4a 比较最终幸存原子在 546 μs 的能量，大网络比普通小网络低 **29.030 μK**，作者发布策略的差距为 **31.976 μK**。把样本范围放宽到 546 μs 时仍有能量记录的原子，或按整段时间平均，大网络仍在原六种反馈控制器中能量最低。小网络改用四倍更新预算后，两者差值的 95% 区间均跨零。

![两套策略在三种统计下的能量差及配对区间，正值表示大网络的能量更低](results/peters-energy-20261216/comparison.png)

## 原文与补跑结果

图号来自[作者修订仓库 af85637 的图 4](https://github.com/math2peters/deep_RL_cavity_feedback_cooling/blob/af8563734883c9922476a176fb42d72713aafc60/outputs/Fig4.pdf)。[arXiv 初稿](https://arxiv.org/pdf/2606.30765v1)图 4 是另一组扫描。以下作者值由同版脚本与仿真归档算出，后两种统计见[作者的补充分析程序](https://github.com/math2peters/deep_RL_cavity_feedback_cooling/blob/af8563734883c9922476a176fb42d72713aafc60/scripts/analyze_fig4_energy.py)。单位均为 μK，差值为本次减作者。

| 高温下小网络减大网络 | 作者 | 本次 | 差值 | 本次配对 95% 区间 |
|---|---:|---:|---:|---:|
| 最终幸存者在 546 μs 的能量 | 31.976 | 29.030 | −2.946 | [9.899, 48.162] |
| 546 μs 时能量有限的所有回合 | 27.777 | 27.382 | −0.394 | [8.305, 46.460] |
| 最终幸存者 0 至 2.7027 ms 的时间平均 | 12.777 | 11.474 | −1.303 | [1.006, 21.942] |

各列先用未舍入值计算。四倍更新小网络沿用作者权重，按图 4a 比重训大网络高 4.155 μK，区间 [−19.532, 27.842]。这里的区间衡量同批测试中两个控制器的能量差，不能用来判断重训与作者值是否一致。全部 45 个均值、147 个两两差及区间在[逐项表](results/peters-energy-20261216/comparison.csv)，表中配对方向按 left 减 right，图中统一为其他控制器减大网络。

## 如何找到并补齐数据

按论文编号检索后，沿[作者 README](https://github.com/math2peters/deep_RL_cavity_feedback_cooling/tree/af8563734883c9922476a176fb42d72713aafc60)的输出文件名 Fig4_energy_comparisons.json 找到分析入口。旧仿真记录的 100 个曲线均值可以积分出一条策略的时间均值，但已经丢失同一回合在不同策略间的对应关系，不能重建配对区间。新版 [compact_record](https://github.com/math2peters/deep_RL_cavity_feedback_cooling/blob/af8563734883c9922476a176fb42d72713aafc60/src/evaluation/fig4.py)为此保留了逐条的 energy_time_mean。

旧[完整训练](results/peters-sac-20261212/comparison.md)用 440 μK、+25 MHz 和 800 μK、+12.5 MHz 两组条件。每组三类 SAC 策略各五个种子，每个种子 1,021,952 步，取十次验证中首次平均奖励最高的权重。小网络、仿射策略各更新 126,720 次，大网络 506,880 次。本次用全部 30 份既有入选权重，按原噪声模型和同一批 1,000 个回合编号重放。没有新增训练或筛选。传统控制器、无反馈和四倍更新小网络用作者同版数据。

30,000 回合的 180 个旧字段数组全部逐元素相同。每条幸存轨迹对 99 个等长区间做梯形积分，除以总时间。先按每个策略的样本取均值，再对训练种子等权平均。作者程序对测试回合配对重抽 10,000 次，另外估计扣除测试噪声后的种子方差，以 Welch 自由度构造区间。独立程序改用抽样次数矩阵和去中心的种子方差，原归档和替换重训策略后各 678 项与同输入的作者算法相差均不超过 10⁻⁸ μK。

**仍不满足整篇标准。** 高温仿射曲线在 0、0.0273、1.2285 ms 仍超原同时带，[原判据](results/peters-sac-20261212/protocol.json)下为 97/100。不能用整段时间平均值替换它。作者未提供追溯训练分歧所需的中间权重。[曲线差异](PETERS_AFFINE_COMPARISON.md) · [先前的配对回放](results/peters-sac-20261212/diagnostics/affine-hot-paired.json)

## 复跑

在 control 目录，离线统计使用 Python 3.11、NumPy 1.26.4、SciPy 1.12.0，绘图用 Matplotlib 3.7.2。

```sh
python3.11 -B scripts/peters_energy.py --output replay/peters-energy/metrics.json
python3.11 -B scripts/plot_peters_energy.py replay/peters-energy
python3.11 -B -m unittest discover -s tests -p test_peters_energy.py
```

重放环境使用 macOS arm64、Python 3.10.20 及作者锁定版本。在单独的 Python 3.10 环境中运行以下命令。随库的[权重](references/peters/retrained.npz)合并了旧训练导出的 170 个数组，逐项相同。若保留原训练目录，也可增加 `--training results/peters-sac-20261212/training` 逐份加载。跨平台数值可能不同，旧字段不一致时程序停止。

```sh
git clone https://github.com/math2peters/deep_RL_cavity_feedback_cooling.git inputs/peters
git -C inputs/peters checkout --detach af8563734883c9922476a176fb42d72713aafc60
python3.10 -m pip install -r inputs/peters/requirements.txt
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
python3.10 -B scripts/replay_peters_energy.py --source inputs/peters --output replay/energy --workers 5
python3.11 -B scripts/peters_energy.py --data replay/energy --output replay/peters-energy/metrics.json
```

[仿真程序](scripts/replay_peters_energy.py) · [离线统计](scripts/peters_energy.py) · [绘图](scripts/plot_peters_energy.py) · [测试](tests/test_peters_energy.py) · [协议](results/peters-energy-20261216/protocol.md) · [指标](results/peters-energy-20261216/metrics.json) · [运行记录](results/peters-energy-20261216/run.json) · [统计输入和作者算法输出](references/peters/energy) · [作者 MIT 许可](references/peters/LICENSE.txt)
