# Fern 等 §IV.B 一般噪声协议

范围为 Fern、Kempe、Simić 与 Sastry，arXiv:quant-ph/0409084v2，第 5 页 IV.B “More general noise”。沿用项目已检索的原文、来源 ID `arxiv:quant-ph/0409084` 和公开 `scripts/fern_gates.py` 中三位重复码的六态、编码及多数恢复。不沿用 IV.A 的全混态门噪声。§IV.B 原文给出
$$
D_dNE_e=(1-e-d)DNE+eDN N_E+dN_DNE+O(ed),
$$
其精确二阶项为 $ed(D-N_D)N(E-N_E)$。论文没有对应数字表，本任务按公式而非印刷数值比较。

**主指标与容差：** 对六个输入态及确定性参数网格，比较直接复合通道与一阶式、精确二阶余项。一阶截断差另列，扣除理论二阶项后的逐元素最大绝对差和输出迹差均要求不超过 `1e-12`。另检查迹保持、零噪声及非平凡参数极限。

**物理模型和基线：** 采用三比特独立振幅阻尼（每比特 $\gamma=0.17$）作为一般中间 CPTP 通道 $N$，用 8×8 复密度矩阵及张量 Kraus 算子。$E$ 是 $|0\rangle\mapsto|000\rangle, |1\rangle\mapsto|111\rangle$。$D$ 为 fern_gates.py 多数恢复。合法替代编码噪声 $N_E=X_0E$，合法解码噪声 $N_D$ 为先多数恢复再施加逻辑振幅阻尼（$\gamma_D=0.31$）。二者均 CPTP 且不同于理想门。直接计算完整凸混合，不用截断近似作为基线。

**预算和选择规则：** 固定小网格 `e,d ∈ {0, 0.08, 0.16}`，并以 `e=d` 与二者同时减半的序列核对二阶缩放。六态全部纳入，不抽样、不训练、不择优。仅 Python 标准库，CSV 固定 LF。输出由下列脚本确定性生成。

复跑：从 `directions/qec` 执行 `python3 -B scripts/fern_general_noise.py --output replay/fern-general-noise/metrics.json`。测试：`python3 -B -m unittest discover -s tests -p test_fern_general_noise.py`。
