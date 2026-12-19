# AGP 级联距离 3 码精度阈值：恶性故障对枚举协议

2026-12-19。首次登记并复算 P. Aliferis、D. Gottesman 与 J. Preskill，[Quantum accuracy threshold for concatenated distance-3 codes](https://arxiv.org/abs/quant-ph/0504218)，arXiv:quant-ph/0504218v3（QIC 6, 97–165, 2006）。依据 v3 TeX 源包（SHA-256 `87a715c4…6aa8`）及 `encoded_0.eps`、`steane_EC.eps`、`cnot_exRec.eps` 电路图。未取得作者 Matlab 程序。

## 模型与判据

- 从 EPS 还原 18 位置 Steane 编码器（7 个制备，其中第 5 比特延迟一步；9 个 CNOT；2 个等待），生成 $[[7,1,3]]$ 校验矩阵 `1010101 / 0110011 / 0001111`。每个 1-EC 含 142 个位置（4 个编码器、4 个测量、2 个等待、4 个编码 CNOT），CNOT 1-exRec 含 575 个位置（$B=\binom{575}{3}=31,519,775$）；去掉等待位置后为 487 个（$B=19,131,795$）。
- **对抗性独立随机噪声**：遍历无序位置对，在 CNOT 后、制备后和测量前插入 Pauli 故障，要求全部 8 个辅助块通过验证（综合征与逻辑本征值均正确），且中央 CNOT 及后级 1-EC 纠正后输出存在逻辑错误，即计为恶性对。同一前级 1-EC 内的故障对按原文直接判为良性。
- **阈值公式**：式 (better-threshold) $A'=\frac12(A+\sqrt{A^2+4B})$，$A''=(1-C/A')^{-8}A'$，$\varepsilon_0=1/A''$（$C=50$；无存储时 $C=46$）。
- **允许偏差**：$\alpha_{ij}$ 全部 28 个整数逐项相等；$A'$、$A''$ 按原文四舍五入到整数一致；$\varepsilon_0$ 与原文四位有效数字差 $<10^{-9}$。退极化噪声加权矩阵与 $|A_{\pi/4}\rangle$ 制备矩阵 $\beta_{ij}$ 尚未复现，保留部分复现。
