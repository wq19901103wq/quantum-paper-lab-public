# GraphQEC 表 1 同码对照协议

## 固定条件
目标为 Hu 等 arXiv:2502.19971v2 表 1 的 19 个模拟格（不含实验行），p=0.005。主指标是每逻辑位每周期错误率。按原表 GraphQEC、BP-OSD、Concat-Matching 的码与预算筛选，使用首发计数和已完成的本地网络推理/基线计数。BB144 网络固定采用完整 400,000 shots。BB72 网络采用 8 万次，BP-OSD 同时报告首批 8 万次和追加 32 万次后的累计值，主表采用累计 40 万次。颜色码沿用原计数，不拼接重叠首批。无训练、重抽样或重新选择权重。

模型/来源采用原文 ETHBBCode 电路级 Pauli 噪声、首发发布权重与已核对的作者实现。BP-OSD 配置和作者版本见 GRAPHQEC_BB72_COMPARISON.md 与 GRAPHQEC_NETWORKS_COMPARISON.md。复用既有推理的 CPU 后端，范围限于固定模型的解码比较，不能代表作者训练预算或动态停机流程。

## 计算和判据
对每行以 q=L/(N k)、r=rmax+1 计算 S11：pL=[1-(1-2q)^(1/r)]/2。倍率定义为同码同条件基线 pL / GraphQEC pL。差为本地减首发计数换算。标准误按整次 shot 的错位数方差传播 S11 导数。无作者逐次数据时，BB 多逻辑位计数只限定方差可行范围。独立样本的联合标准误以平方和形成区间上下界，报告三倍区间。没有配对信息，不使用配对估计，不把逻辑位当独立样本。颜色码 k=1，沿用整次固定计数标准误。

印数容差沿参考 CSV 的 tolerance。对性能优势只判断同码排名是否保留，并报告倍率、差及区间，不把区间跨零的差解释成显著差异。新假设和辅助指标不构成达标标准。原文图形类主结果（阈值/缩放与训练曲线）不在本批重算范围，明确列为论文整体缺项。

## 复跑与输入
在 QEC 目录：
```sh
python3 -B scripts/graphqec_table_joint.py --output results/graphqec-table-joint-20261218/metrics.json
python3 -B -m unittest discover -s tests -p test_graphqec_table_joint.py
```
脚本输入文件均在中文比较报告中逐项列明。
