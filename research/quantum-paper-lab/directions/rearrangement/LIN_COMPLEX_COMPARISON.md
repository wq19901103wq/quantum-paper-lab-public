# Lin 等图 3 的训练损失对照

从 GitHub 的[中性原子重排检索](https://github.com/search?q=%22atom%22+%22rearrangement%22+neutral+in%3Areadme&type=repositories)找到第三方实现，再用预印本编号 2412.14647 确认论文。只采用 [AI_10.py 第 34–55 行](https://github.com/ahouharuka/ai-hologram-rearrangement/blob/b8344d0678df520e3eb45677b5177522d35ed7a0/AI/AI_10.py#L34-L55) 的损失公式。它对复振幅差的模平方加权，目标振幅大于 0.1 时权重 200，其余为 1。按本地归一方式，96.33% 的像素超过阈值。这一比例与光镊数不同，不能把该权重解释为只强调光镊。

[原图及正文](https://arxiv.org/pdf/2412.14647v1)使用振幅 L1 和相位 L2，图 3 报告约 0.2 rad 的相位误差和约 20 nm 的位置误差。[正式版](https://doi.org/10.1103/2ym8-vs82)题名用 Parallel。另一个[第三方项目](https://github.com/gaorong77/ai-neutral-atom-rearrangement/blob/729a3ed5805c4b73eb2fe4f0550db42dc41a945d/evidence/supplement.md#L420-L495)给出 16 通道、相位环绕和振幅局部加权的线索。尚未从期刊附件直接核实，不能把当前两个损失当作完整的作者训练设置。

| 指标 | 原图参照 | 本地 L1 + L2 | 复振幅损失 | 后者减前者 |
| --- | ---: | ---: | ---: | ---: |
| 平均相位误差标准差 (rad) | 约 0.2 | 0.32886 | 0.17185 | −0.15701 |
| 减原图近似值 (rad) | — | +0.12886 | −0.02815 | — |
| 振幅相对误差 | 未作原图比较 | 0.09807 | 0.11772 | +0.01964 |
| 相对强度变异系数 | 未作原图比较 | 0.23624 | 0.26992 | +0.03368 |

首个种子探索后固定另外四个种子，未择优。五组的相位误差均下降，振幅误差和相对强度变异系数只在两组下降。首组原损失的相位误差为 0.33360 rad，比[既有训练](HOLOGRAM_PHASE_COMPARISON.md)的 0.30581 高 0.02778 rad，末轮训练损失也从 3.23193 变成 3.21946。没有查明两次训练的数值差异，比较使用本批逐对重训的基线。

原文为 8192² 计算空间、1024² SLM 和数千光镊。此处沿用[原有小网格](HOLOGRAM_AI_COMPARISON.md)的 512²、64² 和 32 光镊，缺物理定标，不能直接比较 20 nm。相位指标取每个留出样本投影到相位型 SLM 后的相位误差标准差，再平均。0.2 rad 是量级参照。更换损失属于本地扩展，不能据此宣布原方法达标。

[五种子逐项结果](results/lin-complex-20261215/comparison.csv) · [汇总](results/lin-complex-20261215/metrics.json) · [复跑](results/lin-complex-20261215/protocol.md)
