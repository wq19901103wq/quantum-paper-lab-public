# 鲁棒量子门：三能级 qutrit 续训与 20 ns DRAG 对照

来源：[Phys. Rev. Applied 26, 034070（DOI 10.1103/4zzl-qbsf）](https://journals.aps.org/prapplied/pdf/10.1103/4zzl-qbsf) §II B、图 4 左图及附录 E.2。本项在[两能级五种子对照](ROBUST_ENSEMBLE_COMPARISON.md)之后，补齐原文的三能级 transmon 模型、脉冲续训和 DRAG 基线。两能级模型及原文实验保真度定义仍见 [ROBUST_GATE_COMPARISON.md](ROBUST_GATE_COMPARISON.md)。

## 原文模型与本地实现

原文给出 transmon 跃迁频率 $f_{01}=3.772$ GHz、非简谐性 $\alpha_s=-222.34$ MHz、电偶极矩阵元比 $\lambda\approx1.37$，在无量纲时间 $t\in[-\pi,\pi]$ 上取 $\Delta=2\pi\alpha_s T_p$。旋转坐标系下三能级 Hamiltonian 的对角项为 $(0,-\delta,\Delta-2\delta)$，耦合项为 $\Omega/2$ 与 $\lambda\Omega/2$。

主指标为图 4 左图的双脉冲转移效率：对两个相同脉冲中间加入虚拟 $Z$ 旋转 $e^{i\beta\sigma_z/2}$，在每个失谐 $\delta$ 上对 $\beta$ 取最大，记为 $\max_\beta p_1$。原文鲁棒脉冲 $\max(p_1)>0.99$ 区间为 $[-16.5,22]$ MHz，20 ns DRAG 为 $[-13.5,5]$ MHz（明显左偏），60 ns 矩形脉冲最差。

本地从两能级 10,000 次更新权重续训 5,000 次 Adam（batch=128，$\delta\sim U[-0.8,1.1]$，lr=$10^{-3}$）。损失沿用原文的 $c_z^2+(c_0-1/\sqrt2)^2$（取 qubit 子空间块的实部），并加入 $2(|U_{20}|^2+|U_{21}|^2)$ 抑制 $|2\rangle$ 态泄漏。DRAG 基线采用 20 ns Hann 与 Gaussian $\pi/2$ 脉冲，$Q(t)=-\eta\dot I(t)/\Delta$；原文未公布具体实验 DRAG 波形和系数，因此同时列出 $\eta=0,\pm1,\pm2$。

## 对照结果

| 方法 | `max(p₁)>0.99` 失谐区间（MHz） | 区间宽度（MHz） | 原文区间（MHz） | 判定 |
|---|---|---:|---|---|
| 60 ns 矩形脉冲 | `[−2.8, 2.9]` | 5.7 | 最差 | 定性一致 |
| 20 ns Hann DRAG（$\eta=0,\pm1$） | `[−7.0, 6.5]` 至 `[−6.4, 7.2]` | 13.5–13.6 | `[−13.5, 5]`（宽 18.5） | 偏窄且未左偏 |
| 20 ns Gaussian DRAG（$\eta=+2$） | `[−14.2, 10.0]` | 24.2 | `[−13.5, 5]` | 左端接近，宽度偏宽且右端未在 5 MHz 截止 |
| 两能级神经脉冲直接用于 qutrit | `[−19.2, 28.7]` | 47.9 | `[−16.5, 22]`（宽 38.5） | 偏宽 +2.7 / +6.7 MHz |
| **三能级续训 5,000 步后神经脉冲** | **`[−23.8, 21.6]`** | **45.4** | **`[−16.5, 22]`** | 右端差 −0.4 MHz，左端超宽 7.3 MHz |

三能级续训后，脉冲的右端点从 28.7 MHz 收敛到 21.6 MHz（与原文 22 MHz 仅差 0.4 MHz），但左端扩展到 −23.8 MHz，整体区间仍比原文宽 6.9 MHz。1,024 段加密网格与 128 段训练网格的最大转移率差为 $2.39\times10^{-4}$，0.99 区间端点不变。续训过程中平均泄漏约 $4.3\times10^{-4}$，全网格平均转移率从 0.959 变为 0.686（极端失谐处最小值降至 0.003），说明固定最后一步权重在理想无退相干模型下仍有优化空间。

**差异分析：** 原文实验包含 $T_1=131\,\mu s$、$T_2=64\,\mu s$ 的退相干、AWG 有限带宽和脉冲失真，这些都会压缩 0.99 转移率窗口；本地为闭系统三能级模型。DRAG 左偏要求特定的实验波形与系数，Hann 脉冲未呈现左偏，Gaussian DRAG 在 $\eta=+2$ 时左端达到 −14.2 MHz。本项保持部分复现，不宣称复现了原文图 4 的精确曲线。

## 复跑与测试

协议与命令见 [protocol.md](results/robust-qutrit-20261216/protocol.md)。训练加评估耗时约 648 秒（2 线程，峰值 RSS 602 MB）。单元测试覆盖 $\lambda=0$ 时与两能级 $\pi/2$ 旋转的一致性、Hann DRAG 面积与导数正交分量符号、0.99 窗口提取边界：

```sh
directions/control/.venv/bin/python -m unittest discover -s directions/control/tests -p test_robust_qutrit.py
```
