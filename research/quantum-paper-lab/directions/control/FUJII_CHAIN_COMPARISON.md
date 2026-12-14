# Fujii 与 Nakajima 图 6 的开链储备池

**短时记忆的 42 个点都在逐点范围内，7 条曲线中 6 条达标。奇偶校验的 38 个可读点全部超差。**

[计算约定](results/fujii-chain-20261215/protocol.md) · [逐项对照](results/fujii-chain-20261215/comparison.csv) · [完整指标](results/fujii-chain-20261215/metrics.json) · [运行记录](results/fujii-chain-20261215/run.json) · [程序](scripts/fujii_chain.py) · [测试](tests/test_fujii_chain.py)

## 对照条件

[Fujii 与 Nakajima 图 6 和第 IV 节](https://arxiv.org/pdf/1602.08159v2#page=9)比较短时记忆容量 STM 和奇偶校验容量 PC。沿用[图 5 的原文、作者程序检索](FUJII_RESERVOIR_COMPARISON.md)和[全连接模型读出](FUJII_MIDDLE_COMPARISON.md)，只保留开链相邻自旋的四条 XX 耦合。五个自旋，h/Δ=0.5，每条边的 Jᵢⱼ/Δ 独立均匀取自 [−0.5,0.5]，每步重置第一个自旋并注入等概率随机位，等分后在各段末读取 (1+Zᵢ)/2。图中无另一个待训练的基线。

按图例 τΔ 取 1、2、4、8、16、32、64，虚节点数 V 取 1、2、5、10、25、50。20 个随机系统，每个洗出 1000、训练 3000、测试 1000 步。带截距的最小二乘截断取 10⁻¹⁵。STM 预测 d 步前输入，PC 预测含当步在内的 d+1 位异或。每个延迟的测试相关系数平方扣除 d=500 的背景，再对 d=0 至 500 求和。不截去负值，不挑实例。

差值取本地均值减原图均值。逐点要求绝对差不超过三倍合并标准误加读图余量，合并标准误为 √[(原图 SD²+本地 SD²)/20]。STM 余量 0.02，PC 余量 0.005。整线还要求六点齐全且 RMSE 不超过纵轴跨度的 5%，即 1.75 和 0.2。

用 [Poppler 读图脚本](scripts/read_fujii_chain.py)从 PDF 第 9 页路径的均值和误差棒上端取数。PC 的零刻度略高于图框。τΔ=2 时 V=5、10、50 和 τΔ=64 时 V=1 的折点已被裁掉，保留仿真并将原值和差值留空。τΔ=8、V=10 处是跨过该刻度的水平线，误差棒可读。

![Fujii 与 Nakajima 图 6 的开链储备池，蓝色为论文，橙色为本次仿真](results/fujii-chain-20261215/comparison.png)

[原图读数](results/fujii-chain-20261215/reference.csv) · [读图脚本](scripts/read_fujii_chain.py) · [绘图程序](scripts/plot_chain_fort.py)

## 曲线与单点

每组从左到右按 V 递增。表中均方根误差只使用能读出均值的点。原图每条线固定 τΔ，不能交换 τΔ 和 V 的角色。

| τΔ | STM 通过点数 | STM 均方根误差 | PC 通过点数 | PC 均方根误差 |
|---:|---:|---:|---:|---:|
| 1 | 6/6 | 1.23666 | 0/6 | 1.14074 |
| 2 | 6/6 | 0.91400 | 0/3 | 1.02639 |
| 4 | 6/6 | 0.83341 | 0/6 | 1.13872 |
| 8 | 6/6 | 1.03214 | 0/6 | 1.04877 |
| 16 | 6/6 | 0.98381 | 0/6 | 1.01516 |
| 32 | 6/6 | 1.89303 | 0/6 | 0.94361 |
| 64 | 6/6 | 0.58909 | 0/5 | 1.14653 |

τΔ=32、V=50 时，STM 论文为 20.62485，仿真为 24.17053，差 +3.54568。该点在三倍标准误范围内，但整条线的误差超过 1.75。首个系统各间隔的分块读出与完整密度矩阵最大绝对差小于 8×10⁻¹⁴。

PC 在 τΔ=1、V=1 时原图为 0.01146，仿真为 1.24049，差 +1.22902。当前输入本身是 d=0 的预测目标。仅在诊断中从同一读出减去 d=0 贡献，38 点均方根误差从 1.069260 降到 0.133817。这能解释大部分偏移，但无法确认原作图程序省略了该项，主判定仍按正文。

## 复算

从本方向目录运行，输出到新目录。使用 Python 3.11.15 和 numpy 1.26.4、scipy 1.12.0。复算直接使用归档坐标。重新提取需要 Poppler，将 PDF 环境变量指向上文的原文文件。绘图使用 Matplotlib 3.7.2。

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
python3 -B scripts/fujii_chain.py --reference results/fujii-chain-20261215/reference.csv --workers 4 --output results/fujii-chain-replay/metrics.json
python3 -B scripts/plot_chain_fort.py results/fujii-chain-replay/comparison.csv results/fujii-chain-replay/comparison.png
# 可选，使用原 PDF 独立读取坐标
python3 -B scripts/read_fujii_chain.py "$PDF" results/fujii-chain-replay/reference.csv
cmp results/fujii-chain-replay/reference.csv results/fujii-chain-20261215/reference.csv
python3 -B -m unittest discover -s tests -p test_fujii_chain.py
```
