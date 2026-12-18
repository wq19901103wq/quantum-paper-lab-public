# GraphQEC 表 1 BB 码失败结构比较协议

## 来源、模型与范围

目标是 Hu 等，*Efficient and Universal Neural-Network Decoder for Stabilizer-Based Quantum Error Correction*, arXiv:2502.19971v2 表 1 第 15 页（PDF 页序）：[原文表 1](https://arxiv.org/pdf/2502.19971v2#page=15)。只取 p=0.005 的 [[72,12,6]] 与 [[144,12,12]] 两码各自 GraphQEC、BP-OSD 四行，k=12；印数、误差、样本量、rmax、半末位容差和 CSV 标准误来自 `references/graphqec-table1.csv`，对应首发包 `full_acc_results.csv` 的表头行 227、10、241、31。表 1 模拟采用作者 ETHBBCode 电路级 Pauli 噪声。网络沿用作者首发检查点和版本核对；BP-OSD 为 BP 最多 3,000 次迭代、OSD-CS 阶数 10。作者实现与复用检索、代码版本及模型差异见 `GRAPHQEC_COMPARISON.md`、`GRAPHQEC_BB72_COMPARISON.md`、`GRAPHQEC_BB144_COMPARISON.md`、`GRAPHQEC_TABLE_ERRORS_COMPARISON.md` 和 `GRAPHQEC_TABLE_JOINT_COMPARISON.md`；本分析复用这些固定归档，不重跑上游、训练或采样。

另从 `results/graphqec-table-joint-20261218/metrics.json` 的 records 按行号读取首发错块数和单次样本标准误上下界。首发计数从上述 CSV 取 N、总错位 L；错块 B 沿已核对的首发 full_acc_results.csv 计数：BB72 网络 1,555、BP-OSD 6,116，BB144 网络 1,273、BP-OSD 3,524。固定本地样本重用 `results/graphqec-bb72-20261216/metrics.json` 的 BB72 两个直方图与 BB144 BP-OSD 直方图，`results/graphqec-bb72-bposd-400k-20261216/metrics.json` 的 32 个互不重叠 10,000-shot BP-OSD 分块，及 `results/graphqec-bb144-full-20261218/metrics.json` 的完整 400,000-shot 网络直方图。BB72 BP-OSD 合并既有 80,000+320,000=400,000 次；不把首批重复加入。BB144 网络沿用 400,000 次，基线沿用 80,000 次。

## 指标、分解与判断

逐行保留原印数及其半末位 `tolerance`。错块概率为 B/N；失败条件下平均错位数为 L/B，仅作分解因子，不作为论文独立报告指标。原始位错率为 q=L/(12N)，S11 主指标按作者 r=rmax+1 计算 `p=[1−(1−2q)^(1/r)]/2`。每个解码器基线相对网络的倍率满足：原始位错率倍率 = 错块概率倍率 × 失败条件错位均值倍率；S11 倍率再乘非线性修正 `[(p_base/q_base)/(p_net/q_net)]`。程序输出乘积与 S11 倍率及残差，确保定量闭合。

固定本地和首发的差值方向/大小逐行报告。沿用已有整次样本误差判据：以一次解码 shot 为统计单位，传播错位数方差至 S11；首发只有 B、L 汇总时，其整次标准误按可行范围处理，不假定 12 位独立。按既有规则，差值小于三倍合并标准误下界判相容，超过上界判超差，中间未定。原印数的半末位另列，不能替代整次误差判据。无论文另报的条件均值或新的显著性判断。

## 复跑

在 `research/quantum-paper-lab/directions/qec/`：

```sh
outdir="$(mktemp -d)"
python3 -B scripts/graphqec_bb_failures.py --output "$outdir/metrics.json"
python3 -B -m unittest discover -s tests -p test_graphqec_bb_failures.py
```

脚本仅用 Python 3 标准库，JSON 与 LF `comparison.csv` 写在给定 JSON 路径旁。本协议、脚本和测试由主区归档；此次命令将输出放入临时目录，没有复制归档产物。
