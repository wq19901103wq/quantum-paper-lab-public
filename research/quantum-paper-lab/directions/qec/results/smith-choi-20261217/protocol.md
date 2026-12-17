# Smith–Smolin 第 4 页双 Pauli 通道可降解性复算协议

**目标与指标：** 复算 Smith–Smolin, arXiv:quant-ph/0604107v2 第 4 页的可降解性论证。主指标为是否存在 CPTP 降解映射 D 满足 N D=Nc。计算 N、Nc、消元所得 D、Choi C 的逐元素值及索引 (0,4) 负子块。非奇点还检查 C 的负子块。p=1/2 单独检查核条件。

**物理模型：** 二能级输入，p 为总错误概率，Kraus 顺序 sqrt(p/2)X、sqrt(p/2)Z、sqrt(1-p)I。依次输入四个矩阵单位并作等距演化和两种偏迹。矩阵按指定实矩阵行表示。C[ik,jl]=D[ij,kl]，行列索引分别展平为 3i+k、3j+l。

**原文基线与对照规则：** 基线为原文印刷的 N、Nc、D、C 全部条目。逐项记本次值、印刷值及差（本次减印刷），不默认印刷 D 正确。固定网格 p=.1,.25,.49,.5,.51,.75,.9，不插值、不按结果选点。奇点见证预先指定为 Pauli Y。绝对容差 1e-12。

**预算与运行：** 无训练、采样或随机计算。预算七个 p 值、四个矩阵单位/点、标准库 Python 3 双精度，单次不超过 45 秒。计算结果由运行脚本产生。
从纠错目录运行。
`python3 -B scripts/smith_choi.py --output replay/smith-choi/metrics.json`
`python3 -B -m unittest discover -s tests -p test_smith_choi.py`
