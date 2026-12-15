# QRM 图4：两步前推与守恒差距

给定图点下，**Split、Flip各64格完全吻合；Move1左上象限增加1个原子，无法由封闭守恒移动解释。** 本地固定策略两轮后中央目标填满，但与Move2仍差13格，因此图4典型调度尚未复现。未修改图点，也未把填满等同于原图吻合。

来源：[v1第3页图4](https://arxiv.org/pdf/2411.12401v1#page=3)、[§III–IV](https://arxiv.org/html/2411.12401v1)。已回查 [QRM原比较与检索](QRM_COMPARISON.md)、[流水线](QRM_PIPELINE_COMPARISON.md)、[平行阶段](QRM_PARALLEL_COMPARISON.md)及[qrm.py](scripts/qrm.py)。既有题名、编号及GitHub检索未确认作者源码；HiPARS和AtomFlow属于其他方法。本次复用其问题定义和本地固定参照的语义，用标准库独立实现，不声称新增联网检索或作者实现。

[固定协议](results/qrm-schedule-20261216/protocol.md)规定：四象限TL/TR/BL/BR、右下2×2归一，完整前推两轮；逐格差异和守恒容差均为0，恢复方向后目标16/16。无训练、随机采样或事后选取。原文精确s_en与逐步调度未公开，作者方法无法唯一前推。以下HV和VH都是明确补定的可执行解释；没有将其标为作者方法或原文基线。

| 帧 | 原图象限原子数 TL/TR/BL/BR | 总数 | 相对前帧差值 |
|---|---|---:|---|
| 初始与Split | 10/8/9/8 | 35 | 0/0/0/0 |
| Flip | 10/8/9/8 | 35 | 0/0/0/0 |
| Move1 | 11/8/9/8 | 36 | +1/0/0/0 |
| Move2 | 11/8/9/8 | 36 | 0/0/0/0 |

四张分象限帧各64格，初态64格。Split是初态切分，Flip是反射，两者均0格差异。Flip→Move1的左上计数矛盾，与移动方向、顺序、使能选择无关。它排除任意次数的象限内守恒平移，也排除没有原子源汇的全板守恒移动；仅允许跨象限仍无法解释全板35→36。不据此断言作者算法错误，图示遗漏、绘图或读图问题尚无结论。

| 原指标 | 原图 | 本次HV | 差值 | 本次VH | 差值 |
|---|---:|---:|---:|---:|---:|
| Move1逐格差异（64格） | 0 | 13 | +13 | 25 | +25 |
| Move2逐格差异（64格） | 0 | 13 | +13 | 21 | +21 |
| Move1恢复后中央占据 | 12/16 | 15/16 | +3格 | 15/16 | +3格 |
| Move2恢复后中央占据 | 16/16 | 16/16 | 0格 | 16/16 | 0格 |
| Move1、Move2全板原子数 | 36 | 35 | -1 | 35 | -1 |

HV沿用qrm.py：H3,H2,V3,V2，每个空槽前缀只移一次；VH仅交换横纵顺序。HV两步逐象限错格为3/4/2/4、5/4/2/2；两轮均保持10/8/9/8个原子。归一化逐格结果与恢复后的8×8矩阵完整写入metrics.json。填满只是目标占据相同，周围多余原子和轨迹仍与原图不同。

另枚举每条完整行或列独立选-1/0/+1单格平移，所有原子保留，禁止越界和碰撞。H或V最多81种选择，HV/VH最多6561种；去重后按终态计候选，不按命令重复计数。允许不同线选相反方向，比同向整批模型更宽。下表为每个象限独立最优差异相加，容差0；逐象限最优数与终态数见metrics.json。

| 相邻帧 | 只H | 只V | HV | VH | 守恒给出的最低错格 |
|---|---:|---:|---:|---:|---:|
| Flip→Move1 | 17 | 23 | 13 | 13 | 1 |
| Move1→Move2 | 10 | 6 | 6 | 6 | 0 |

前一对HV与VH的最少错格均为1/4/6/2；后一对均为0/2/4/0。因此这些完整行列移动无法解释任一相邻整帧。第二对没有计数矛盾，只排除表中的一至两阶段整线模型；不排除更多阶段、前缀或部分原子选取。第一对的守恒矛盾则不受阶段数限制。此处独立匹配相邻帧是排除诊断，不是选出可从初态连续执行的作者调度。

在本方向目录运行：

```sh
python3 -B scripts/qrm_schedule.py --output results/qrm-schedule-20261216/metrics.json
python3 -B -m unittest discover -s tests -p test_qrm_schedule.py
```

6项测试通过：切分和逐位反射、全部65,536个4×4输入与既有整数固定扫描逐态对照、整线边界与守恒、完整两轮及差距下界、确定性JSON/CSV与文件范围、非法输入。程序和指定测试命令退出码均为0。仅需Python 3.11兼容标准库，无NumPy、HLS或设备依赖；原文规划延迟、资源、成功率不在此次比较范围内。

[程序](scripts/qrm_schedule.py) · [测试](tests/test_qrm_schedule.py) · [metrics.json](results/qrm-schedule-20261216/metrics.json) · [comparison.csv](results/qrm-schedule-20261216/comparison.csv) · [run.json](results/qrm-schedule-20261216/run.json) · [protocol.md](results/qrm-schedule-20261216/protocol.md)。

## 从 PDF 复核五帧

用 [独立取数程序](scripts/read_qrm_schedule.py) 在每个圆心读 3×3 灰度均值，低于 64 判实心，高于 192 判空心，中间区域报错。初态及四帧共 320 格全部与抄录相符。原图黑点计数依次为 35、35、35、36、36。由此能确定图示本身在这一步不守恒，不能据此推断作者的模拟程序增添了原子。以下命令使用 Poppler 26.06.0。

```sh
mkdir -p replay/qrm-schedule
curl -fsSL https://arxiv.org/pdf/2411.12401v1 -o replay/qrm-schedule/qrm.pdf
pdftoppm -f 3 -l 3 -singlefile -scale-to 3200 -x 145 -y 780 -W 1785 -H 338 -gray replay/qrm-schedule/qrm.pdf replay/qrm-schedule/diagram
python3.11 -B scripts/read_qrm_schedule.py replay/qrm-schedule/diagram.pgm
```
