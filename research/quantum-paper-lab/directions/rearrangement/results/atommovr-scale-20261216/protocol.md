# AtomMovr 图 5c 规模比较协议

2026-12-16。离线重算已提交图 5c 两批记录，不运行仿真、不新增独立样本、不改整篇状态。原文 arXiv:2508.02670v2 §6 与图 5c；作者代码固定提交 cca2553985bb9d81b19cae9b83074df4816502f9。沿用研究库指南、知识索引 `atommovr-v2`、`atommovr-code`、`atommovr-fig5c-comparison`、`atommovr-pairs-comparison` 及既有[图 5c 对照](../../ATOMMOVR_FIG5C_COMPARISON.md)、[逐列对照](../../ATOMMOVR_PAIRS_COMPARISON.md)，不重复联网检索。模型与预算：20×20 双物种、装载 0.6、SEPARATE 边长 2…12（N=4…144）、零噪声、单轮；InsideOut 与 NaiveParHung 每点各 1000 次，主指标整阵成功率，失败计入分母。原值取 `atommovr-fig5c-author-20261106/metrics.json`（run.json 记由 `fig5c_final_260507.nc` SHA-256 `2656cb1b…09c0b` 重算）；本地取 `atommovr-fig5c-20261210/{metrics.json,arrays.npz,batches.zip,initial-pool.npy}` 并核对 `scripts/run_atommovr_fig5c.py`。作者误差 `p/√1000` 不是置信区间。

两批按独立两样本处理，不跨批配对。批内六档共享初态：本地按 arrays.npz 的 algorithm,target,shot 顺序、batches.zip 240 批覆盖 0…999 及 initial-pool 每物种供应≥72（最大需 72，未重装）确认可逐列配对；作者记录只有汇总、无逐次数组，不能核验跨档列对齐。

主检验族预设为 2 算法×6 档=12 项双样本比较：每项对“成功/失败×本地/作者”2×2 表做精确双侧 Fisher，零格照列（退化表 p=1），族内 Holm，FWER=0.05，不按结果删点；差为本地率−作者率（百分点）。未拒绝不等于等价。

首末规模（N=4 与 144）差的差：批内按初态配对 `D=Y144−Y4`，批间独立。本地由联合逐次表得精确配对表；作者仅有边际，按 Fréchet 界列出所有相容配对表范围，若退化为单点则用于检验。精确双侧组标签置换（组内保留配对；D 只有 −1/0 时等价于下降/未下降 Fisher）与两端点族 Holm、0.05 预先固定。脚本仅用 Python 3.11 标准库，路径相对自定位，写确定性 JSON 与同目录 comparison.csv。限制：作者逐次、初态和种子不可得；批内跨档不独立；两批独立同分布不能由数据验证；只覆盖此无噪声单轮设置。

## 找回 NetCDF 后的补充

先前在提交目录里只见作者摘要。随后用原运行记录定位到仓库外的原始文件，SHA-256 一致。按 12 个填充率列表提取联合频数，补报相邻档转移次数。未新增显著性检验，原两组判定不变。两批首末变化分别从本地初态和作者边际唯一确定，作者的首末列计数再独立核对。作者逐列初态矩阵仍缺。
