# DEJMPS 纠缠纯化在 A>1/2 时为何收敛

## 结论

[原文第 8 页式 (10)](https://arxiv.org/pdf/quant-ph/9604039v1#page=8)断言初始 Bell 分布满足 A>1/2 时反复提纯收敛到 (1,0,0,0)，A 可暂时下降。对完整区域可作解析判断。沿用此前的停止条件，**429 个内点全部达标**（近分界面组 10–536 轮，百分比组 3–18 轮，容忍误差 B+C+D≤10⁻¹²，预算 4096 轮）。**13 个 A=1/2 边界点全部保持分界面**（4096 轮 A 等于 1/2 的最大漂移为 0，均未达标）。该收敛结论只涉及保真度吸引域，不套用到正文效率“约千倍”，`paper_reproduced=false`。

## 来源和采用范围

Deutsch、Ekert、Jozsa、Macchiavello、Popescu、Sanpera，*Quantum Privacy Amplification and the Security of Quantum Cryptography over Noisy Channels*，PRL 77, 2818 (1996)，[DOI](https://doi.org/10.1103/PhysRevLett.77.2818)。采用 [quant-ph/9604039v1 第 8 页式 (10)](https://arxiv.org/pdf/quant-ph/9604039v1#page=8)、[第 6 页操作说明](https://arxiv.org/pdf/quant-ph/9604039v1#page=6)和 [DEJMPS_COMPARISON](DEJMPS_COMPARISON.md) 已核对的 Bell 顺序 (Φ⁺,Ψ⁻,Ψ⁺,Φ⁻) 与递推式。沿用 [DEJMPS_BOUNDARY_COMPARISON](DEJMPS_BOUNDARY_COMPARISON.md) 的作者代码检索结果，未找到作者源码。近分界面初值完全复用该次 13 种 B/C/D 分配，使其轮数可交叉核对。只用 Python 3 标准库，无网络模拟器、无随机数。

## 方法与固定条件

每轮取当前平均态两份独立副本，保留成功分支，四分量更新为

    N=(A+B)²+(C+D)²
    (A′,B′,C′,D′)=(A²+B², 2CD, C²+D², 2AB)/N。

这是原论文方法。直接四分量递推为本地数值参照。无噪声、无有限样本、无训练、无择优。

**连续区域与等号条件**。Macchiavello 在[后续证明式 (6)–(8)](https://arxiv.org/pdf/quant-ph/9807074#page=2)给出了下列二次函数，并指出 C=D=0 是等号情形。这里用同一函数，把单步非减和两步严格增加分开。令 V=(2A−1)(1−2B)，s=A+B（则 C+D=1−s），N=s²+(1−s)²。直接代数恒等得

    V′/V = [s²+(C−D)²]/N²，
    s−N = (1−s)(2s−1)  (s∈[1/2,1])。

由 2A′−1=(2A−1)(1−2B)/N 和 B≤1−A<1/2，轨道停留在 A>1/2。此时恒有 s>1/2，故 s≥N，从而 N²≤s²≤s²+(C−D)²，即每一步 V′≥V。V 又有上界 1，所以 V_t 单调收敛。由紧致性和连续性，轨道任一聚点 p 的 V 值都等于同一极限，且 V(p)≥V₀>0。因此 p 的单步因子等于 1。在开区域 A>1/2 中这等价于 s=1 且 C=D=0，即 p=(α,1−α,0,0)。若 1/2<α<1，下一步 D′=2AB/N>0 使轨迹离开该边，随后一步的因子严格大于 1，于是 第二次迭代后的 V 值严格超过极限，与沿移位子序列仍收敛到同一极限矛盾。结合 V_0>0（排除 α=1/2）得到唯一极限点 p=(1,0,0,0)。因此整条轨道收敛到目标。在 A=1/2 时，x=2A−1 满足 x′=x(1−2B)/N，故 x 恒为 0，轨道留在分界面上，B、C、D 仍可变化。

**数值条件**。旧停止条件为首次 B+C+D≤10⁻¹²，预算 4096 轮。主精度 Decimal 220 位，近分界面组再用 120 位复算，首次达标轮数必须完全一致且留存率相对差 ≤10⁻¹²。边界用稳定表示 x=2A−1 独立递推，避免小量相减与舍入放大。

**输入集合**覆盖以下三组。

* 近边界组（near）取 A=1/2+10⁻ᵏ，k∈{2,4,8,12,16,20,40,80}，每种乘 13 种 B/C/D 分配（单项 B、C、D。BC/BD/CD 各按 1:999999、1:1、999999:1。Werner）→ 104 点，与 qec-dejmps-boundary 内点一致。
* 百分比组（grid）取 A 取 51–99 的奇数百分比，每种乘同样 13 种分配 → 325 点。
* 分界面组（boundary）取 A=1/2 的 13 种分配 → 13 点。
共 442 条，全部独立迭代。

## 实测结果（2026-12-15）

| 指标 | 原文或已有记录 | 本次 | 差值及含义 |
| --- | --- | --- | --- |
| 内点收敛到 (1,0,0,0) | 原文第 8 页定性描述 | 429/429 达到本地容差 | 0 未达标。有限样本，非普遍证明 |
| near 组首次达标轮数 | qec-dejmps-分界面组（boundary）取 10–536 | 10–536，104 个内点的轮数和留存率均与[旧表](results/dejmps-boundary-20261215/comparison.csv)一致 | 0。含最慢留存率 5.43985198423186×10⁻³⁰³，逐位一致 |
| grid 组首次达标轮数 | qec-dejmps-basin 的 1% 全网格 ≤19 | 3–18 | 输入集不同，无可相减的论文数值 |
| 单轮 A 下降 | 原文允许下降，无计数 | 222/429 内点至少下降一次。(0.51,0.49,0,0) 首轮降到 0.5002 | 原文无计数 |
| A=1/2 保持分界面 | 恒等关系 | 13/13 稳定轨迹 A 最大漂移 0，各跑满 4096 轮 | 0 |
| 每步恒等式核对 | — | 归一化误差 ≤4.0×10⁻²²⁰。V′ 与 V 乘以因子的最大绝对差 ≤1.39×10⁻²¹⁹。V 单调回落 ≤4.51×10⁻²²⁰。最小因子 1.000（3 位小数）。内点连续近单位因子数（绝对差小于 10⁻¹⁰⁰） ≤1 | 两步严格增大的数值体现 |

所有 120 位/220 位交叉核对均通过。边界 13 条稳定轨迹无一条“错误达标”。逐轮记录 442 条轨迹的归一化和乘法恒等式残差。两步严格增加仅适用于非目标的内点。

## 做法与失误

近分界面输入显式保存 x=2A−1 距离并以精确恒等式 x′=x(1−2B)/N 推进，避免在小距离下反复相减。主线用 220 位 Decimal，近分界面组再用 120 位独立复算。恒等式另用有理数（Fraction）在粗网格上逐点核对。

双精度在 k≥20 时把 A 舍入成 0.5，不能用于近分界面。直接高精度递推在分界面长时间迭代会错误达标，故边界只采用稳定表示，这两类失效已核到，未用于主结果。测试初稿曾把 A=1/2 边界也断言为“两步严格增加”，但边界 V≡0 不可能严格，已改为仅内点严格、边界保持零。

## 未决与限制

原文未给收敛轮数、速率或留存率数表，无法对数值差值作论文级对齐。连续区域的收敛由本地推导与有限样本共同支持，推导步骤属推断，不以此为“原文方法已复现”。“约千倍”的精确初值与停止条件仍缺（见 [DEJMPS_STOPPING_COMPARISON](DEJMPS_STOPPING_COMPARISON.md)），本文不新增千倍比较。`paper_reproduced=false`，整篇状态继续按 [DEJMPS_COMPARISON](DEJMPS_COMPARISON.md) 记录。

## 复跑

在方向目录执行，只需 Python 3 标准库。脚本会创建 `--output` 的父目录，并在同目录生成矩形 comparison.csv（LF 换行，与指标文件内容均确定无随机）。

```sh
python3 -B scripts/dejmps_convergence.py --output results/dejmps-convergence-20261215/metrics.json
python3 -B -m unittest discover -s tests -p test_dejmps_convergence.py
```

[脚本](scripts/dejmps_convergence.py) · [测试](tests/test_dejmps_convergence.py) · [逐项结果](results/dejmps-convergence-20261215/comparison.csv) · [汇总](results/dejmps-convergence-20261215/metrics.json) · [运行记录](results/dejmps-convergence-20261215/run.json)
