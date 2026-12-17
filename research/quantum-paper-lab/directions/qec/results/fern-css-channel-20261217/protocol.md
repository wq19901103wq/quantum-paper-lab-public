# Fern §V.B 广义 Shor 码完整 Pauli 信道协议

范围为 Fern、Kempe、Simić 与 Sastry，*Generalized Performance of Concatenated Quantum Codes — A Dynamical Systems Approach*，arXiv:quant-ph/0409084v2，第 6 页 V.B。稳定 ID `arxiv:quant-ph/0409084`。沿用本地 [广义 Shor 复算](../fern-generalized-20261217/protocol.md) 的原文定位、码参数、顺序和印数，以及 [Fern CSS 对照](../../FERN_CSS_COMPARISON.md) 对模型范围的说明。已查本地代码与索引：未发现该节作者代码。`fern_generalized.py` 给轴映射但不传播联合 Pauli 分布，故本实现独立补上相关分量。

- **原文主要指标**：V.B 两个坐标轴上的临界固定点。沿用既定 `pf_b∘bf_a` 顺序，[[25,1,5]] 印数为 `(x_c,z_c)=(0.916208,0.645611)`，[[15,1,3]] 为 `(0.794438,0.850432)`。差值为计算值减印数，轴值容差 `5e-7`。来源为原文 v2 第 6 页 V.B（本地旧报告逐轴列值）。
- **模型**：单比特 Pauli 概率 `P(u,v)`，`u,v∈{0,1}` 分别标 X、Z，`Y=(1,1)`。物理错误概率为 `P(X)+P(Y)`、`P(Z)+P(Y)`，不把 Bloch 轴值当错误概率。`bf_a` 的一组 `a` 比特将 u 多数、v 奇偶。`pf_b` 的一组 `b` 比特将 u 奇偶、v 多数。其中 x=1−2(P_Y+P_Z)，z=1−2(P_X+P_Y)。按 `pf_b∘bf_a` 在 `a×b` 码块上递推，输出逻辑 I/X/Y/Z 四概率，完整保留两轴相关。退极化参数 `λ` 采用 `P(I)=1−3λ/4`、`P(X)=P(Y)=P(Z)=λ/4`，故两个轴均为 `1−λ`。报告 `F_identity=P(I)`（Pauli-I/纠缠保真度）及 qubit 平均保真度 `(2P(I)+1)/3`。
- **基线与比较**：解析边缘映射 `x'=f_b(x^a)`、`z'=f_a(z)^b`，其中 `f_n(t)=1−2g_n((1−t)/2)`，对照上述四个印数。补充比较退极化通道阈值两侧的输出四分量与恒等保真度，并固定相同边缘 `(P_X,P_Z)`、不同联合 `(u,v)` 分布作相关性对照。原文未报告完整信道四分量，这部分不设原文数值容差、不作为原文通过项。
- **预算与选择**：确定性有限状态递推，无训练、采样、参数拟合或择优。阈值从各轴固定点方程独立二分 100 次取得。两侧用阈值 `±1e-6`。物理退极化设 `P(I)=1−3p/4`、`P(X)=P(Y)=P(Z)=p/4`。穷举测试对指定小码的全部 Pauli 串直接分类，与递推逐项比较。数值和归一化误差容差 `1e-12`。仅 Python 3 标准库。

复跑：从 `directions/qec` 执行 `python3 -B scripts/fern_css_channel.py --output results/fern-css-channel-20261217/metrics.json`。同目录写 `comparison.csv`（LF）。测试：`python3 -B -m unittest discover -s tests -p test_fern_css_channel.py`。
