# 从图 3 追到 atommovr 的输入文件

## 运行前约定（2026-12-13）

只给[发表版](https://quantum-journal.org/papers/q-2026-07-29-2177/pdf/)和[预印本 v2](https://arxiv.org/pdf/2508.02670v2#page=4)及其公开链接。问题是“表 1 有两行 Hungarian，哪行对应图 3？公开数据能还原本文三种算法的时间指数吗？能否独立仿真 BalanceCompact 这一条曲线？”先查原始材料并计算，项目已有对照留到算完再读。

- **归档重算**。从作者笔记本追到数据文件。三种算法按原拟合方法得到的时间指数分别四舍五入到两位小数，与表 1 本文三行逐一比较。另查同名行和两个下界的来源。
- **独立仿真**。用作者 BCv2，方阵边长 10、14、18、22、26、30，中央填充，装载概率 0.5，间距 5 µm，速度 0.1 m/s，单轮零噪声，拾放和加减速耗时为零。每点 100 次，按作者程序处理装载不足和失败，只统计成功的搬运时间。无训练或选模。一次新抽样，固定本地种子 20261213。
- **判定**。六个平均时间（ms）各与作者候选数据相差不超过 10%，拟合指数与表 1 的 0.84 相差不超过 0.04，两项都要满足。前者取作图时的相对误差棒 1/√100，后者取表列 0.84(2) 末位误差的两倍，仅作本次复核尺度。另行核对候选数据与原图的对应关系。若无法确认原条件，保留为有条件的对照。

## 从论文查到可用文件

1. **先分来源。** [图 3](https://arxiv.org/pdf/2508.02670v2#page=4)的串行 Hungarian 对应[表 1](https://arxiv.org/pdf/2508.02670v2#page=5)标为 “This work” 的 1.45(1)。另一行 1.6(1) 和 Tetris 1.03(7) 引自 [Wang 等，文献 34](https://doi.org/10.1103/PhysRevApplied.19.054032)。拿 1.6 当目标会把来源不同误判成算法偏差。
2. **沿链接查加载代码。** 用 `pdfinfo -url` 得到作者仓库，固定[提交 cca2553](https://github.com/bernienlab/atommovr/tree/cca2553985bb9d81b19cae9b83074df4816502f9)。[作图笔记本](https://github.com/bernienlab/atommovr/blob/cca2553985bb9d81b19cae9b83074df4816502f9/paper_figures.ipynb)读取 `fig3_final_260505.nc`，仓库该版缺这个文件，按[该文件路径查历史](https://api.github.com/repos/bernienlab/atommovr/commits?path=data/fig3_final_260505.nc)也为空。目录里有 [fig3_final_260508.nc](https://github.com/bernienlab/atommovr/blob/cca2553985bb9d81b19cae9b83074df4816502f9/data/fig3_final_260508.nc)。
3. **逐层判断候选。** 检查算法名、零噪声、中央填充、单轮和六个规模。用每次记录的 `n targets` 取横坐标，不能直接用阵列边长或其平方。三种算法每格 100 个值都对应同一个目标数，成功率均为 1。将 `time` 从秒换成毫秒，按原笔记本拟合。算完再与项目的[原图和归档](../../../directions/rearrangement/results/atommovr-fig3-author-20261210/)核对。新取的文件与项目保存的 260508 版 SHA-256 相同，按原图误差棒两端还原的 18 个均值与文件最大相对差约 0.0020%。可用它对照图上均值，无法据此证明 260505 和 260508 是同一个文件。
4. **找出覆盖不到的行。** 本文两个理论下界的表值均为 0.45(6)。它们来自另外两个数组 `fig3_zstar_final_260508.npy` 和 `fig3_zstargrid_final_260508.npy`，该提交均缺失。六个均值不能给出原拟合需要的逐点标准差。旧数组的样本量或时间范围不同，取舍见[已有下界对照](../../../directions/rearrangement/ATOMMOVR_FIG3_COMPARISON.md#图-3理论下界与目标规模)。

## 归档重算和新仿真

按作图单元的模型 $t=cN^b$ 做非线性拟合，每点传给 `curve_fit` 的 `sigma` 为该点均时除以 10。差值用未取整的结果减去表中印出的中心值。这里约定对照指数，括号内的不确定度另列。

| 数据来源 | 算法 | 表 1 | 本次指数 ± 拟合标准误 | 指数差 |
| --- | --- | ---: | ---: | ---: |
| 作者候选文件 | Hungarian | 1.45(1) | 1.45406 ± 0.00965 | +0.00406 |
| 作者候选文件 | ParHungarian | 1.26(1) | 1.25513 ± 0.00447 | −0.00487 |
| 作者候选文件 | BalanceCompact | 0.84(2) | 0.84447 ± 0.01925 | +0.00447 |
| 独立仿真 | BalanceCompact | 0.84(2) | 0.85105 ± 0.01380 | +0.01105 |

三项归档中心值按表列两位小数全部吻合。ParHungarian 拟合标准误为 0.00447，表中括号表示 0.01，仅凭现有材料无法确定作者如何取整。

| 目标数 | 图 3 对应的作者均时（ms） | 新仿真（ms） | 差值（ms） | 相对差 |
| ---: | ---: | ---: | ---: | ---: |
| 49 | 1.06209 | 1.06806 | +0.00596 | +0.56% |
| 81 | 1.71424 | 1.70947 | −0.00477 | −0.28% |
| 144 | 2.90136 | 2.84789 | −0.05346 | −1.84% |
| 225 | 3.96822 | 3.95660 | −0.01162 | −0.29% |
| 324 | 5.40294 | 5.49497 | +0.09203 | +1.70% |
| 441 | 6.89265 | 7.00585 | +0.11320 | +1.64% |

600 次全部成功。六点均时和指数均满足预定范围，说明[这套找材料的方法](../../REPRODUCTION_DIAGNOSIS.md#怎样上网找复现材料)在 BalanceCompact 这条曲线上可用。另两种算法本次只重算归档。项目的[另一次独立仿真](../../../directions/rearrangement/ATOMMOVR_FIG3_COMPARISON.md)使用不同种子，BalanceCompact 指数为 0.8478。两次结果分开保留。本次没有比较新旧技能的成功率。

## 怎样复算

从 `directions/rearrangement` 目录使用已有的 [Python 3.11 环境与依赖](../../../directions/rearrangement/requirements-atommovr.lock.txt)。下例直接使用项目保存的[同一数据文件](../../../directions/rearrangement/results/atommovr-fig3-author-20261210/fig3_final_260508.nc)和作者实现。用文件坐标给出参数，无需加载早期的 pickle。作者代码先生成共享初态池，原子不足时最多重抽 100 次。只给未指定的随机源设置本地种子，不修改作者文件。首次统计时，新仿真的算法坐标为对象，按字符串列表查找失败。改为先读名称后用原种子重跑，未换样或改判据。

```sh
PYTHONPATH="third_party/atommovr:scripts" python3.11 - <<'PY'
import random
from pathlib import Path
from unittest.mock import patch
import numpy as np
import xarray as xr
from scipy.optimize import curve_fit
from atommovr import algorithms, utils
from atommovr.utils import core
from atommovr.utils.benchmarking import Benchmarking
from compare_atommovr_fig3 import read_figure, N, SIDES, HEURISTICS, P0

folder = Path("results/atommovr-fig3-author-20261210")
data = xr.load_dataset(folder / "fig3_final_260508.nc")
times = data["time"].values.squeeze() * 1000
figure = read_figure(folder / "Fig_3_final.svg")
def fit(t, method):
    p, cov = curve_fit(lambda n, b, c: c*n**b, N, t, sigma=t/10,
                       p0=P0[method], maxfev=100000)
    return p[0], np.sqrt(cov[0, 0])

for method, t in zip(HEURISTICS, times):
    print(method, fit(t, method), max(abs(figure[method]/t - 1)))

seed = 20261213
random.seed(seed)
np.random.seed(seed)
stream = np.random.default_rng(seed)
with patch.object(core, "_coerce_rng", lambda rng=None: stream if rng is None else rng):
    bench = Benchmarking(algos=[algorithms.BCv2()], sys_sizes=SIDES,
        target_configs=[utils.Configurations.MIDDLE_FILL], rounds_list=[1], n_shots=100,
        phys_params_list=[utils.PhysicalParams(AOD_speed=.1, spacing=5e-6, loading_prob=.5)],
        error_models_list=[utils.ZeroNoise(putdown_time=0, pickup_time=0, accel_time=0,
                                          decel_time=0, seed=seed)])
    bench.run()
ds = bench.benchmarking_results
assert np.all(ds["success rate"].values == 1)
assert all(list(row) == [n]*100 for row, n in zip(ds["n targets"].values.squeeze(), N))
t = ds["time"].values.squeeze() * 1000
print(t, t - times[2], 100*(t/times[2] - 1), fit(t, "BalanceCompact"))
PY
```
