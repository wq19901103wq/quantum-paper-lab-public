# Fujii 与 Nakajima 图 8：误差棒口径与均值偏差

图 8 的 20 系统样本均值和上端误差棒沿用既有归档，重新计算 STM/PC 各点偏差。论文图示按系统间 SD 作为主口径；诊断情景假定图中棒长表示 20 个系统的 SEM。本地诊断棒长为样本 SD/√20。这个假设只用于敏感性比较，不意味着作者使用了 SEM。原文没有为误差棒差值给出容差，故 RMSE/MAE 是描述性差异，不据此另判通过。

## 结果

误差棒差值定义为本地棒长减原图棒长。均值点通过使用原来的 `3×合并标准误+读图余量` 判据；整线还要求六个尺寸全部可读并通过点判定，均值 RMSE 不超过 STM 1.25、PC 0.50。

| 读法 | 任务 | 可读/缺失误差棒格 | 误差棒差 RMSE | MAE | 均值点通过 | 整线通过 | 不可读整线 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| SD（主） | STM | 288/0 | 1.17828 | 0.72648 | 265/288 | 29/48 | 0/48 |
| SD（主） | PC | 260/28 | 0.50617 | 0.46053 | 24/260 | 0/48 | 15/48 |
| SEM（诊断假设） | STM | 288/0 | 0.88031 | 0.43251 | 284/288 | 37/48 | 0/48 |
| SEM（诊断假设） | PC | 260/28 | 0.20849 | 0.16316 | 111/260 | 0/48 | 15/48 |

若原图棒长为 SD，合并方差为 (s²+b²)/20，其中 s 是本地样本标准差，b 是原图棒长。若 b 已是 SEM，合并方差为 s²/20+b²。因此后一种假设放宽了均值比较区间，STM 整线增加 8 条，PC 仍为零。假设变化不影响均值和均值 RMSE。六点完整的曲线中，STM 有 7 条、PC 有 33 条超过 RMSE 上限。另有 15 条 PC 曲线缺少共 28 个点，未插补。

初稿把已经为 SEM 的两根棒合并后又除了一次 √20，使容差过小。现按方差直接相加复核了全部 548 个可读点，并检查两种读法的均值 RMSE 逐线相同。

误差棒差 RMSE 的另一种纯单位换算可供区分：若将本地和原图两边的 SD 都除以 √20，RMSE/MAE 也都会除以 √20，且不改变任何比较排序；这不是上表 SEM 假设。上表明确比较本地 SD/√20 与图中棒长，因此数值不同。

已知均值基线 `FUJII_SIZE_COMPARISON.md` 报 STM 265/288、PC 24/260 点通过，整线分别 29/48、0/48。SD 主口径从原始 `trials.json` 与 `reference.csv` 独立重算，恰与基线一致；没有把既有计数当作脚本输入。与原文的直接差异是：图中给出了误差棒，但没有可供表格核验的数值或误差棒偏差阈值；本地计算因此报告逐格读数差异，不把这项比较宣称为论文指定的过线测试。

## 方法范围与教训

有效做法是从每个已存系统的容量取 20 个数，以分母 19 计算样本 SD，再严格区分“SD 对 SD”和“本地 SD/√20 对图示棒长”两种问题。误把两边缩放混在一起，会把 SEM 情景误报为作者的统计定义；反过来，单凭 SEM 情景下较小的误差棒差 RMSE，也不能说均值更吻合，因为均值偏差和均值 RMSE 没变。28 个未能从原图配对的点仍为空值，相关 PC 曲线按既定整线规则判失败。

结果是图 8 的均值与误差棒补充比较，不等于图 8 全部指标或整篇论文完成。随机系统集合不同与矢量图读数误差仍无法分离。此前图 8 样本、模型、预算与均值逐点差异的限制见 `FUJII_SIZE_COMPARISON.md`。

## 输入与复跑

全部输入文件：`results/fujii-size-20261215/trials.json`、`results/fujii-size-20261215/reference.csv`。复用实现/记录：`scripts/fujii_size.py`、`scripts/read_fujii_size.py`、`results/fujii-size-20261215/protocol.md`、`FUJII_SIZE_COMPARISON.md`、`FUJII_SPREAD_COMPARISON.md`。本次脚本、输出与事前条件分别见 `scripts/fujii_error_bars.py`、`results/fujii-error-bars-20261218/metrics.json`、`results/fujii-error-bars-20261218/comparison.csv` 和 `results/fujii-error-bars-20261218/protocol.md`。

在 `research/quantum-paper-lab/directions/control/` 运行：

```sh
python3 -B scripts/fujii_error_bars.py --output results/fujii-error-bars-20261218/metrics.json
python3 -B -m unittest discover -s tests -p test_fujii_error_bars.py
```

使用 Python 标准库离线重算，不做新模拟。CSV 有完整 576 格，采用 LF 行尾。
