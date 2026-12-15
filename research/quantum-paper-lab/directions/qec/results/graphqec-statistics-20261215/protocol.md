# GraphQEC v3 归档统计协议

先读研究指南及知识索引 `graphqec-locked-comparison`、`graphqec-multichunk-comparison`；沿用对应归档、原作者检索记录与固定主分配，不训练、不采样、不选择结果。

本次只增加 [v3 作者实现](https://github.com/Fadelis98/graphqec-paper/tree/121405599013db25a669f3c9b7f48da10484ddff) 的统计口径。新版 `graphqec/benchmark/paper_stats.py`、`scripts/paper/recompute_display_items.py` 及 REPRODUCTION.md 来自 camera_ready，未取得新版原始数据。原公开计数沿用 initial_submission 的 full_acc_results.csv，不声称它就是新版原始数据。

BB72 [[72,12,6]]、Z、BP 3000、OSD-CS 10、rmax=5、首种子 424242；新版统计 r=6。N 为 shots，B 为错误块，L 为错误位，k=12。block=B/N，marginal=L/(Nk)，主报 f(p)=1−(1−p)^(1/r)，不是 parity。95% Wilson 使用 z=1.959963984540054；block 的试验数 N。边际有完整含零直方图时，μ=L/N，Var(X)=ΣX²/N−μ²，D=Var(X)/μ，n_eff=Nk(1−p_m)/D，以 p_m*n_eff 为成功数，Wilson 两端再映射 f。原表无直方图，边际 CI 保留 null，只给由 B、L 确定的平方和、方差、D、n_eff 上下界。界限不是 CI。

沿用旧协议的逐点三倍合并标准误容差，只保留旧版原判定；不以新版变换替旧版重判。新版仅报告确定数值、差值和可用区间，不将区间重叠当复现判据。数值交叉比较绝对容差 1e-12；这是实现一致性容差，不是仿真达标线。旧版印数 0.00665 单列，不冒充新版表值。只完成 BP+OSD 归档统计，非神经网络训练或全论文复现。

低噪声五点使用原均衡主分配：总批数除以八，余批给最小 rank；不把敏感性额外批计入。其余九点使用 locked 表 source 所指各 rank 直方图。各点核对直方图 N、B、L 与归档表一致。输出保留完整整数、浮点、旧值与原判定，JSON 禁止 NaN，CSV 使用 LF。

在 qec 目录复跑（Python 3.11 标准库兼容）：

```sh
python3 -B scripts/graphqec_statistics.py --output replay/statistics/metrics.json
python3 -B -m unittest discover -s tests -p test_graphqec_statistics.py
```


### 扩展到原表的所有仿真项

另以 [v2 第 15 页](https://arxiv.org/pdf/2502.19971v2#page=15)表 1 的全部 19 个仿真格为目标。固定 p=0.005，只取 BB 和颜色码、GraphQEC、BP-OSD 和 Concat-Matching，不纳入滑窗或表尾两行实验数据。对每格从 initial_submission 数据包中的错误位数、样本数、逻辑位数和轮数按 v2 奇偶公式重算中心，标准差沿用原 CSV 的 Logical Failure Rate std。以各自末位半单位为容差。区分统计重算和模型独立训练。新版函数只交叉核对其实际定义的统计量。
