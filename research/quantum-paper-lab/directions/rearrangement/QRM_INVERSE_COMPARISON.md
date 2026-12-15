# 从 QRM 图 4 的三帧反推两步调度

**结论：固定图6移位/交出槽位/使能语义下，Flip→Move1→Move2 同时约束不可全板精确满足。** 左上 TL 原子数10→11→11与守恒矛盾，最少合计错2格（Move1、Move2各1格，均在TL `[0,3]`，原图1、本次0），达到守恒下限2。剔除TL后，其余三象限可精确命中：TR、BL在仅目标槽与扩展槽下均可；BR需要把使能范围扩展至槽 1（槽 0 不能再移动），仅目标槽时最少错2格（第一步为 HV 时为 4 格）。命令不唯一，不称图4复现，未改图。

原文：[v1第3页图4](https://arxiv.org/pdf/2411.12401v1#page=3)、[§III–IV](https://arxiv.org/html/2411.12401v1)；沿用 [QRM检索记录](QRM_COMPARISON.md)，未确认作者HLS/调度源码，HiPARS、AtomFlow非本篇实现。

## 对照

复用 `qrm_schedule.py` 原图逐格矩阵，Split、Flip为0格差异，各象限守恒。每格容差0，每个象限在 Move1 和 Move2 共比较 32 格，全板共比较 128 格；不重算旧固定策略或供给上界。

| 象限 | 原文合计错格 | 本次最小 | 差值 | 精确命中/错格 |
|---|---:|---:|---:|---|
| TL（守恒违背） | 0 | 2 | +2 | 无；Move1/Move2 `[0,3]`各1格 |
| TR | 0 | 0 | 0 | target、extended均全序精确 |
| BL | 0 | 0 | 0 | target、extended均全序精确 |
| BR | 0 | 0 | 0 | extended全序精确；target最小2格（第一步为 HV 时为 4 格） |
| 四象限合计 | 0 | 2 | +2 | 三象限可精确，TL不可 |

图6语义：每阶段行/列4位独立使能；使能且槽空时前缀向槽移一格并交出槽，否则保持。一步按HV/VH扫槽3,2（target）或3,2,1,0（extended），两步各选顺序。状态聚合枚举每步target 65,536条、extended 2^32条命令；TL target HV-HV有38,797,312组两步最优命令，四象限见证均通过回放。这些计数包含不同使能掩码产生同一动作的情况。把四个象限都固定为两步先横后纵并允许扩展槽，也只差 2 格。此前的[固定横纵规则](QRM_SCHEDULE_COMPARISON.md)每步错 13 格。两轮逆推使用了目标帧，无法用来预测新初态。

原文精确 `s_en`、槽序与轮数未公开；本模型固定槽从外向内、两步、每阶段独立线使能，不含槽序置换或更多轮次。TL计数矛盾可源于图示多原子、漏画或读图，不能断言作者错误。

## 复算

```sh
python3 -B scripts/qrm_inverse.py --output results/qrm-inverse-20261216/metrics.json
python3 -B -m unittest discover -s tests -p test_qrm_inverse.py
```

7项测试通过，覆盖Split/Flip、图6语义、全命令枚举对DP、32 种组合的回放、精确范围与确定性输出；仅用Python 3.11兼容标准库，退出码均为0。

[程序](scripts/qrm_inverse.py) · [测试](tests/test_qrm_inverse.py) · [metrics.json](results/qrm-inverse-20261216/metrics.json) · [comparison.csv](results/qrm-inverse-20261216/comparison.csv) · [run.json](results/qrm-inverse-20261216/run.json) · [protocol.md](results/qrm-inverse-20261216/protocol.md)
