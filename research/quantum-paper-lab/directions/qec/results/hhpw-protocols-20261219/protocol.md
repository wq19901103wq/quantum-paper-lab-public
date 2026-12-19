# HHPW 魔态蒸馏协议与内码对照协议

2026-12-19。首次登记并复算 J. Haah、M. B. Hastings、D. Poulin 与 D. Wecker，[Magic state distillation with low space overhead and optimal asymptotic input/output rate](https://arxiv.org/abs/1703.07847)，arXiv:1703.07847v3（Quantum Information & Computation 17, 1–30, 2018）。原文依据 v3 TeX 源包（SHA-256 `5002e86e…00adb`）。未取得作者仿真代码。

## 主指标、物理模型与比较条件

- **主表（图 1 `runs.pdf` 附表）**：九种蒸馏协议 ``4, 7, 15, 16, 17, 20, 21, 22, 23`` 的距离 $d$、每个输出消耗的 $T$ 门数 $n_T/n_{\rm out}$、输出数 $n_{\rm out}$，以及输出错误率首项系数 $C$（拟合式 $\epsilon_{\rm out} = C \epsilon_{\rm in}^d$）。原文说明该系数与最低重量错误模式枚举一致。
- **错误模型**：旋转约定 $T=e^{-i\pi Y/8}$、$H=TZT^\dagger$，物理层独立 $Y$ 错误。数值模拟采用均匀角度模型：每个 $T$ 门旋转角在 $[\pi/4-\theta,\pi/4+\theta]$ 内均匀取值，对应平均输入错误率 $\epsilon_{\rm in}=\frac12-\frac{\sin\theta}{2\theta}$，后选择所有综合征与辅助比特测量为 $+1$，输出指标为 $1-\langle\mu_0|\mu_{\rm out}|\mu_0\rangle$（多输出协议为整块输出错误概率）。Clifford 门理想，无训练或选模。
- **内码**：从论文附录给出的二元稳定子矩阵直接构造 `[[4,2,2]]`、Steane `[[7,1,3]]`、Bravyi–Kitaev `[[15,1,3]]`、Hadamard `[[16,6,4]]`、颜色码 `[[17,1,5]]`、`[[21,3,5]]` 以及扩展 Golay 码 $[24,12,8]$ 打孔得到的 `[[23,1,7]]`。
- **协议 20 的 `[[16,2,4]]` 内码**：原文仅说明由 `[[16,6,4]]` 把部分逻辑算符改为校验得到，未逐行列出。本复算取附加校验为逻辑对 $(1,3)$ 与 $(1,4)$ 的代表元（推断设置，作者未确认），按同一最低重量枚举规则计算 $C$。
- **允许偏差**：原文 $C$ 只报两位有效数字（如 $7.3\times10^3$、$49\times10^3$），因此以未舍入枚举值四舍五入到两位有效数字后与印数完全一致为判据，同时保留未舍入差值。Steane 电路的纯态蒙特卡洛（每点 20,000 次采样）检查输出错误率与 $35\epsilon^3$ 及亚主导项 $35\epsilon^3+105\epsilon^4$ 是否相容。
