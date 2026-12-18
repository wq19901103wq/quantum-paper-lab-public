# 猫码外层任意单维线性漏报协议

## 来源、模型与判据

原文固定为 DiVincenzo、Shor、Smolin，*Quantum Channel Capacity of Very Noisy Channels*，arXiv quant-ph/9706061v3（1998-11-03）。按知识索引稳定 ID `arxiv:quant-ph/9706061` 沿用已读版本：第 19 页两层码，第 24 页注 [36] 的 3×5、5×3，第 V A 节 5×5；原文数值从 `results/cat-capacity-20261214/reference.csv` 读取，运行时校验 SHA-256 `fdb3a789f22cb5c16f0df75bc87d3683b157bd49e263f4ebd7873c17c16ab53c`。作者实现与可复用项目的项目/GitHub 检索沿用 `CAT_CAPACITY_COMPARISON.md` 的记录：没有找到对应作者代码；本次复用仓内概率实现，不重复搜索。

信道为独立退极化噪声，P(I)=F、P(X)=P(Y)=P(Z)=(1−F)/3；每个内层记录完整保留。外层码长为 m 时，完整外综合征为 m−1 位。对其全部非零二进制向量 v，保留商空间的标签，将 s 与 s xor v 两两合并。v 是被丢掉的一维核的生成元，剩余标签一般不能用一个点积描述。分别计算原块顺序与内综合征重量排序的模型；排序后不使用置换对称性。3×5、5×3、5×5 各有 15、3、15 个 v，每种顺序各算一次，共 66 个对照。

主指标为每物理信道使用量的最大混合逻辑输入条件相干信息率 R，报告 R=0 的临界 F。每个完整内记录内，先按 v 合并四个联合逻辑概率，再计算条件熵；不平均各补全的熵。论文阈值按其印刷五位小数比较，绝对容差固定为 5×10⁻⁶。筛选阶段统一二分 44 次；只对每种码长/顺序下落窗的项和与原文最近的项另做 60 次二分。无训练、抽样或拟合，结果选取规则仅为上述穷举和固定容差。

原论文完整综合征模型是基线；两种单维线性合并是诊断扩展，不替代原方法。只读离线文件，不下载材料。

## 程序与复跑

脚本 `scripts/cat_outer_parity.py` 导入 `scripts/cat_capacity.py` 的 `cat_flags`、`conditional_information`，读取相对路径 `results/cat-capacity-20261214/reference.csv`。没有绝对路径、第三方包或外部服务依赖。测试 `tests/test_cat_outer_parity.py` 独立检查向量数、逐记录概率合并与熵的先后、原序坐标对称的适用边界，以及既有末位算法回归值。末位回归仅验证兼容性，不在本轮结果表中重复旧六项。

从 `research/quantum-paper-lab/directions/qec/` 执行：

```sh
python3 -B scripts/cat_outer_parity.py --output results/cat-outer-parity-20261218/metrics.json
python3 -B -m unittest discover -s tests -p test_cat_outer_parity.py
```

指标写入指定 JSON，逐项 LF CSV 写在相邻的 `comparison.csv`。更换 `--output` 时，脚本仍从自身所在目录定位依赖和参照表。
